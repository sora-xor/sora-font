// Compare offline WOFF2 rendering with the corresponding uncompressed OTFs.
// node check_multilingual_static_rendering.cjs <extracted-static-web> <extracted-multilingual>
// Set CHROMIUM_PATH to use an existing Chromium binary with Playwright.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const assert = require('node:assert/strict');
const {chromium} = require('playwright');
assert.equal(process.argv.length, 4, 'Provide the static web directory and full release directory');
const [web, release] = process.argv.slice(2).map(arg => path.resolve(arg));

async function check(browser) {
  const page = await browser.newPage();
  const errors = [];
  const assets = new Set();
  page.on('requestfailed', request => errors.push(request.url()));
  page.on('request', request => {
    if (request.resourceType() === 'font') assets.add(path.basename(request.url()));
    if (!request.url().startsWith('file:')) errors.push(request.url());
  });
  page.on('pageerror', error => errors.push(error.message));
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('DOM.enable');
  await cdp.send('CSS.enable');
  await page.goto(pathToFileURL(path.join(web, 'Specimen.html')).href, {timeout: 180000});
  const report = {chromium: browser.version(), viewports: {}, comparisons: []};
  for (const width of [1440,320]) {
    await page.setViewportSize({width, height: 850});
    const overflow = await page.evaluate(async () => {
      await document.fonts.ready;
      return document.documentElement.scrollWidth-innerWidth;
    });
    assert(overflow <= 1, 'Horizontal page overflow '+overflow);
    const {root} = await cdp.send('DOM.getDocument');
    const {nodeIds} = await cdp.send('DOM.querySelectorAll', {
      nodeId:root.nodeId, selector:'td, figure span, figure i, .title span, .title i'
    });
    const faces = new Set();
    for (const nodeId of nodeIds) {
      const {fonts} = await cdp.send('CSS.getPlatformFontsForNode',{nodeId});
      assert(fonts.length);
      for (const face of fonts) {
        assert(face.isCustomFont && /^Sora-/.test(face.postScriptName) && face.glyphCount>0, JSON.stringify(face));
        faces.add(face.postScriptName);
      }
    }
    assert.equal(faces.size,16);
    report.viewports[width] = {runs:nodeIds.length, faces:faces.size, fallback:0, overflow};
  }
  // The specimen above tests vertical text in the DOM. Compare the
  // same strings in horizontal canvas runs for every weight and slant.
  const samples = await page.evaluate(() => Object.fromEntries(
    Array.from(document.querySelectorAll('#languages td, #languages figure span'),
      el => [el.closest('[lang]').lang, {text:el.textContent, direction:getComputedStyle(el).direction}])
  ));
  report.languages = Object.keys(samples);
  const languages = 'en pl tr uk ru kk ba hy ka mn am he ar ur dv hi bn my km th bo dz sux akk uga peo mn-Mong mnc';
  assert.deepEqual([...report.languages].sort(),languages.split(' ').sort());
  const names = ['Thin','ExtraLight','Light','Regular','Medium','SemiBold','Bold','ExtraBold'];
  for (const style of ['normal','italic']) for (let i=0; i<8; i++) {
    const name = 'Sora-'+(style==='normal' ? names[i] : (i===3 ? 'Italic' : names[i]+'Italic'));
    assert(assets.has(name+'.woff2'), name);
    const otf = fs.readFileSync(path.join(release,'fonts/otf', name+'.otf')).toString('base64');
    const n = await page.evaluate(async ({samples,style,weight,otf,name}) => {
      // Give the desktop bytes a unique family so the browser must
      // resolve the CSS and the reference through independent FontFaces.
      const original = new FontFace('SourceOTF', Uint8Array.from(atob(otf),c=>c.charCodeAt(0)),{weight,style});
      await original.load();
      document.fonts.add(original);
      const font = style+' '+weight+' 42px ';
      const loaded = await document.fonts.load(font+'Sora');
      if (loaded.length !== 1 || loaded[0].weight!==weight || loaded[0].style!==style) throw Error(name+' missing');
      const c = document.createElement('canvas');
      c.width=1750; c.height=158;
      const ctx = c.getContext('2d',{willReadFrequently:true});
      ctx.textAlign='left';
      let runs = 0;
      for (const [lang,{text,direction}] of Object.entries(samples)) {
        ctx.direction=direction;
        c.lang=lang;
        ctx.lang=lang;
        function raster(family) {
          ctx.clearRect(0,0,c.width,c.height);
          ctx.font=font+family;
          const w=ctx.measureText(text).width;
          if (!w || w+50>c.width) throw Error(name+' bad text width '+lang);
          ctx.fillText(text,22,98);
          const pixels=ctx.getImageData(0,0,Math.ceil(w)+50,c.height).data;
          return {w,pixels:new Uint32Array(pixels.buffer)};
        }
        const a = raster('SourceOTF'), b = raster('Sora');
        if (a.w!==b.w || !a.pixels.some(p=>p) || a.pixels.some((p,i)=>p!==b.pixels[i])) {
          throw Error(name+' advance or raster mismatch '+lang);
        }
        runs++;
      }
      document.fonts.delete(original);
      return runs;
    }, {samples,style,weight:String(100*(i+1)),otf,name});
    report.comparisons.push({name,exactCanvasMatches:n});
  }
  assert.deepEqual(errors,[]);
  assert.equal(assets.size,16);
  report.matched = report.comparisons.reduce((a,b)=>a+b.exactCanvasMatches,0);
  console.log(JSON.stringify(report,null,2));
}
(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH,headless:true,timeout:120000});
  try { await check(browser); } finally { await browser.close(); }
})().catch(error=>{ console.error(error); process.exitCode=1; });
