// Playwright driver for check_korean_browser.py.
'use strict';

const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join, resolve} = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.PLAYWRIGHT ? resolve(process.env.PLAYWRIGHT) : 'playwright');

async function main(folder, editor, ...styles) {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
  try {
    for (const style of styles) {
      const page = await browser.newPage();
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.goto(pathToFileURL(join(folder, style + '.html')).href);
      await page.evaluate(() => document.fonts.ready);
      const before = await page.locator('body').innerHTML();
      // Print once from the screen layout. Preloading the print media fonts
      // before this call can hide missing glyphs on the first print.
      await page.pdf({path: join(folder, style + '.pdf'), preferCSSPageSize: true});

      assert.equal(await page.locator('body').innerHTML(), before);
      assert.deepEqual(errors, []);
      await page.emulateMedia({media: 'print'});
      const faces = await page.evaluate(async () => {
        await new Promise(requestAnimationFrame);
        await document.fonts.ready;
        return [...document.fonts].filter(f => f.status !== 'unloaded')
          .map(f => ({family: f.family, style: f.style, status: f.status}));
      });
      assert(faces.length && faces.every(f => f.status === 'loaded' && f.style === style),
        'Unexpected print fonts ' + JSON.stringify(faces));

      // A missing character can copy correctly from a local fallback font.
      const cdp = await page.context().newCDPSession(page);
      await cdp.send('DOM.enable');
      await cdp.send('CSS.enable');
      const {root} = await cdp.send('DOM.getDocument');
      const {nodeIds} = await cdp.send('DOM.querySelectorAll', {nodeId: root.nodeId, selector: 'div'});
      const families = new Set();
      for (const nodeId of nodeIds) {
        const {fonts} = await cdp.send('CSS.getPlatformFontsForNode', {nodeId});
        assert(fonts.length && fonts.every(f => f.isCustomFont),
          'Unexpected fallback in ' + style + ' ' + JSON.stringify(fonts));
        for (const font of fonts) families.add(font.familyName);
      }
      const hasHelper = await page.locator('script[src]').count();
      const expected = hasHelper ? ['Sora KR', 'Sora KR Print'] : ['Sora KR'];
      assert.deepEqual(families, new Set(expected));
      assert.deepEqual(errors, []);
      await page.close();
    }

    // Exercise the actual offline editor and its beforeprint/afterprint hooks
    // across consecutive print jobs, including the four-page PDFKit case.
    const page = await browser.newPage({offline: true});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(pathToFileURL(editor).href);
    await page.evaluate(async () => {
      await window.soraKrFontsReady;
      await document.fonts.ready;
    });
    assert.match(await page.locator('#passage').evaluate(node => getComputedStyle(node).fontFamily),
      /^"?Sora KR"?[, ]/, 'The preview must use the Sora KR font');
    const passage = readFileSync(join(folder, 'passage.txt'), 'utf8');
    const lines = readFileSync(join(folder, 'lines.txt'), 'utf8');
    const blanks = readFileSync(join(folder, 'blanks.txt'), 'utf8');
    const native = readFileSync(join(folder, 'native.txt'), 'utf8');
    const chain = readFileSync(join(folder, 'chain.txt'), 'utf8');
    const literal = readFileSync(join(folder, 'literal.txt'), 'utf8');
    await page.locator('#weight').selectOption('700');
    for (const style of styles) {
      await page.locator('#italic').setChecked(style === 'italic');
      for (const [layout, source, size] of [['passage', passage, '14'], ['wide', lines, '24'], ['fit', lines, '24']]) {
        await page.locator('#passage').fill(source);
        await page.locator('#size').selectOption(size);
        await page.locator('#fit').setChecked(layout === 'fit');
        await page.evaluate(() => document.fonts.ready);
        const path = join(folder, style + '-' + layout + '.pdf');
        await page.pdf({path, preferCSSPageSize: true, tagged: true});
        assert.deepEqual(errors, []);
        assert.equal(await page.locator('#passage').inputValue(), source);
        assert.equal(await page.locator('#paper').textContent(), source);
      }

      // Print directly through Chromium, without touching the download
      // button. Verify the print-only spans disappear after each job.
      await page.locator('#passage').fill(native);
      await page.locator('#size').selectOption('24');
      for (const fit of [false, true]) {
        await page.locator('#fit').setChecked(fit);
        await page.evaluate(() => document.fonts.ready);
        const path = join(folder, style + (fit ? '-native-fit.pdf' : '-native.pdf'));
        await page.pdf({path, preferCSSPageSize: true, tagged: !fit});
        assert.deepEqual(errors, []);
        assert.equal(await page.locator('#passage').inputValue(), native);
        assert.equal(await page.locator('#paper').textContent(), native);
        assert.equal(await page.locator('#paper *').count(), 0);
      }

      // Consecutive pairs of empty lines tie every paragraph to the next.
      // The first page must be tall enough before print formatting starts.
      await page.locator('#passage').fill(chain);
      await page.locator('#fit').uncheck();
      await page.evaluate(() => document.fonts.ready);
      await page.pdf({path: join(folder, style + '-chain.pdf'), preferCSSPageSize: true});
      assert.equal(await page.locator('#paper').textContent(), chain);
      assert.deepEqual(errors, []);

      // Exercise the editor's own offline download, separate from Chrome's
      // print dialog. Use the same page to catch stale font or layout state.
      await page.locator('#passage').fill(blanks);
      await page.locator('#size').selectOption('24');
      for (const fit of [false, true]) {
        await page.locator('#fit').setChecked(fit);
        await page.evaluate(() => document.fonts.ready);
        const [download] = await Promise.all([
          page.waitForEvent('download', {timeout: 120000}),
          page.locator('#download').click(),
        ]);
        const suffix = fit ? '-blanks-fit.pdf' : '-blanks.pdf';
        await download.saveAs(join(folder, style + suffix));
        assert.deepEqual(errors, []);
        assert.equal(await page.locator('#passage').inputValue(), blanks);
      }

      // Exercise both exports with no Chrome-specific space separators.
      await page.locator('#reader').selectOption('literal');
      assert(await page.locator('#literal-help').isVisible());
      await page.locator('#fit').setChecked(style === 'italic');
      await page.locator('#passage').fill(literal);
      await page.evaluate(() => document.fonts.ready);
      await page.pdf({path: join(folder, style + '-literal.pdf'), preferCSSPageSize: true,
        tagged: style === 'normal'});
      assert.equal(await page.locator('#paper').textContent(), literal);
      assert.equal(await page.locator('#paper *').count(), 0);
      const [copy] = await Promise.all([
        page.waitForEvent('download', {timeout: 120000}),
        page.locator('#download').click(),
      ]);
      await copy.saveAs(join(folder, style + '-note.pdf'));
      assert.equal(await page.locator('#passage').inputValue(), literal);
      assert.deepEqual(errors, []);
      await page.locator('#reader').selectOption('chrome');
      assert(await page.locator('#chrome-help').isVisible());
    }
    await page.close();
  } finally {
    await browser.close();
  }
}

main(...process.argv.slice(2)).catch(err => {
  console.error(err);
  process.exitCode = 1;
});
