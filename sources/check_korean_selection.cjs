// Native Save as PDF and Select All in Chromium's bundled PDF viewer.
// The headless shell has no viewer. Use the full Playwright Chromium build.
'use strict';

const assert = require('node:assert/strict');
const {mkdtempSync, readFileSync, rmSync} = require('node:fs');
const {tmpdir} = require('node:os');
const {join, resolve} = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.PLAYWRIGHT ? resolve(process.env.PLAYWRIGHT) : 'playwright');

async function selection(browser, pdf) {
  const page = await browser.newPage({offline: true});
  try {
    const viewer = page.waitForEvent('framenavigated', frame =>
      frame.url().startsWith('chrome-extension://'));
    await page.goto(pathToFileURL(pdf).href);
    const frame = await viewer;
    await frame.waitForFunction(() => document.querySelector('pdf-viewer')?.documentDimensions?.height > 0);
    await page.mouse.click(470, 260);
    await page.keyboard.press(process.platform === 'darwin' ? 'Meta+a' : 'Control+a');
    // Read the viewer selection directly without overwriting the clipboard.
    const result = await frame.waitForFunction(async () => {
      const viewer = document.querySelector('pdf-viewer');
      const controller = viewer.pluginController || viewer.currentController;
      const selection = await controller.getSelectedText();
      return selection.selectedText ?? selection;
    });
    return await result.jsonValue();
  } finally {
    await page.close();
  }
}

async function main(editor, output) {
  assert(editor, 'Supply the path to SoraKR-Print.html');
  const folder = output ? resolve(output) : mkdtempSync(join(tmpdir(), 'sora-kr-copy-'));
  const browser = await chromium.launch({channel: 'chromium'});
  try {
    const page = await browser.newPage({offline: true});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(pathToFileURL(resolve(editor)).href);
    await page.evaluate(() => window.soraKrFontsReady);
    const sample = readFileSync(join(__dirname, '../output/pdf/SoraKR-Chrome-Whitespace.txt'), 'utf8');
    const long = Array.from({length: 40}, (_, i) =>
      ' '.repeat(i % 10) + Array(2).fill('ᄒᆞᆫ글   ᄆᆞᆯ〯   ᄉᆞᄅᆞᆷ   大韓民國').join('   ')).join('\n');
    const cases = [
      ['whitespace', sample, false],
      ['whitespace-fit', sample, true],
      ['single', '\n\n  ᄆᆞᆯ〯\n\n', false],
      ['rows', '  \n  \n   ᄒᆞᆫ글  \n  \n \n    ᄒᆞᆫ글  \n   \n ', false],
      ['mixed', '\n\n    Sora  KR\n  ᄒᆞᆫ글   ᄆᆞᆯ〯\n\n\n    訓民正音\n   나랏〮말〯ᄊᆞ미\n\n', true],
      ['deep', '\n'.repeat(12) + ' '.repeat(32) + 'ᄆᆞᆯ〯' + ' '.repeat(12) + 'ᄒᆞᆫ글' + '\n'.repeat(10), false],
      ['long-wide', '\n\n' + long + '\n\n\n', false],
      ['long-fit', '\n\n' + long + '\n\n\n', true],
    ];
    for (const [name, source, fit] of cases) {
      await page.locator('#passage').fill(source);
      await page.locator('#size').selectOption(fit ? '14' : '24');
      await page.locator('#weight').selectOption(fit ? '400' : '700');
      await page.locator('#italic').setChecked(fit);
      await page.locator('#fit').setChecked(fit);
      await page.evaluate(() => document.fonts.ready);
      const path = join(folder, name + '.pdf');
      await page.pdf({path, preferCSSPageSize: true, tagged: !fit});
      assert.deepEqual(errors, []);
      assert.equal(await page.locator('#paper').textContent(), source);
      assert.equal(await page.locator('#paper *').count(), 0);
      const text = await selection(browser, path);
      assert.equal(text, source, name);
      console.log('Passed', name, browser.version(), text.length, 'characters', text.split('\n').length - 1, 'breaks');
    }
  } finally {
    await browser.close();
    if (!output) rmSync(folder, {recursive: true, force: true});
  }
}

main(...process.argv.slice(2)).catch(error => {
  console.error(error);
  process.exitCode = 1;
});
