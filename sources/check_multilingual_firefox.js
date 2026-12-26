// Executed by check_multilingual_firefox.py on the extracted release specimen.
const [mode, letters, codepoints, staticOnly] = arguments;
window.soraResult = null;
const done = value => { window.soraResult = value; };
async function inspect() {
  if (mode === 'static' && !staticOnly) {
    const link = document.querySelector('link[rel=stylesheet]');
    await new Promise((resolve, reject) => {
      link.onload = resolve;
      link.onerror = () => reject(Error('Missing static stylesheet'));
      link.href = 'sora-static.css';
    });
  }
  const faces = [...document.fonts];
  if (faces.length !== ({static:16, variable:2, web:26}[mode])) throw Error('Unexpected font face count');
  await Promise.all(faces.map(face => face.load()));
  const result = {mode, faces: faces.length, scripts: 0, rtl: 0, vertical: 0,
                  accents: 0, equivalent: 0, errors: []};
  const check = (ok, msg) => { if (!ok) result.errors.push(msg); };
  const rows = [...document.querySelectorAll('#languages td:first-of-type, #languages figure span')];
  result.languages = rows.map(row => row.closest('[lang]').lang);
  let expected = 'en pl tr uk ru kk ba mn he ar ur dv my km bo dz sux akk uga peo mn-Mong mnc';
  if (codepoints >= 4349) expected += ' hi bn hy ka am th';
  for (const lang of expected.split(' ')) check(result.languages.includes(lang), lang + ' missing');
  const weights = [100, 200, 300, 400, 500, 600, 700, 800];
  if (mode !== 'static') weights.push(275, 515, 675);
  // A successful FontFace.load alone cannot detect a partially missing run.
  // If any advance comes from a fallback face, changing its width will reveal it.
  for (const probe of ['Probe0', 'Probe1']) {
    document.fonts.add(await new FontFace(probe, 'url("./' + probe + '.ttf")').load());
  }
  const stage = document.createElement('div');
  stage.style.cssText = 'position:absolute;top:0;left:0;visibility:hidden;white-space:pre';
  const runs = [];
  for (const row of rows) {
    const lang = row.closest('[lang]').lang;
    const rtl = ['he', 'ar', 'ur', 'dv'].includes(lang);
    const vertical = ['mnc', 'mn-Mong'].includes(lang);
    const css = getComputedStyle(row);
    check((css.direction === 'rtl') === rtl, 'Direction mismatch ' + lang);
    check((css.writingMode === 'vertical-lr') === vertical, 'Orientation mismatch ' + lang);
    for (const weight of weights) for (const style of ['normal', 'italic']) {
      const sample = document.createElement('span');
      sample.lang = lang;
      sample.textContent = row.textContent;
      sample.dir = css.direction;
      sample.style.cssText = 'display:block;width:max-content;height:max-content;' +
        'font:' + style + ' ' + weight + ' 36px Sora, Probe0;' +
        'writing-mode:' + css.writingMode + ';text-orientation:' + css.textOrientation;
      stage.appendChild(sample);
      runs.push({sample, vertical, rtl, label: [lang, style, weight].join(' ')});
    }
  }
  document.body.appendChild(stage);
  const length = ({sample, vertical}) => sample.getBoundingClientRect()[vertical ? 'height' : 'width'];
  const boundaries = run => {
    const {sample, vertical, rtl, label} = run;
    const indexes = [...sample.textContent.matchAll(/\p{L}/gu)];
    const pos = ({index, 0: glyph}) => {
      const range = document.createRange();
      range.setStart(sample.firstChild, index);
      range.setEnd(sample.firstChild, index + glyph.length);
      return range.getBoundingClientRect()[vertical ? 'top' : 'left'];
    };
    const delta = pos(indexes.at(-1)) - pos(indexes[0]);
    check(rtl ? delta < 0 : delta > 0, 'Unexpected glyph order ' + label);
    if (rtl) result.rtl++;
    if (vertical) result.vertical++;
    result.scripts++;
    return length(run);
  };
  const advances = runs.map(boundaries);
  for (const {sample} of runs) sample.style.fontFamily = 'Sora, Probe1';
  for (const [i, run] of runs.entries()) {
    check(advances[i] > 0 && Math.abs(advances[i] - length(run)) < .01, 'Fallback ' + run.label);
  }
  // Prove the two controls have distinct advances in every script.
  const controls = runs.filter((_, i) => i % (weights.length * 2) === 0);
  for (const {sample} of controls) sample.style.fontFamily = 'Probe0';
  const widths = controls.map(length);
  for (const {sample} of controls) sample.style.fontFamily = 'Probe1';
  controls.forEach((run, i) => check(length(run) > widths[i], 'Missing control ' + run.label));
  stage.remove();

  // Inspect alpha bands so an acute that lands on a base or a retained i dot
  // is visible even if advances pass. Include all supported Cyrillic letters.
  const canvas = document.createElement('canvas');
  canvas.lang = 'uk';
  // Read one raster per weight and style. Individual readbacks block
  // Firefox's rendering process and are expensive on a software renderer.
  const width = 182, height = 160, columns = 16;
  const cases = [...letters].map(letter => {
    const text = letter + '\u0301';
    const nfc = text.normalize('NFC'), nfd = text.normalize('NFD');
    return {letter, text, other: nfc === nfd ? null : nfc === text ? nfd : nfc};
  });
  canvas.width = columns * width;
  canvas.height = Math.ceil(cases.length * 2 / columns) * height;
  const ctx = canvas.getContext('2d', {willReadFrequently: true});
  for (const weight of weights) for (const style of ['normal', 'italic']) {
    ctx.font = style + ' ' + weight + ' 96px Sora';
    await new Promise(resolve => setTimeout(resolve, 0));
    const label = style + ' ' + weight + ' ';
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (const [index, {text, other}] of cases.entries()) {
      const x = (2*index % columns) * width + 16;
      const y = Math.floor(2*index / columns) * height + 128;
      ctx.fillText(text, x, y);
      if (other) ctx.fillText(other, x + width, y);
    }
    const data = ctx.getImageData(0,0,canvas.width,canvas.height).data;
    for (const [index, {letter, text, other}] of cases.entries()) {
      const start = Math.floor(2*index / columns) * height * canvas.width + (2*index % columns)*width;
      let same = true;
      const advance = ctx.measureText(letter).width;
      const bands = [];
      for (let y = 0; y < height; y++) {
        let left = width, right = -1;
        for (let x = 0, i = 4*(start+y*canvas.width)+3; x < width; x++, i += 4) {
          if (other && data[i] !== data[i + 4*width]) same = false;
          if (data[i] > 96) { left = Math.min(x, left); right = x; }
        }
        if (right < 0) continue;
        const prev = bands.at(-1);
        if (prev && prev.bottom === y-1) {
          prev.bottom = y;
          prev.left = Math.min(prev.left, left);
          prev.right = Math.max(prev.right, right);
        } else bands.push({left, right, top:y, bottom:y});
      }
      result.accents++;
      check(Math.abs(ctx.measureText(text).width - advance) < .1, 'Changed advance ' + label + text);
      const [mark, base] = bands;
      check(base && mark.top > 0 && base.top - mark.bottom < 22 &&
          mark.bottom - mark.top >= 11 && mark.bottom - mark.top <= 25 &&
          (mark.left + mark.right) / 2 > 16 && (mark.left + mark.right) / 2 < 25 + advance,
          'Accent placement ' + label + text);
      if ('іј'.includes(letter)) check(bands.length === 2, 'Retained dot ' + label + text);
      if (other) {
        check(same, 'NFC/NFD mismatch ' + label + text);
        result.equivalent++;
      }
    }
  }
  return result;
}
inspect().then(done, e => done({exception: String(e) + '\n' + e.stack}));
