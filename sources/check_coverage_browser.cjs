// Supply an optional kit directory and, for the side-by-side check, a path to Optional.html.
'use strict';

const assert = require('node:assert/strict');
const {resolve} = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.PLAYWRIGHT ? resolve(process.env.PLAYWRIGHT) : 'playwright');

const kit = resolve(process.argv[2] || resolve(__dirname, '../dist/Sora-2.202'));
const widths = [1366, 390, 320];
const reference = new Map();

async function test(browser, file, count, web) {
  const page = await browser.newPage({offline: true});
  const errors = [], requests = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (!request.url().startsWith('file:')) errors.push(request.url());
    if (request.resourceType() === 'font') requests.push(request.url().split('/').pop());
  });
  page.on('requestfailed', request => {
    if (['font', 'stylesheet'].includes(request.resourceType())) errors.push(request.url());
  });

  // Check the fonts used to draw each run, not just the CSS font-family.
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('DOM.enable');
  await cdp.send('CSS.enable');
  await page.goto(pathToFileURL(resolve(kit, file)).href);
  await page.evaluate(() => document.fonts.ready);
  assert.equal(await page.locator('#sample option').count(), count);
  if (web) assert.deepEqual(requests, ['Sora-latin-cyrillic-normal.woff2']);
  const {root} = await cdp.send('DOM.getDocument');
  const {nodeIds} = await cdp.send('DOM.querySelectorAll', {
    nodeId: root.nodeId, selector: '#display, #paragraph',
  });
  assert.equal(nodeIds.length, 2);

  for (const width of widths) {
    await page.setViewportSize({width, height: 900});
    for (const italic of [false, true]) {
      await page.locator('#italic').setChecked(italic);
      for (let i = 0; i < count; i++) {
        const {name, family, dimensions} = await page.evaluate(async index => {
          const picker = document.querySelector('#sample');
          picker.selectedIndex = index;
          picker.dispatchEvent(new Event('change'));
          await new Promise(requestAnimationFrame);
          await document.fonts.ready;
          await new Promise(requestAnimationFrame);
          const name = picker.selectedOptions[0].textContent;
          if (!document.querySelector('#alert').hidden) throw Error('Load failure for ' + name);
          if (document.documentElement.scrollWidth > innerWidth + 1 ||
              [...document.querySelectorAll('button, .proof:not(#measure)')].some(
                node => node.scrollWidth > node.clientWidth + 2)) throw Error('Overflow in ' + name + ' at ' + innerWidth);
          const dimensions = ['display', 'paragraph'].map(id => {
            const node = document.getElementById(id);
            const range = document.createRange();
            range.selectNodeContents(node);
            const rect = range.getBoundingClientRect();
            return [node.lang, node.dir, rect.width, rect.height, getComputedStyle(node).fontStyle];
          });
          return {name, family: document.querySelector('#family').textContent, dimensions};
        }, i);
        const key = [width, italic ? 'italic' : 'normal', name].join(' ');
        assert(dimensions.every(row => row[2] > 0 && row[3] > 0 && row[4] === (italic ? 'italic' : 'normal')), key);
        if (web) assert.deepEqual(dimensions, reference.get(key), key);
        else reference.set(key, dimensions);
        for (const nodeId of nodeIds) {
          const {fonts} = await cdp.send('CSS.getPlatformFontsForNode', {nodeId});
          assert(fonts.length && fonts.every(f => f.isCustomFont && f.familyName === family),
            file + ' fallback in ' + key + ' ' + JSON.stringify(fonts));
        }
      }
    }
  }
  // Verify the real OpenType substitutions on the same text, in both web kits.
  await page.setViewportSize({width: 1366, height: 900});
  await page.selectOption('#sample', '0');
  await page.fill('#paragraph', 'Sora VIỆT Ɵɵ Ǐǐ Ǒ̩ǒ̩');
  for (const caps of ['normal', 'small', 'all']) {
    await page.selectOption('#caps', caps);
    const size = await page.evaluate(async () => {
      await document.fonts.ready;
      const range = document.createRange();
      range.selectNodeContents(document.getElementById('paragraph'));
      return range.getBoundingClientRect().width;
    });
    const key = 'Latin caps ' + caps;
    if (web) assert.equal(size, reference.get(key));
    else reference.set(key, size);
  }
  assert.equal(new Set(['normal', 'small', 'all'].map(c => reference.get('Latin caps ' + c))).size, 3);
  await page.click('#reset');
  assert.equal(await page.inputValue('#caps'), 'normal');
  assert.deepEqual(errors, []);
  console.log(file, count, 'samples in upright and italic at', widths.join(', '), 'px passed.');
  await page.close();
}

async function compare(browser, file) {
  const page = await browser.newPage({offline: true});
  const errors = [], requests = new Set();
  page.on('pageerror', error => errors.push(error.message));
  page.on('requestfailed', request => errors.push(request.url()));
  page.on('request', request => {
    if (request.resourceType() === 'font') requests.add(request.url());
  });
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('DOM.enable');
  await cdp.send('CSS.enable');
  await page.goto(pathToFileURL(resolve(file)).href);
  const pair = await page.locator('.pair .ink').allTextContents();
  assert.equal(pair.length, 2);
  assert.equal(pair[0], pair[1]);
  assert(pair[0].includes('န့်꠸') && pair[0].includes('န့်꠹'));
  const {root} = await cdp.send('DOM.getDocument');
  const {nodeIds} = await cdp.send('DOM.querySelectorAll', {nodeId: root.nodeId, selector: '.ink'});
  assert.equal(nodeIds.length, 13);
  const settings = [[500, false, false], [800, true, false], [100, false, true], [800, true, true]];
  for (const width of [1270, 860, 390, 320]) {
    await page.setViewportSize({width, height: 920});
    for (const setting of settings) {
      await page.evaluate(async ([weight, italic, tabular]) => {
        const slider = document.querySelector('#weight');
        slider.value = weight;
        document.querySelector('#italic').checked = italic;
        document.querySelector('#tabular').checked = tabular;
        slider.dispatchEvent(new Event('input', {bubbles: true}));
        await new Promise(requestAnimationFrame);
        await document.fonts.ready;
        for (const el of document.querySelectorAll('body, .ink, .tile, .pair, section')) {
          if (el.scrollWidth > el.clientWidth + 1) throw Error('Overflow at ' + innerWidth + ' in ' + el.className);
        }
      }, setting);
      for (const nodeId of nodeIds) {
        const {fonts} = await cdp.send('CSS.getPlatformFontsForNode', {nodeId});
        assert(fonts.length && fonts.every(f => f.isCustomFont && f.familyName === 'Sora'), JSON.stringify(fonts));
      }
    }
  }
  for (const release of ['2.200', '2.201']) {
    assert.equal([...requests].filter(url => url.includes('/Sora-' + release + '/')).length, 2);
  }
  await page.click('#reset');
  assert.equal(await page.inputValue('#weight'), '500');
  assert(!await page.isChecked('#italic') && !await page.isChecked('#tabular'));
  assert.deepEqual(errors, []);
  console.log('Optional.html passed 16 layouts with both local font pairs in Chromium', browser.version());
  await page.close();
}

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
  try {
    await test(browser, 'index.html', 31, false);
    await test(browser, 'Web/Specimen.html', 29, true);
    if (process.argv[3]) await compare(browser, process.argv[3]);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
