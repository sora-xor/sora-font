#!/usr/bin/env node
// Run from the repository root with Playwright and the font build environment.
// node sources/check_multilingual_web_spacing.cjs dist/Sora-Multilingual-Web.zip fonts
'use strict';

const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright');

const [archive = 'dist/Sora-Multilingual-Web.zip', fonts = 'fonts'] = process.argv.slice(2);
const python = process.env.PYTHON || 'python3';
const examples = JSON.parse(execFileSync(python, ['-B', '-c', `
import json
from check_multilingual_spacing import SAMPLES, EXTENDED, MONGOLIAN_JOINS
from multilingual_web import GROUPS, RUN_SAMPLES
samples = [(lang, text) for _, lang, _, *texts in SAMPLES + EXTENDED for text in texts]
samples += [('mn', text) for text in MONGOLIAN_JOINS]
samples += [('km', text) for text in ('ហឺរីរ៉ូ', '(រ៉្វា)', '(រួ)')]
samples += [pair for _, words in GROUPS.values() for pair in words]
samples += [pair for words in RUN_SAMPLES.values() for pair in words if pair not in samples]
# Repeat the reviewed punctuation and mark cases without the helper class.
plain = [('mn-Mong' if lang == 'mn' else lang, text, False)
         for words in RUN_SAMPLES.values() for lang, text in words]
print(json.dumps([('mn-Mong' if lang == 'mn' else lang, text) for lang, text in samples] + plain))
`], {cwd: 'sources'}));

// Keep the release stylesheet URLs intact. Answer all requests locally.
function member(name) {
  return execFileSync('unzip', ['-p', archive, name], {maxBuffer: 2 ** 22});
}

// Use DOM runs here. The script used to shape a quote or space can depend
// on which side of a language boundary it sits on.
async function verifyBilingual(page, styles) {
  await page.addStyleTag({content: member('sora-bilingual.css').toString()});
  const count = await page.evaluate(async styles => {
    document.body.innerHTML = `
      <style>p {width: max-content; font-size: 48px} #full p, #full span {font-family: Reference}</style>
      <section>
        <p lang="en">Read <span lang="bn">বাংলা </span>now.</p>
        <p lang="en">Read <span lang="bn">বাংলা</span> now.</p>
        <p lang="en">See (<span lang="bn">মেনু</span>)</p>
        <p lang="en">See <span lang="bn">(লেবু)</span></p>
        <p lang="en">“<span lang="bn">তুমি কি আসবে?</span>” she asked.</p>
        <p lang="bn">মেঘলা ডাকল, <span lang="en">“Ready?”</span></p>
        <p lang="bn">বৈঠকের আগে <span lang="en">Save </span>চাপুন।</p>
      </section>`;
    const split = document.querySelector('section');
    for (const run of split.children) run.className = 'sora-bilingual';
    const full = document.body.appendChild(split.cloneNode(true));
    full.id = 'full';
    let checked = 0;
    for (const style of styles) {
      document.body.style.fontStyle = style;
      for (const weight of [100, 250, 400, 550, 800]) {
        // Check ordinary inheritance and the optional proof slider variable.
        document.body.style.fontWeight = weight === 550 ? '' : weight;
        document.body.style.setProperty('--sora-weight', weight === 550 ? weight : '');
        await new Promise(requestAnimationFrame);
        await document.fonts.ready;
        for (const run of split.querySelectorAll('[lang]')) {
          const actual = Number(getComputedStyle(run).fontWeight);
          if (actual !== weight)
            throw new Error(`Unexpected ${run.lang} weight ${actual} for ${weight}`);
        }
        for (const [i, run] of [...split.children].entries()) {
          const expected = full.children[i].getBoundingClientRect().width;
          const actual = run.getBoundingClientRect().width;
          if (actual !== expected)
            throw new Error(`${style} ${weight} "${run.textContent}" expected ${expected}, got ${actual}`);
          checked++;
        }
      }
    }
    return checked;
  }, styles);
  console.log(count, 'bilingual widths and weights matched.');
}

async function verify(page) {
  const downloads = new Set();
  const errors = [];
  const styles = ['normal', 'italic'];
  const weights = [100, 400, 575, 800];
  const rules = styles.map(style => `@font-face {
    font-family: Reference;
    src: url("/${style}.ttf") format("truetype");
    font-weight: 100 800;
    font-style: ${style};
  }`).join('\n');
  await page.route('**/*', route => {
    const name = new URL(route.request().url()).pathname.slice(1);
    if (!name) return route.fulfill({contentType: 'text/html', body: `<!doctype html>
      <meta charset="utf-8"><link rel="stylesheet" href="sora.css">
      <link rel="stylesheet" href="sora-marks.css">
      <style>${rules} body {font-family: Sora}</style><body></body>`});
    if (['sora.css', 'sora-marks.css'].includes(name))
      return route.fulfill({contentType: 'text/css', body: member(name)});
    if (/^(normal|italic)\.ttf$/.test(name)) {
      const suffix = name === 'normal.ttf' ? '' : '-Italic';
      const file = path.join(fonts, 'variable', 'Sora' + suffix + '[wght].ttf');
      return route.fulfill({contentType: 'font/ttf', body: fs.readFileSync(file)});
    }
    if (/^fonts\/Sora-[a-z-]+-(normal|italic)\.woff2$/.test(name) && !downloads.has(name)) {
      downloads.add(name);
      return route.fulfill({contentType: 'font/woff2', body: member(name)});
    }
    errors.push('Unexpected or repeated request for ' + name);
    return route.abort();
  });
  await page.goto('https://sora.test/');
  const differences = await page.evaluate(async ({examples, styles, weights}) => {
    const canvas = document.body.appendChild(document.createElement('canvas'));
    canvas.width = 1600;
    canvas.height = 180;
    const ctx = canvas.getContext('2d', {willReadFrequently: true});
    const runs = examples.map(([lang, text, scoped = true]) => {
      const node = document.body.appendChild(document.createElement('span'));
      node.lang = lang;
      node.textContent = text;
      if (scoped) node.className = 'sora-run';
      node.dir = ['he', 'ar', 'ur', 'dv'].includes(lang) ? 'rtl' : 'ltr';
      return node;
    });
    const result = [];
    for (const style of styles) {
      document.body.style.fontStyle = style;
      await document.fonts.load(style + ' 400 60px Reference');
      await new Promise(requestAnimationFrame);
      await document.fonts.ready;
      for (const node of runs) {
        const family = getComputedStyle(node).fontFamily;
        const text = node.textContent;
        canvas.lang = ctx.lang = node.lang;
        ctx.direction = node.dir;
        ctx.textAlign = 'left';
        ctx.fontKerning = 'normal';
        for (const weight of weights) {
          function draw(face) {
            ctx.font = style + ' ' + weight + ' 60px ' + face;
            const width = ctx.measureText(text).width;
            const span = Math.round(width) + 100;
            if (span > canvas.width) throw new Error('Canvas too narrow for ' + text);
            ctx.clearRect(0, 0, span, canvas.height);
            ctx.fillText(text, 50, 105);
            const image = ctx.getImageData(0, 0, span, canvas.height);
            return {width, pixels: new Uint32Array(image.data.buffer)};
          }
          const expected = draw('Reference');
          const actual = draw(family);
          // Blink sums fractional advances independently for each CSS range.
          if (Math.abs(expected.width - actual.width) > 0.001 ||
              expected.pixels.some((value, i) => actual.pixels[i] !== value)) {
            result.push({family, text, style, weight, expected: expected.width, actual: actual.width});
          }
        }
      }
    }
    return result;
  }, {examples, styles, weights});
  const files = execFileSync('unzip', ['-Z1', archive], {encoding: 'utf8'}).split('\n');
  if (files.includes('sora-bilingual.css')) await verifyBilingual(page, styles);
  assert.deepEqual(errors, []);
  assert.equal(downloads.size, 26, 'Expected one download of each webfont');
  assert.equal(differences.length, 0,
    differences.length + ' web spacing mismatches, first few ' + JSON.stringify(differences.slice(0, 5)));
  console.log(examples.length * styles.length * weights.length,
    'Chromium runs matched the original TTFs with', downloads.size, 'webfont requests.');
}

(async () => {
  // Full hinting, the headless default on Linux, rounds advances to whole
  // pixels and would hide spacing differences smaller than that.
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH, args: ['--font-render-hinting=none']
  });
  try { await verify(await browser.newPage()); }
  finally { await browser.close(); }
})().catch(err => {console.error(err); process.exitCode = 1;});
