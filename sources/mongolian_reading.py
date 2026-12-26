"""Build an offline Mongolian reading proof from the two variable webfonts."""

from base64 import b64encode
from html import escape
from pathlib import Path
from string import Template


# Article 1 of the Universal Declaration of Human Rights in both
# scripts. Keep U+202F and U+180E intact when editing the sample.
TRADITIONAL = (
    "ᠬᠦᠮᠦᠨ ᠪᠦᠷ ᠲᠥᠷᠥᠵᠦ ᠮᠡᠨᠳᠡᠯᠡᠬᠦ ᠡᠷᠬᠡ ᠴᠢᠯᠥᠭᠡ ᠲᠡᠢ᠂ ᠠᠳᠠᠯᠢᠬᠠᠨ ᠨᠡᠷ᠎ᠡ ᠲᠥᠷᠥ ᠲᠡᠢ᠂ ᠢᠵᠢᠯ "
    "ᠡᠷᠬᠡ ᠲᠡᠢ ᠪᠠᠢᠠᠭ᠃ ᠣᠶᠤᠨ ᠤᠬᠠᠭᠠᠨ᠂ ᠨᠠᠨᠳᠢᠨ ᠴᠢᠨᠠᠷ ᠵᠠᠶᠠᠭᠠᠰᠠᠨ ᠬᠦᠮᠦᠨ ᠬᠡᠭᠴᠢ ᠥᠭᠡᠷ᠎ᠡ "
    "ᠬᠣᠭᠣᠷᠣᠨᠳᠣ᠎ᠨ ᠠᠬᠠᠨ ᠳᠡᠭᠦᠦ ᠢᠨ ᠦᠵᠢᠯ ᠰᠠᠨᠠᠭᠠ ᠥᠠᠷ ᠬᠠᠷᠢᠴᠠᠬᠥ ᠤᠴᠢᠷ ᠲᠠᠢ᠃"
)
CYRILLIC_TEXT = (
    "Хүн бүр төрж мэндлэхэд эрх чөлөөтэй, адилхан нэр төртэй, ижил эрхтэй "
    "байдаг. Оюун ухаан, нандин чанар заяасан хүн гэгч өөр хоорондоо ахан "
    "дүүгийн үзэл санаагаар харьцах учиртай."
)

WEIGHTS = ("Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold")


def reading_proof(fonts: Path, license_file: Path) -> str:
    """Use the edition directory containing woff2/ and the original Unicode text."""
    def embed(name):
        return b64encode((fonts / "woff2" / name).read_bytes()).decode("ascii")

    choices = []
    for weight, name in enumerate(WEIGHTS, start=1):
        value = weight * 100
        checked = " checked" if value == 400 else ""
        choices.append(f"""<label title="{name}">
<input type="radio" name="weight" value="{value}" data-name="{name}" aria-label="{value} {name}"{checked}>
<span class="word" lang="mn-Mong" style="font-weight:{value}" aria-hidden="true">ᠮᠣᠩᠭᠣᠯ</span>
<span class="number">{value}</span></label>""")
    return PAGE.substitute(
        roman=embed("Sora[wght].woff2"), italic=embed("Sora-Italic[wght].woff2"),
        choices="\n".join(choices), traditional=escape(TRADITIONAL), cyrillic=escape(CYRILLIC_TEXT),
        license=escape(license_file.read_text(encoding="utf-8")),
    )


PAGE = Template("""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#faf9f6">
<title>Sora · Mongolian reading proof</title>
<style>
@font-face {font-family:Sora;src:url("data:font/woff2;base64,$roman") format("woff2");font-weight:100 800}
@font-face {font-family:Sora;src:url("data:font/woff2;base64,$italic") format("woff2");font-weight:100 800;font-style:italic}
* { box-sizing:border-box }
:root {
  --red:#d51d29; --ink:#191918; --muted:#625f5c; --paper:#faf9f6; --line:1px solid #d5d2cd;
  --w:400; --size:26px; --opsz:14; --style:normal; --gap:clamp(2rem,5vw,5.5rem);
  color:var(--ink); background:var(--paper); font:400 100%/1.5 Sora,sans-serif; font-synthesis:none;
}
body { width:min(90%,91rem); margin:auto }
h1,h2,p,fieldset,button,input { margin:0; padding:0; border:0; font:inherit }
button,label,input { cursor:pointer }
button { background:none; color:inherit }
button:focus-visible,input:focus-visible,label:has(input[type=radio]:focus-visible) { outline:2px solid var(--ink); outline-offset:.3rem }
button:hover, label:hover { color:var(--red) }
::selection { color:white; background:var(--red) }
[hidden] { display:none !important }
.sr,input[type=radio] { position:absolute; clip-path:inset(50%); width:1px; height:1px; overflow:hidden }
header,.brand,header button,footer,.tools,.switch,.scale label,.resize,.kicker,h2 { display:flex; align-items:center }
header,footer,.tools,h2 { justify-content:space-between }
header { border-bottom:2px solid; padding-block:1.1rem; gap:1.75rem; font-size:.88rem; font-weight:520 }
.brand { font-size:1.8rem; line-height:1; letter-spacing:-.055em; font-weight:690; gap:.5rem }
.brand svg { width:1em; fill:var(--red) }
header button { margin-left:auto; gap:.55rem; min-height:2.75rem }
header button svg,h2 svg { width:1.25rem; height:1.25rem; stroke:currentColor; stroke-width:1.65; fill:none }
.intro,.pair { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); column-gap:var(--gap) }
.intro { align-items:center; padding-block:clamp(1.65rem,3.2vw,3.4rem) }
h1 { font-weight:var(--w); font-style:var(--style); font-size:min(6.85vw,6.85rem); line-height:1.15; letter-spacing:-.018em; white-space:nowrap }
.kicker { gap:.7em; font-size:clamp(.875rem,1.15vw,1.1rem); font-weight:500; margin-top:.95rem }
.kicker b { font-weight:700; font-variant-numeric:tabular-nums; color:var(--red) }
.scale { display:grid; grid-template-columns:repeat(8,minmax(0,1fr)); min-width:0; gap:.1rem }
.scale label { flex-direction:column; justify-content:space-between; gap:.7rem; position:relative }
.word,.traditional { writing-mode:vertical-lr; text-orientation:sideways; letter-spacing:normal; line-height:1.5; word-break:normal; overflow-wrap:normal; hyphens:none }
.word { white-space:nowrap; font-style:var(--style); font-size:min(3.1vw,3.1rem) }
.number { font-size:clamp(.72rem,1vw,.88rem); font-weight:500; font-variant-numeric:tabular-nums }
.scale input:checked ~ span { color:var(--red) }
.scale input:checked ~ .number { font-weight:700 }
.scale input:checked ~ .number::after { position:absolute; content:""; width:1.6rem; height:2px; background:currentColor; left:50%; bottom:-.28rem; transform:translateX(-50%) }
.tools { border-block:var(--line); font-size:.9rem; font-weight:520; gap:clamp(1rem,2vw,1.75rem) }
.switch { gap:1.75rem }
.switch label { position:relative; padding:1.2rem 0 }
.switch label:has(:checked) { color:var(--red) }
.switch label:has(:checked)::after { content:""; position:absolute; inset:auto 0 -1px; height:3px; background:var(--red) }
.resize { gap:.75rem; margin-left:auto }
.optical { display:grid; grid-template-columns:auto 1fr; align-content:center; column-gap:.55rem; min-width:13.5rem; min-height:2.75rem; white-space:nowrap }
.optical input { grid-row:1/3; align-self:center; width:1.1rem; height:1.1rem; accent-color:var(--red) }
.optical span { font-size:.8rem; color:var(--muted) }
.optical:has(:disabled),.optical input:disabled { color:var(--muted); cursor:default }
input[type=range] { width:clamp(7rem,14vw,15rem); height:2.5rem; background:none; appearance:none }
input[type=range]::-webkit-slider-runnable-track { height:2px; background:var(--ink) }
input[type=range]::-moz-range-track { height:2px; background:var(--ink) }
input[type=range]::-webkit-slider-thumb { appearance:none; background:var(--ink); border-radius:50%; height:1rem; width:1rem; margin-top:calc(1px - .5rem) }
input[type=range]::-moz-range-thumb { border:0; background:var(--ink); border-radius:50%; height:1rem; width:1rem }
output { font-variant-numeric:tabular-nums; text-align:right; min-width:3.25rem }
#reset { color:var(--muted); min-height:2.75rem }
#reset:hover { color:var(--red) }
.pair { padding-block:clamp(2rem,3.25vw,3.4rem); position:relative }
.pair + .pair { border-top:var(--line) }
.pair::after { content:""; position:absolute; top:2.5rem; bottom:2.5rem; left:50%; border-left:var(--line) }
h2 { font-size:.9rem; font-weight:580; margin-bottom:1.5rem }
h2 svg { color:var(--red); margin-right:.55rem; stroke-width:2 }
h2 small { margin-left:auto; font:480 .83rem/1.6 Sora,sans-serif; color:var(--muted) }
.pair p { font-size:var(--size); font-weight:var(--w); line-height:1.55; font-optical-sizing:none; font-variation-settings:"opsz" var(--opsz) }
.pair.italic p { font-style:italic }
.pair .traditional { line-height:1.5; height:12em; width:max-content }
.column { overflow-x:auto; padding:.2em 0 }
footer { gap:1rem; flex-wrap:wrap; padding-block:1.25rem; border-top:var(--line); font-size:.82rem; color:var(--muted) }
footer b { font-weight:630; color:var(--red) }
details { font-size:.78rem; line-height:1.65 }
summary { cursor:pointer; font-weight:500 }
details[open] { flex-basis:100% }
details p { max-width:72ch; white-space:pre-wrap; overflow-wrap:anywhere; margin:1rem 0 }
@media screen and (max-width:54rem) {
  .intro,.pair { grid-template-columns:minmax(0,1fr); row-gap:2rem }
  .intro { padding-block:1.9rem }
  h1 { font-size:clamp(2rem,14vw,5rem) }
  .kicker { margin-top:.55rem }
  .word { font-size:clamp(1.15rem,6vw,2.6rem) }
  .number { font-size:clamp(.66rem,2.9vw,.82rem) }
  .scale label { gap:.45rem; padding-block:.15rem }
  .pair::after { display:none }
  h2 { margin-bottom:1rem }
  header { gap:1.2rem; font-size:.8rem }
  .brand { font-size:1.5rem }
  .tools { display:grid; grid-template-columns:1fr auto; gap:.2rem 1rem; padding-bottom:.4rem }
  .switch { gap:1.15rem }
  .resize { grid-column:1/-1; margin:0; gap:.85rem }
  input[type=range] { min-width:0; flex:1 }
  #reset { grid-area:1/2 }
  .optical { grid-area:3/1/4/-1; justify-self:start }
}
@media screen and (max-width:40rem) {
  header { display:grid; grid-template-columns:1fr auto; gap:.25rem; padding-block:.65rem 1rem }
  header button { grid-area:1/2 }
  .tools { font-size:.85rem }
  .switch label { padding-block:.9rem }
  .switch { gap:clamp(1rem,6vw,2.5rem) }
  .pair { padding-block:1.6rem }
  h2 { font-size:.84rem }
  footer { font-size:.76rem }
}
@page { size:A4; margin:14mm }
@media print {
  :root { --size:14pt !important; --opsz:14 !important; --gap:2rem; background:white; print-color-adjust:exact; -webkit-print-color-adjust:exact }
  body { width:100%; margin:0 }
  header button,.tools,details { display:none }
  header { padding:.3rem 0 1rem }
  .intro,.pair { padding-block:1.95rem }
  .pair { break-inside:avoid }
  .pair::after { top:1.95rem; bottom:1.95rem }
  .pair[hidden] { display:grid !important }
  h1 { font-size:49px }
  h2 { margin-bottom:1rem }
  .word { font-size:23px }
  .column { overflow:visible }
  .pair .traditional { height:12em !important }
  footer { font-size:9pt }
  footer::after { content:"14 pt" }
}
</style>
</head>
<body>
<header>
  <span class="brand"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M1 1h30v4H18v4h13v4H20l11 18h-5L16 15 6 31H1l11-18H1V9h13V5H1Z"/></svg>Sora</span>
  <span>Mongolian reading proof</span>
  <button type="button" id="print" title="Print both styles at the selected weight"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9V3h12v6M6 18H2V9h20v9h-4M6 14h12v7H6zM17 11.5h2"/></svg>Print</button>
</header>
<main>
<form id="controls">
  <div class="intro">
    <div>
      <h1 lang="mn">Монгол хэл</h1>
      <div class="kicker" role="status"><b id="value">400</b><span id="name">Regular</span></div>
    </div>
    <fieldset class="scale">
      <legend class="sr">Weight</legend>
      $choices
    </fieldset>
  </div>
  <div class="tools">
    <fieldset class="switch">
      <legend class="sr">Styles to display</legend>
      <label><input type="radio" name="style" value="normal" checked>Upright</label>
      <label><input type="radio" name="style" value="italic"><i>Italic</i></label>
      <label><input type="radio" name="style" value="both">Both</label>
    </fieldset>
    <label class="resize">Size <input id="size" type="range" min="3" max="34" value="26"><output for="size">26 px</output></label>
    <label class="optical" title="Turn off to compare with the standard cut. Optical sizing adjusts Thin and ExtraBold at 3–13 px and nearby weights at 3–9 px.">
      <input id="optical" type="checkbox" checked>Optical sizing <span id="optical-range">3–13 px</span>
    </label>
    <button type="reset" id="reset">Reset</button>
  </div>
</form>
<div class="pair">
  <section>
    <h2><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2v19m-7-7 7 7 7-7"/></svg>Traditional Mongolian <small>Upright</small></h2>
    <div class="column"><p class="traditional" lang="mn-Mong">$traditional</p></div>
  </section>
  <section>
    <h2><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12h19m-7-7 7 7-7 7"/></svg>Cyrillic <small>Upright</small></h2>
    <p lang="mn">$cyrillic</p>
  </section>
</div>
</main>
<footer>
  <p><b>Article 1</b> &nbsp; Universal Declaration of Human Rights</p>
  <details><summary>Credits &amp; license</summary>
    <p>Traditional text from the Noto Sans Mongolian sample of Article 1. Sora was designed by Jonathan Barnbrook and Julián Moncada. Traditional forms and shaping rules adapted from Noto Sans Mongolian by the Monotype Design Team.</p>
    <p>$license</p>
  </details>
</footer>
<script>
const form = document.getElementById("controls");
const root = document.documentElement;
const upright = document.querySelector(".pair");
const italic = upright.cloneNode(true);
italic.classList.add("italic");
italic.querySelectorAll("small").forEach(label => label.textContent = "Italic");
upright.after(italic);

function fitColumns() {
  // Find a column length that lets the browser wrap the passage at native
  // word boundaries. Do not split the line into individually shaped words.
  for (const box of document.querySelectorAll(".column")) {
    if (!box.clientWidth) continue;
    const paragraph = box.firstElementChild;
    const em = parseFloat(getComputedStyle(paragraph).fontSize);
    let low = Math.ceil(8 * em), high = Math.ceil(50 * em);
    while (low < high) {
      const height = Math.floor((low + high) / 2);
      paragraph.style.height = height + "px";
      if (paragraph.offsetWidth > box.clientWidth - 2) low = height + 1;
      else high = height;
    }
    paragraph.style.height = (high + 2) + "px";
  }
}

function update() {
  const weight = form.querySelector("[name=weight]:checked");
  const style = form.elements.namedItem("style").value;
  const size = document.getElementById("size").valueAsNumber;
  const optical = document.getElementById("optical");
  optical.disabled = size >= 14;
  document.getElementById("optical-range").textContent = size < 10
    ? "3–9 px · 100–300 / 600–800"
    : size < 14 ? "10–13 px · 100 / 800" : "3–13 px";
  root.style.setProperty("--w", weight.value);
  root.style.setProperty("--style", style === "italic" ? "italic" : "normal");
  root.style.setProperty("--size", size + "px");
  root.style.setProperty("--opsz", optical.checked ? Math.min(size, 14) : 14);
  document.getElementById("value").textContent = weight.value;
  document.getElementById("name").textContent = weight.dataset.name;
  document.querySelector("output").value = size + " px";
  upright.hidden = style === "italic";
  italic.hidden = style === "normal";
  fitColumns();
}

form.addEventListener("input", update);
form.addEventListener("reset", () => requestAnimationFrame(update));
document.getElementById("print").onclick = () => window.print();
new ResizeObserver(fitColumns).observe(form);
update();
document.fonts.ready.then(fitColumns);
document.fonts.addEventListener("loadingdone", fitColumns);
</script>
</body>
</html>
""")
