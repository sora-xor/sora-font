const text = 'مسلسل';
const checks = [];
for (const style of ['normal','italic']) {
  const faces = await document.fonts.load(style+' 400 36px "Sora Urdu"',text);
  if (!faces.length || faces.some(f=>f.status!=='loaded')) throw Error('CSS failure '+style);
  checks.push(style+' '+faces.length);
}
const links = await Promise.all(files.map(async (name,index) => {
  const face = new FontFace('Probe'+index,'url("woff2/'+encodeURIComponent(name)+'") format("woff2")');
  document.fonts.add(face);
  await face.load();
  if(face.status!=='loaded') throw Error('Failed to load '+name);
  return name;
}));
const shape = (lang,weight) => {
  const el = document.createElement('span');
  el.lang=lang;
  el.dir='rtl';
  el.style.cssText='display:inline-block;font-size:100px;font-weight:'+weight;
  el.textContent=text;
  document.body.appendChild(el);
  const width = el.getBoundingClientRect().width;
  el.remove();
  return width;
};
const widths = [shape('ur',400),shape('ar',400),shape('ur',100),shape('ur',800)];
if (widths[0] === widths[1] || widths[2] === widths[3]) throw Error('Shaping or variations '+widths);
// The original paragraphs can start on a fallback face during font-display: swap.
// Check their actual layout as well as the newly inserted spans, then let WebKit paint.
await document.fonts.ready;
await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(resolve, 1000))));
const originals = ['ur','ar'].map(id => {
  const element = document.getElementById(id);
  const range = document.createRange();
  range.selectNodeContents(element.firstChild);
  return range.getBoundingClientRect().width * 100 / parseFloat(getComputedStyle(element).fontSize);
});
if (originals.some((value,index) => Math.abs(value-widths[index]) > .3) ||
    widths.some((value,index) => Math.abs(value-nativeWidths[index]) > .3))
  throw Error('Web font fallback '+JSON.stringify({widths,originals,nativeWidths}));
return JSON.stringify({checks,woff2:links.length,widths,originals});
