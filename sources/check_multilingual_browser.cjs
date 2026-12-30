#!/usr/bin/env node
// Offline Chromium checks for the release ZIP or its extracted directory.
// Install Playwright and its Chromium build, or set CHROMIUM_PATH.
// node sources/check_multilingual_browser.cjs dist/Sora-Multilingual.zip [--docs docs] [--shots DIR]
// --docs exercises the interactive site with the archive's two variable fonts.
// The packaged HTML is always checked as shipped, directly from file://.
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const {parseArgs} = require('node:util');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

const {positionals, values} = parseArgs({
  allowPositionals: true, options: {docs: {type: 'string'}, shots: {type: 'string'}}
});
assert.equal(positionals.length, 1, 'Specify one Sora multilingual ZIP or extracted directory.');
const input = path.resolve(positionals[0]);
const scratch = path.resolve(__dirname, '../.build/fb-multi-web');
const widths = [1440, 320];
const names = ['Thin', 'ExtraLight', 'Light', 'Regular', 'Medium', 'SemiBold', 'Bold', 'ExtraBold'];
const required = 'en pl tr uk ru kk ba mn he ar ur dv my km bo dz sux akk uga peo mn-Mong mnc'.split(' ');
const expanded = ['hi', 'bn', 'hy', 'ka', 'am', 'th'];

function extractWebFiles(dir) {
  // Only unpack web assets. Never follow links or use archive paths as extract targets.
  execFileSync(process.env.PYTHON || 'python3', ['-c', String.raw`
import re, sys, zipfile
from pathlib import Path
with zipfile.ZipFile(sys.argv[1]) as z:
    for item in z.infolist():
        name = item.filename
        if name in ('Specimen.html', 'sora.css', 'sora-static.css') or re.fullmatch(
                r'fonts/(?:woff2/Sora[A-Za-z0-9\[\]-]*|Sora-[A-Za-z]+|Sora-[a-z-]+-(?:normal|italic))\.woff2', name):
            target = Path(sys.argv[2], name)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as f:
                f.write(z.read(item))
`, input, dir]);
}

async function ready(page) {
  await page.evaluate(async () => {
    await new Promise(requestAnimationFrame);
    await document.fonts.ready;
  });
}

async function shot(page, name, selector) {
  if (values.shots) {
    const file = path.join(values.shots, name + '.png');
    if (selector) await page.locator(selector).screenshot({path: file});
    else await page.screenshot({path: file, fullPage: true});
  }
}

// Linux names a variable face after its file's default instance at any weight.
// Compare pixels instead. The run has to match an explicit axis setting for
// the requested weight, and change when the same text is set in Regular.
async function checkDrawnWeight(target, weight, label) {
  const draw = value => target.evaluate(async (el, value) => {
    el.style.fontVariationSettings = value ? '"wght" ' + value : '';
    await document.fonts.ready;
    await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
  }, value).then(() => target.screenshot({animations: 'disabled', caret: 'hide'}));
  const shown = await draw();
  const requested = await draw(weight);
  const regular = await draw(400);
  await draw();
  assert(shown.equals(requested), 'Weight not applied to ' + label);
  assert(!shown.equals(regular), 'Regular drawn instead of ' + label);
}

// document.fonts.check() succeeds even if an individual run needs a system font.
// Inspect the selected platform face on every run, including the live input.
async function inspect(page, cdp, selector, interactive = false) {
  await ready(page);
  const {root} = await cdp.send('DOM.getDocument');
  const {nodeIds} = await cdp.send('DOM.querySelectorAll', {nodeId: root.nodeId, selector});
  const runs = await page.locator(selector).evaluateAll(nodes => nodes.map(el => {
    const style = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    const vertical = style.writingMode === 'vertical-lr';
    const rtl = style.direction === 'rtl';
    // Check the physical order of the first and last letters of each
    // directional sample, excluding punctuation and combining marks.
    let advance;
    if ((rtl || vertical) && el.firstChild?.nodeType === Node.TEXT_NODE) {
      const letters = [...el.firstChild.data.matchAll(/\p{L}/gu)];
      if (letters.length > 1) {
        const position = ({index}) => {
          const range = document.createRange();
          range.setStart(el.firstChild, index);
          range.setEnd(el.firstChild, index + 1);
          return range.getBoundingClientRect();
        };
        const a = position(letters[0]), b = position(letters.at(-1));
        advance = vertical ? b.y - a.y : a.x - b.x;
      }
    }
    return {
      text: el.value || el.textContent, lang: el.closest('[lang]').lang,
      weight: +style.fontWeight, italic: style.fontStyle === 'italic',
      rtl, vertical, advance, sideways: style.textOrientation === 'sideways',
      dimensions: [rect.width, rect.height],
      overflow: vertical ? el.scrollHeight - el.clientHeight : el.scrollWidth - el.clientWidth
    };
  }));
  assert(nodeIds.length > 0 && nodeIds.length === runs.length, 'Missing ' + selector);
  const results = await Promise.all(nodeIds.map(nodeId =>
    cdp.send('CSS.getPlatformFontsForNode', {nodeId})));
  for (const [i, run] of runs.entries()) {
    const {fonts} = results[i];
    const label = JSON.stringify(run);
    let unnamedWeight = false;
    if (run.advance !== undefined) assert(run.advance > 0, 'Reversed run ' + label);
    assert(run.dimensions.every(n => n > 0) && run.overflow <= 2, 'Hidden or overflowing ' + label);
    assert(fonts.length, 'No glyphs for ' + label);
    for (const f of fonts) {
      const expected = names[run.weight / 100 - 1];
      const style = run.italic ? (expected === 'Regular' ? 'Italic' : expected + 'Italic') : expected;
      // A companion webfont mapped to the same CSS family can hide a
      // missing script in the primary release.
      const family = interactive && !expanded.includes(run.lang) ? /^Sora[A-Za-z]*-/ : /^Sora-/;
      const defaultName = f.postScriptName.endsWith(run.italic ? '-Italic' : '-Regular');
      assert(f.isCustomFont && f.glyphCount > 0 && family.test(f.postScriptName)
        && run.italic === f.postScriptName.includes('Italic')
        && (!expected || defaultName || f.postScriptName.endsWith('-' + style)),
        'Wrong face ' + JSON.stringify(f) + ' for ' + label);
      if (run.weight !== 400 && defaultName) unnamedWeight = true;
    }
    if (unnamedWeight) await checkDrawnWeight(page.locator(selector).nth(i), run.weight, label);
    if (['ar', 'ur', 'he', 'dv'].includes(run.lang)) assert(run.rtl, 'Expected RTL ' + label);
    if (['mn-Mong', 'mnc'].includes(run.lang)) {
      assert(run.vertical && run.sideways, 'Expected vertical text ' + label);
    }
  }
  return runs;
}

async function layout(page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  assert(overflow <= 1, 'Page overflows by ' + overflow + 'px');
}

async function currency(page, cdp, samples) {
  // Use a separate, temporary line for each style. Measure the browser's
  // advances in CSS pixels so a fixed-width container cannot hide bad spacing.
  const figures = '0123456789₺₽₸₮₴₹₩₿₪' + (samples.has('ka') ? '₾֏฿๐๑๒๓๔๕๖๗๘๙' : '')
    + (samples.has('bn') ? '৳০১২৩৪৫৬৭৮৯' : '');
  await page.evaluate(figures => {
    const group = document.createElement('div');
    group.id = 'currency-test';
    for (const style of ['normal', 'italic']) {
      for (let weight = 100; weight <= 800; weight += 100) {
        const line = document.createElement('div');
        line.style.font = style + ' ' + weight + ' 100px Sora';
        line.style.fontFeatureSettings = '"tnum" 1';
        for (const ch of figures) {
          const span = document.createElement('span');
          span.style.display = 'inline-block';
          span.textContent = ch;
          line.append(span);
        }
        group.append(line);
      }
    }
    document.body.append(group);
  }, figures);
  const runs = await inspect(page, cdp, '#currency-test > div');
  assert.equal(runs.length, 16);
  for (const zero of [0, 1]) {
    const errors = await page.evaluate(zero => {
      const nodes = document.querySelectorAll('#currency-test > div');
      for (const node of nodes) node.style.fontFeatureSettings = '"tnum" 1, "zero" ' + zero;
      return [...document.querySelectorAll('#currency-test span')].flatMap(span => {
        const width = span.getBoundingClientRect().width;
        return Math.abs(width - 67.6) > .03 ? [span.textContent + ' ' + width] : [];
      });
    }, zero);
    assert.deepEqual(errors, [], 'Unexpected tnum widths ' + errors.slice(0, 8).join(', '));
  }
  await page.locator('#currency-test').evaluate(el => el.remove());
}

async function packaged(page, cdp, dir, mode) {
  const web = path.basename(input) === 'Sora-Multilingual-Web.zip' ||
    fs.existsSync(path.join(dir, 'fonts/Sora-latin-cyrillic-normal.woff2'));
  const requests = [];
  function recordFont(request) {
    if (request.resourceType() === 'font') requests.push(request.url());
  }
  let expected;
  if (web) {
    assert(!values.docs, '--docs requires the full or variable ZIP with complete WOFF2s');
    mode = 'web';
    const groups = ['latin-cyrillic', 'armenian', 'georgian', 'hebrew', 'arabic-thaana',
      'indic', 'thai', 'tibetan', 'myanmar', 'ethiopic', 'khmer', 'mongolian', 'cuneiform'];
    const files = groups.flatMap(group => ['normal', 'italic'].map(style =>
      'Sora-' + group + '-' + style + '.woff2'));
    assert.deepEqual(fs.readdirSync(path.join(dir, 'fonts')).filter(f => f.endsWith('.woff2')).sort(),
      [...files].sort(), 'Unexpected web subsets');
    expected = files.map(name => pathToFileURL(path.join(dir, 'fonts', name)).href);
    await cdp.send('Network.setCacheDisabled', {cacheDisabled: true});
    page.on('request', recordFont);
    // Reuse the archive's file origin so the real stylesheet resolves its
    // relative URLs. Leave the specimen and extracted directory untouched.
    await page.goto(pathToFileURL(path.join(dir, 'sora.css')).href);
    await page.setContent('<!doctype html><html lang="en"><link rel="stylesheet" href="sora.css">' +
      '<body style="font-family:Sora"><p>Summer skies 2026</p><p hidden><i>Summer skies 2026</i></p>');
    await inspect(page, cdp, 'p:first-of-type');
    assert.deepEqual(requests, expected.slice(0, 1), 'Upright Latin should load a single font');
    await page.locator('p[hidden]').evaluate(el => { el.hidden = false; });
    await inspect(page, cdp, 'p i');
    assert.deepEqual(requests, expected.slice(0, 2), 'Italic Latin should add only one font');
    console.log('web Latin-only page loaded just the upright and italic Latin/Cyrillic fonts');
    requests.length = 0;
  }
  await page.goto(pathToFileURL(path.join(dir, 'Specimen.html')).href);
  if (mode === 'static') {
    await page.locator('link[rel="stylesheet"]').evaluate(link => new Promise((resolve, reject) => {
      link.onload = () => resolve();
      link.onerror = () => reject(new Error('Missing sora-static.css'));
      link.href = 'sora-static.css';
    }));
  }
  const selector = 'td, figure span, figure i, .title span, .title i';
  let samples;
  for (const width of widths) {
    await page.setViewportSize({width, height: 840});
    const runs = await inspect(page, cdp, selector);
    await layout(page);
    samples = new Map();
    for (let i = 0; i < runs.length; i += 2) {
      const a = runs[i], b = runs[i + 1];
      assert(!a.italic && b.italic && a.weight === b.weight, 'Unpaired styles for ' + a.text);
      if (a.weight === 400) {
        assert.equal(a.text, b.text);
        samples.set(a.lang, a.text);
      }
    }
    for (const lang of required) assert(samples.has(lang), 'Missing language ' + lang);
    if (expanded.some(lang => samples.has(lang))) {
      for (const lang of expanded) assert(samples.has(lang), 'Missing expanded language ' + lang);
    }
    assert.deepEqual(await page.locator('.range td:first-of-type').evaluateAll(nodes =>
      nodes.map(el => +getComputedStyle(el).fontWeight)), names.map((_, i) => (i + 1) * 100));
    await shot(page, mode + '-' + width);
    for (const target of ['stress', 'languages']) {
      await page.locator('a[href="#' + target + '"]').click();
      await page.waitForURL(url => url.hash === '#' + target);
    }
    console.log(mode, width + 'px', runs.length, 'runs,', samples.size, 'languages');
  }
  if (web) {
    page.off('request', recordFont);
    await cdp.send('Network.setCacheDisabled', {cacheDisabled: false});
    assert.deepEqual(requests.sort(), expected.sort(), 'Expected every web subset in the specimen');
  }
  // Language-specific faces share the same 26 URLs. Count actual requests
  // above, then validate the CSS names and resolve every face independently.
  const faces = await page.evaluate(async () => {
    const records = [...document.fonts];
    await Promise.all(records.map(f => f.load()));
    return records.map(f => ({family: f.family.replaceAll('"', ''), style: f.style, status: f.status}));
  });
  const fileCount = web ? expected.length : mode === 'variable' ? 2 : 16;
  const primary = faces.filter(f => f.family === 'Sora');
  assert.equal(primary.length, fileCount);
  const aliases = faces.filter(f => f.family !== 'Sora');
  const localized = web && fs.readFileSync(path.join(dir, 'sora.css'), 'utf8').includes('Sora Mark ');
  const groups = localized ? ['hebrew', 'arabic-thaana', 'indic', 'thai', 'tibetan',
    'myanmar', 'ethiopic', 'khmer', 'mongolian'] : [];
  assert.deepEqual(aliases.map(f => f.family + '/' + f.style).sort(),
    groups.flatMap(group => ['normal', 'italic'].map(style => 'Sora Mark ' + group + '/' + style)).sort());
  assert(faces.every(f => f.status === 'loaded'), 'Unloaded face in ' + mode);
  await currency(page, cdp, samples);
  console.log(mode, fileCount, 'WOFF2 files loaded, currency widths passed at 16 styles');
  return samples;
}

async function interactive(page, cdp, dir, samples) {
  // Resolve site assets locally. The real site's variable pair can be a
  // different revision, so route just that pair to the release under test.
  const origin = 'https://sora.test';
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    const file = decodeURIComponent(url.pathname.slice(1));
    if (url.origin !== origin || !/^(index\.html|specimen\.(css|js)|sora\.svg|fonts\/[\w.\[\]-]+)$/.test(file)) {
      return route.abort();
    }
    const src = /^fonts\/Sora(-Italic)?\[wght\]\.woff2$/.test(file)
      ? path.join(dir, 'fonts/woff2', path.basename(file)) : path.resolve(values.docs, file);
    if (!fs.existsSync(src)) return route.abort();
    await route.fulfill({path: src});
  });
  const editor = page.locator('#text');
  const check = async () => (await inspect(page, cdp, '#text', true))[0];
  for (const width of widths) {
    await page.setViewportSize({width, height: 840});
    await page.goto(origin + '/index.html?lang=dz');
    const first = await check();
    assert.equal(first.lang, 'dz');
    await page.click('#previous');
    assert.equal((await check()).lang, 'bo');
    await page.click('#next');
    assert.equal((await check()).text, first.text);
    await page.click('#edit-text');
    await editor.fill('Sora');
    await page.locator('#weight').press('Home');
    assert.equal((await check()).weight, 100);
    await page.locator('#weight').press('End');
    await page.locator('#italic').check();
    const bold = await check();
    assert(bold.italic && bold.weight === 800);
    await page.locator('#size').press('Home');
    assert.equal(await editor.evaluate(e => getComputedStyle(e).fontSize), '12px');
    await page.locator('#tracking').press('End');
    assert.equal(await editor.evaluate(e => getComputedStyle(e).letterSpacing), '2.4px');
    await page.click('#more');
    await page.locator('#extras [name=tnum]').check();
    assert.match(await editor.evaluate(e => getComputedStyle(e).fontFeatureSettings), /"tnum"(?! 0)/);
    await page.click('#expand-tester');
    assert.equal(await page.getAttribute('#expand-tester', 'aria-pressed'), 'true');
    await page.keyboard.press('Escape');
    assert.equal(await page.getAttribute('#expand-tester', 'aria-pressed'), 'false');
    await page.click('#reset-tester');
    assert.deepEqual(await check(), first);

    // Exercise the real language detection and script-specific layout in the
    // editor. The full set of samples is already checked in the archive above.
    let total = 0;
    for (const lang of ['bo', 'dz', 'ar', 'ur', 'he', 'dv', 'mn-Mong', 'mnc', 'my', 'km', ...expanded]) {
      if (!samples.has(lang)) continue;
      if (lang === 'bo') await page.click('#previous');
      if (lang === 'dz') await page.click('#next');
      await editor.fill(samples.get(lang));
      for (const italic of [false, true]) {
        await page.locator('#italic').setChecked(italic);
        const run = await check();
        assert.equal(run.lang, lang);
        assert.equal(run.italic, italic);
        if (!['he', 'ka', 'hy', 'am'].includes(lang)) {
          assert(await page.locator('#tracking').isDisabled(), 'Tracking should be disabled for ' + lang);
        }
        await layout(page);
        total++;
      }
    }
    await page.click('#reset-tester');
    await page.locator('#feature-list [data-tag=zero]').click();
    const demo = page.locator('#demo-text');
    assert(!await page.isChecked('#demo-toggle'));
    await inspect(page, cdp, '#demo-text', true);
    const plain = await demo.screenshot();
    await page.check('#demo-toggle');
    assert(!plain.equals(await demo.screenshot()), 'Slashed zero left pixels unchanged');
    await page.click('#try-feature');
    assert(await page.isChecked('#extras [name=zero]'));
    assert.match((await check()).text, /0/);
    await shot(page, 'interactive-' + width, '#tester');
    await page.selectOption('#script', {label: 'Figures & symbols'});
    await page.locator('#characters [title="U+20BF"]').click();
    await page.click('#try-glyph');
    assert.equal((await check()).text, '₿');
    await layout(page);
    assert(!await page.isVisible('#font-error'), 'Font loading failed in interactive specimen');
    console.log('interactive', width + 'px,', total, 'edited runs, controls and slashed zero passed');
  }
}

async function main() {
  fs.mkdirSync(scratch, {recursive: true});
  const zip = fs.statSync(input).isFile();
  const dir = zip ? fs.mkdtempSync(path.join(scratch, 'archive-')) : input;
  let browser;
  try {
    if (zip) extractWebFiles(dir);
    // Headless Chromium on Linux defaults to full hinting, which also rounds
    // every advance to a whole pixel. Turn it off to measure the font's own widths.
    browser = await chromium.launch({
      executablePath: process.env.CHROMIUM_PATH || process.env.CHROMIUM,
      args: ['--font-render-hinting=none']
    });
    console.log('Chromium', browser.version(), input);
    const page = await browser.newPage({offline: true, reducedMotion: 'reduce'});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('requestfailed', request => errors.push(request.url() + ' ' + request.failure().errorText));
    page.on('console', msg => {
      if (/OTS parsing error|Failed to decode downloaded font/.test(msg.text())) errors.push(msg.text());
    });
    const cdp = await page.context().newCDPSession(page);
    await cdp.send('DOM.enable');
    await cdp.send('CSS.enable');
    const lightweight = path.basename(input) === 'Sora-Multilingual-Lightweight.zip' ||
      path.basename(input) === 'Sora-Multilingual-Static-Web.zip' ||
      fs.existsSync(path.join(dir, 'fonts/Sora-Regular.woff2')) ||
      fs.existsSync(path.join(input, 'fonts/otf/SoraInnerAsia'));
    assert(!(lightweight && values.docs), '--docs requires the full or variable ZIP');
    const samples = await packaged(page, cdp, dir, lightweight ? 'lightweight' : 'variable');
    const statics = fs.existsSync(path.join(dir, 'sora-static.css'));
    if (path.basename(input) === 'Sora-Multilingual.zip') assert(statics, 'Missing sora-static.css');
    if (statics) await packaged(page, cdp, dir, 'static');
    if (values.docs) await interactive(page, cdp, dir, samples);
    assert.deepEqual(errors, []);
  } finally {
    if (browser) await browser.close();
    if (zip) fs.rmSync(dir, {recursive: true, force: true});
  }
}

main().catch(error => {console.error(error); process.exitCode = 1;});
