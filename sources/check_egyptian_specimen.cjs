// Run with Playwright and Chromium installed, or set CHROMIUM_PATH to a local Chromium.
'use strict';

const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

async function check(page) {
  await page.goto(pathToFileURL(path.join(__dirname, '../docs/index.html')).href + '?lang=egy');
  const session = await page.context().newCDPSession(page);
  await session.send('DOM.enable');
  await session.send('CSS.enable');
  const {root} = await session.send('DOM.getDocument');
  const {nodeId} = await session.send('DOM.querySelector', {nodeId: root.nodeId, selector: '#measure'});

  // Inspect the actual rendered fonts, since a missing glyph can fall back silently.
  for (const [value, lang, family, companion] of [
    ['ḥtp', 'egy', 'Sora Egyptian Core'],
    ['h\u0323tp', 'egy', 'Sora Egyptian Core'],
    ['𓀀𓐰𓉐', 'egy', 'Sora Egyptian Core'],
    ['𓀀𓐰𓑠', 'egy', 'Sora Egyptian'],
    ['𓀀𓐰𓑠 ع', 'ar', 'Sora Egyptian', 'SoraUrdu-'],
    ['𓀀𓐰𓑠 א', 'he', 'Sora Egyptian', 'Sora-'],
    ['𓀀𓐰𓑠 ฐ', 'th', 'Sora Egyptian', 'Sora-'],
    ['𓀀𓐰𓉐 ع', 'ar', 'Sora Egyptian Core', 'SoraUrdu-'],
    ['Sora', 'und', 'Sora']
  ]) {
    await page.fill('#text', value);
    const state = await page.evaluate(async () => {
      const field = document.querySelector('#text');
      const measure = document.querySelector('#measure');
      const style = getComputedStyle(field);
      await document.fonts.load(style.fontSize + ' ' + style.fontFamily, field.value);
      await document.fonts.ready;
      return [field.lang, style.fontFamily, getComputedStyle(measure).fontFamily,
              document.querySelector('#tracking').disabled];
    });
    assert.equal(state[0], lang, value);
    assert.equal(state[1].split(',')[0].replaceAll('"', ''), family, value);
    assert.equal(state[1], state[2], value);
    assert.equal(state[3], lang !== 'und', value);
    const {fonts} = await session.send('CSS.getPlatformFontsForNode', {nodeId});
    const names = fonts.map(font => font.postScriptName);
    const expected = [lang === 'und' ? 'Sora-' : 'SoraEgyptian-'];
    if (companion) expected.push(companion);
    assert.equal(names.length, expected.length, value + ': ' + names);
    for (const prefix of expected) assert(names.some(name => name.startsWith(prefix)), value + ': ' + names);
  }
}

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
  try {
    await check(await browser.newPage());
    console.log('Passed Egyptian specimen checks for transliteration, mixed scripts and font fallback.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
