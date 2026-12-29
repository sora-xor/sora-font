// Run with Playwright, Chromium and the coverage Python environment.
// node sources/check_coverage_readers.cjs [path/to/Readers]
'use strict';

const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {createHash} = require('node:crypto');
const {existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync} = require('node:fs');
const {tmpdir} = require('node:os');
const {join, resolve} = require('node:path');
const {setTimeout: delay} = require('node:timers/promises');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.PLAYWRIGHT ? resolve(process.env.PLAYWRIGHT) : 'playwright');

const kit = resolve(process.argv[2] || resolve(__dirname, '../output/Sora-2.200-QA/Readers'));
const html = join(kit, 'Reader.html');
const manifest = JSON.parse(readFileSync(join(kit, 'Review.json'), 'utf8'));
const languages = Object.keys(manifest.languages);
const widths = [1366, 860, 390, 320];
const settings = [[400, false, 25], [800, true, 42], [100, false, 14], [700, true, 25]];
const placements = ['az', 'yo', 'ig', 'pcm'];
const choices = ['A', 'B', 'Either', 'Neither', 'Unsure'];
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const preference = lang => lang === 'my' ? 'choice' : placements.includes(lang) ? 'placement' : '';

async function select(page, lang) {
  await page.selectOption('#picker', lang);
  assert.equal(new URL(page.url()).hash, '#' + lang);
  assert.equal(await page.textContent('#language'), manifest.languages[lang]);
}

async function checkComparison(page, lang) {
  const prefix = preference(lang);
  assert.equal(await page.isVisible('#burmese'), lang === 'my', lang);
  assert.equal(await page.isVisible('#comparison'), placements.includes(lang), lang);
  if (!prefix) return;
  const section = page.locator(lang === 'my' ? '#burmese' : '#comparison');
  const images = await section.locator('svg, img').evaluateAll(async nodes => Promise.all(nodes.map(async node => {
    if (node instanceof HTMLImageElement) {
      await node.decode();
      if (!node.src.startsWith('data:image/png') || !node.naturalWidth) throw Error('Missing embedded PNG');
    } else if (!node.getBBox().width || !node.getBBox().height) throw Error('Empty SVG');
    const box = node.getBoundingClientRect();
    if (!box.width || !box.height) throw Error('Hidden comparison');
    return node.localName;
  })));
  assert.deepEqual(images, Array(4).fill(['my', 'az'].includes(lang) ? 'svg' : 'img'), lang);
  assert.equal(await section.locator('select').count(), 2);
  for (const id of [prefix + '0', prefix + '1']) {
    const values = await section.locator('#' + id + ' option').evaluateAll(options => options.map(o => o.value));
    assert.deepEqual(values, ['', ...choices], lang + ' ' + id);
  }
}

async function layout(page) {
  // Enable inspection before navigation. Late CSS inspection can trigger
  // a second read of the local document from an opaque file origin.
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('DOM.enable');
  await cdp.send('CSS.enable');
  await page.goto(pathToFileURL(html).href + '#vi');
  await page.waitForSelector('#export:enabled');
  assert.equal(await page.inputValue('#picker'), 'vi');
  assert.equal(await page.locator('#picker option').count(), languages.length);
  const {root} = await cdp.send('DOM.getDocument');
  const {nodeIds} = await cdp.send('DOM.querySelectorAll', {
    nodeId: root.nodeId, selector: '#title, #bodyText, #details',
  });
  assert.equal(nodeIds.length, 3);
  for (const width of widths) {
    await page.setViewportSize({width, height: 900});
    for (const lang of languages) {
      await select(page, lang);
      await checkComparison(page, lang);
      if (placements.includes(lang)) {
        assert.deepEqual(await page.locator('#comparison h3').allTextContents(), manifest.comparisons[lang]);
      }
      if (lang === 'si') {
        // This reph example must survive the generator, JSON and DOM without normalization.
        const pair = (await page.textContent('#details')).split('\n').at(-1);
        assert.equal(pair, 'ර්‍ය\u0ddd · ර්‍ය\u0dd9\u0dcf\u0dca');
      }
      const drawings = new Set();
      for (const setting of settings) {
        const label = [lang, width, ...setting].join(' ');
        const overflow = await page.evaluate(async ([weight, italic, size]) => {
          const byId = id => document.getElementById(id);
          byId('weight').value = weight;
          byId('size').value = size;
          byId('italic').checked = italic;
          byId('weight').dispatchEvent(new Event('input'));
          await document.fonts.ready;
          const style = getComputedStyle(byId('bodyText'));
          if (style.fontWeight !== String(weight) || style.fontSize !== size + 'px' ||
              style.fontStyle !== (italic ? 'italic' : 'normal')) throw Error('Display controls did not apply');
          const errors = [];
          if (document.documentElement.scrollWidth > innerWidth + 1) errors.push('page');
          const selector = '.read:not(textarea), #presets span, #language, .hero, button, .sheet, .twins, form';
          for (const node of document.querySelectorAll(selector)) {
            if (node.scrollWidth > node.clientWidth + 2) errors.push(node.id || node.className || node.tagName);
          }
          return errors;
        }, setting);
        assert.deepEqual(overflow, [], 'Overflow ' + label + ' ' + overflow.join(', '));
        if (preference(lang)) {
          const selector = lang === 'my' ? '#burmese' : '#comparison';
          drawings.add(digest(await page.innerHTML(selector)));
        }
        // Check the fonts used to draw these runs, including combining marks.
        for (const nodeId of nodeIds) {
          const {fonts} = await cdp.send('CSS.getPlatformFontsForNode', {nodeId});
          assert(fonts.length && fonts.every(f => f.familyName === 'Sora' && f.isCustomFont),
            label + ' fallback ' + JSON.stringify(fonts));
        }
      }
      if (preference(lang)) assert.equal(drawings.size, lang === 'my' ? settings.length : 1, lang);
    }
  }
  await cdp.detach();
  console.log(languages.length * widths.length * settings.length, 'reader layouts passed.');
}

async function draft(page, lang) {
  return page.evaluate(prefix => {
    const ids = ['alias', 'experience', 'variety', 'verdict', 'notes', 'custom', 'confirm'];
    if (prefix) ids.push(prefix + '0', prefix + '1');
    return Object.fromEntries(ids.map(id => {
      const field = document.getElementById(id);
      return [id, field.type === 'checkbox' ? field.checked : field.value];
    }));
  }, preference(lang));
}

async function invalid(page, field) {
  await page.click('#export');
  assert.equal(await page.evaluate(() => document.activeElement.id), field);
}

async function responses(page, directory) {
  await page.setViewportSize({width: 1200, height: 850});
  const drafts = new Map(), results = {};
  let downloads = 0;
  page.on('download', () => downloads++);
  // Leave all 25 drafts open. A later pass must restore exactly the right one.
  for (const [i, lang] of languages.entries()) {
    await select(page, lang);
    const prefix = preference(lang);
    const blank = await draft(page, lang);
    assert(Object.values(blank).every(x => x === '' || x === false), 'Leaked draft for ' + lang);
    await page.fill('#custom', 'PRIVATE_SCRATCH_' + lang);
    await page.fill('#alias', 'SYNTHETIC_' + lang);
    await page.selectOption('#experience', 'other');
    if (i % 2) await page.fill('#variety', 'Synthetic variety ' + lang);
    await page.selectOption('#verdict', 'unsure');
    await page.check('#confirm');
    if (prefix) await invalid(page, 'notes');
    await page.fill('#notes', 'Synthetic form test only / ' + lang);
    if (prefix) {
      for (const n of [0, 1]) {
        const field = prefix + n;
        await invalid(page, field);
        await page.selectOption('#' + field, choices[(i + n) % choices.length]);
      }
    }
    drafts.set(lang, await draft(page, lang));
  }
  assert.equal(downloads, 0, 'Invalid form produced a file');
  for (const lang of languages) {
    await select(page, lang);
    const saved = drafts.get(lang);
    assert.deepEqual(await draft(page, lang), saved, 'Draft changed for ' + lang);
    // Pace the synthetic clicks so Chromium doesn't drop a burst of downloads.
    await delay(150);
    const [download] = await Promise.all([
      page.waitForEvent('download', {timeout: 5000}).catch(e => { throw Error(lang + ': ' + e.message); }),
      page.click('#export'),
    ]);
    const file = 'Sora-' + manifest.release + '-' + lang + '-' + saved.alias + '.json';
    assert.equal(download.suggestedFilename(), file);
    const target = join(directory, file);
    await download.saveAs(target);
    const raw = readFileSync(target, 'utf8');
    assert(!raw.includes('PRIVATE_SCRATCH_'), 'Scratch text exported for ' + lang);
    const response = JSON.parse(raw);
    const expected = {
      schema: manifest.schema, release: manifest.release, proof: manifest.proof, fonts: manifest.fonts,
      language: lang, reviewer: saved.alias, experience: 'other', variety: saved.variety,
      verdict: 'unsure', notes: saved.notes, checkedFourStyles: true,
      recorded: new Date(response.recorded).toISOString(),
      display: {weight: 700, italic: true, size: 25, tabular: false},
    };
    if (lang === 'my') expected.ringPreferences = [saved.choice0, saved.choice1];
    if (placements.includes(lang)) expected.placementPreferences = [saved.placement0, saved.placement1];
    assert.deepEqual(response, expected, 'Unexpected export for ' + lang);
    results[lang] = [{...expected, response_sha256: digest(raw)}];
  }
  assert.equal(downloads, languages.length);
  await page.reload();
  await page.waitForSelector('#export:enabled');
  for (const lang of languages) {
    await select(page, lang);
    const fields = await draft(page, lang);
    assert(Object.values(fields).every(x => x === '' || x === false), 'Draft survived reload for ' + lang);
  }
  return results;
}

function collect(temp, directory, results) {
  const local = resolve(__dirname, '../.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
  const python = process.env.PYTHON || (existsSync(local) ? local : 'python3');
  const report = join(temp, 'synthetic-report.json');
  execFileSync(python, ['-B', join(__dirname, 'review_coverage.py'), '--output', kit,
    '--responses', directory, '--report', report]);
  const data = JSON.parse(readFileSync(report, 'utf8'));
  assert.equal(data.proof, manifest.proof);
  assert.deepEqual(data.submissions, results);
  assert.deepEqual([...data.no_native_submission].sort(), [...languages].sort());
  assert.deepEqual([...data.needs_follow_up].sort(), [...languages].sort());
}

// A newly generated kit can be unreviewed. Once decisions are published,
// keep them tied to the reviewed page, font pair and proof images.
async function assessment(browser) {
  const file = join(kit, 'Assessment.json'), gallery = join(kit, 'Findings.html');
  if (!existsSync(file) && !existsSync(gallery)) return;
  const data = JSON.parse(readFileSync(file, 'utf8'));
  assert.equal(data.proof, manifest.proof, 'Assessment belongs to a different proof');
  assert.equal(data.reader_sha256, manifest.html_sha256);
  assert.deepEqual(data.fonts, manifest.fonts);
  assert.deepEqual(Object.keys(data.languages), languages);
  const page = await browser.newPage({offline: true, serviceWorkers: 'block'});
  await page.goto(pathToFileURL(gallery).href);
  for (const width of [1440, 390]) {
    await page.setViewportSize({width, height: 900});
    for (const lang of languages) {
      await page.selectOption('select', lang);
      const panel = page.locator('#proof-' + lang);
      await panel.waitFor({state: 'visible'});
      const record = data.languages[lang];
      assert.equal(await page.locator('main section:visible').count(), 1);
      assert.equal(await panel.locator('.note p').textContent(), record.notes);
      assert.equal(await panel.locator('.links a').first().getAttribute('href'), 'Reader.html#' + lang);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width, lang);
      const src = await panel.locator('img.plate').getAttribute('src');
      assert.equal(digest(Buffer.from(src.split(',')[1], 'base64')), record.render_sha256, lang);
      const picked = await panel.locator('.pick figcaption').allTextContents();
      assert.deepEqual(picked.map(s => s[0]), record.placementPreferences || []);
    }
  }
  await page.click('#fit');
  assert(await page.locator('section:visible .sheet').evaluateAll(sheets =>
    sheets.length > 0 && sheets.every(sheet => sheet.scrollWidth === sheet.clientWidth)));
  await page.close();
  console.log('Verified the review gallery on desktop and mobile against the recorded proof hashes.');
}

(async () => {
  assert.equal(manifest.schema, 'sora-reader-2');
  assert.equal(languages.length, 25);
  assert.equal(digest(readFileSync(html)), manifest.html_sha256);
  const url = pathToFileURL(html).href;
  const temp = mkdtempSync(join(tmpdir(), 'sora-reader-tests-'));
  let browser;
  try {
    const directory = join(temp, 'responses');
    mkdirSync(directory);
    browser = await chromium.launch({executablePath: process.env.CHROMIUM, downloadsPath: temp});
    const page = await browser.newPage({offline: true, serviceWorkers: 'block'});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text().slice(0, 200)); });
    page.on('websocket', socket => errors.push(socket.url()));
    page.context().on('request', request => {
      const target = request.url().split('#')[0];
      if (target !== url && !target.startsWith('data:') && !target.startsWith('blob:')) errors.push(target.slice(0, 200));
    });
    await layout(page);
    const results = await responses(page, directory);
    assert.deepEqual(errors, []);
    collect(temp, directory, results);
    console.log('25 synthetic downloads collected offline. Draft isolation and private scratch passed.');
    await assessment(browser);
  } finally {
    try { if (browser) await browser.close(); }
    finally { rmSync(temp, {recursive: true, force: true}); }
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
