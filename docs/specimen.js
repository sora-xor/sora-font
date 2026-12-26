"use strict";

const byId = (id) => document.getElementById(id);
const poster = byId("poster");
const stage = byId("stage");
const text = byId("text");
const measure = byId("measure");
const context = document.createElement("canvas").getContext("2d");
const size = byId("size");
const weight = byId("weight");
const tracking = byId("tracking");
const italic = byId("italic");
const guides = byId("show-guides");
const controls = byId("controls");
let language = new URLSearchParams(location.search).get("lang") || document.documentElement.dataset.sample || null;
if (/^ba(?:-Cyrl)?(?:-RU)?$/i.test(language)) language = "ba";


const samples = [
  ["Sora", "en"],
/* additional-scripts */
  ["שָׁמַיִם", "he", "rtl"],
/* /additional-scripts */
  ["Clear skies", "en"],
  ["Київ", "uk"],
  ["Аспан", "kk"],
  ["Йондоҙҙар аҫтында", "ba"],
  ["₺12,960.00", "tr"],
  ["Affinity", "en"],
/* additional-scripts */
/* cuneiform */
  ["𒀭𒂗𒆠", "sux"],
  ["𒀝𒅗𒁺", "akk"],
/* /cuneiform */
/* /additional-scripts */
];
const features = [
  ["tnum", "Tabular figures", "₺12,108.00\n₴44,996.73\n₸80,377.11"],
  ["zero", "Slashed zero", "0O 010"],
  ["ss01", "Alternates", "IQ R7 ft *"],
  ["liga", "Ligatures", "offline"],
  ["frac", "Fractions", "1/2 3/4"],
  ["case", "Case forms", "(A–Z)"],
  ["kern", "Kerning", "AV To WA"],

];

const initialSample = Math.max(0, samples.findIndex(([, lang]) => lang === language));
let sample = initialSample;
let manualSize;
let currentFeature;

function toggle(button, target, visible) {
  button.setAttribute("aria-expanded", String(visible));
  target.hidden = !visible;
}

function readSlider(input, suffix = "") {
  const fraction = (input.value - input.min) / (input.max - input.min);
  input.style.setProperty("--fill", (100 * fraction) + "%");
  const value = input.disabled ? "Normal" : input.value.replace("-", "−") + suffix;
  input.setAttribute("aria-valuetext", value);
  byId(input.id + "-value").value = value;
}

function updateTester() {
  let width = stage.clientWidth;
  let height = stage.clientHeight;
  if (!height || !width) return;

  const settings = [...byId("extras").querySelectorAll("input")]
    .map(input => '"' + input.name + '" ' + Number(input.checked)).join(", ");
  poster.style.setProperty("--features", settings);
  poster.style.setProperty("--style", italic.checked ? "italic" : "normal");
  poster.style.setProperty("--weight", weight.value);
  // Preserve joining strokes, consonant stacks and vowel placement.
  tracking.disabled = false;

  poster.style.setProperty("--tracking", tracking.disabled ? "normal" : tracking.value / 100 + "em");

  // Measure a 100px run at the selected weight, tracking and features. Keep
  // a little extra space for italic overhang and the caret at the right.
  measure.lang = text.lang;
  measure.dir = text.dir;
  measure.textContent = text.value;
  let widthAtOne = measure.getBoundingClientRect().width / 100 + (italic.checked ? .13 : .04);
  // Accents and descenders need more headroom than the cap height suggests.
  const style = getComputedStyle(text);
  context.font = (italic.checked ? "italic " : "") + weight.value + " 100px " + style.fontFamily;
  context.direction = style.direction;
  context.lang = text.lang;
  const metrics = context.measureText(text.value);
  // The input centres its line box. Measure the baseline in em from that
  // centre at 100px, accounting for each edition's ascent and descent.
  const offset = (metrics.fontBoundingBoxAscent - metrics.fontBoundingBoxDescent) / 200;
  const baseline = Number.isFinite(offset) ? offset : .34;
  poster.style.setProperty("--baseline", baseline);
  let extent = Math.max(.4, metrics.actualBoundingBoxAscent / 100 - baseline,
    metrics.actualBoundingBoxDescent / 100 + baseline);

  const fitWidth = width * (width < 760 ? .87 : .75) / widthAtOne;
  const fitHeight = height * .42 / extent;
  size.max = Math.max(12, Math.floor(Math.min(width * .91 / widthAtOne, height * .46 / extent)));
  size.value = manualSize ?? Math.floor(Math.min(fitWidth, fitHeight));
  poster.style.setProperty("--size", size.value + "px");

  // The x-height moves between .520, .534 and .552 em at the three masters.
  const w = weight.valueAsNumber;
  const xHeight = w < 400 ? .52 + (w - 100) * .014 / 300 : .534 + (w - 400) * .018 / 400;
  poster.style.setProperty("--x-offset", baseline - xHeight);
  byId("guides").hidden = !guides.checked;
  stage.classList.toggle("compact", size.value < 100 || widthAtOne * size.value > width - 320);

  readSlider(weight);
  readSlider(size, " px");
  readSlider(tracking, "%");
}

function setText(value, lang = "und", dir = "auto") {
  text.value = value;
  byId("counter").textContent = "Custom";
  text.lang = lang;
  text.dir = dir;
  manualSize = undefined;
  byId("announcement").lang = lang;
  byId("announcement").textContent = value;

  updateTester();
}

function showSample(index) {
  sample = (index + samples.length) % samples.length;
  const number = n => String(n).padStart(2, "0");
  setText(...samples[sample]);
  byId("counter").textContent = number(sample + 1) + " / " + number(samples.length);
}

byId("previous").onclick = () => showSample(sample - 1);
byId("next").onclick = () => showSample(sample + 1);
byId("edit-text").onclick = () => {
  text.focus();
  text.select();
};
text.oninput = () => {
  byId("counter").textContent = "Custom";
  let lang = "und";
  if (byId("announcement").lang === "ba" && /\p{Script=Cyrillic}/u.test(text.value)) lang = "ba";
/* additional-scripts */
  else if (/[\u0590-\u05ff]/.test(text.value)) lang = "he";
/* /additional-scripts */
  text.lang = lang;
  text.dir = "auto";
  manualSize = undefined;
  updateTester();
};
text.onkeydown = event => {
  if (event.key === "Enter" && !event.isComposing) text.blur();
};
controls.oninput = event => {
  if (event.target === size) manualSize = size.value;

  updateTester();
};
byId("more").onclick = () => toggle(byId("more"), byId("extras"), byId("extras").hidden);
guides.onchange = updateTester;
document.querySelector(".palette").onchange = event => {
  poster.dataset.theme = event.target.value;
};
byId("reset-tester").onclick = () => {
  controls.reset();
  delete tracking.dataset.custom;
  toggle(byId("more"), byId("extras"), false);
  guides.checked = true;
  poster.dataset.theme = "red";
  poster.querySelector('[value="red"]').checked = true;
  showSample(initialSample);
};

function expandTester(expanded) {
  document.body.classList.toggle("expanded", expanded);
  const expand = byId("expand-tester");
  expand.setAttribute("aria-pressed", String(expanded));
  expand.setAttribute("aria-label", expanded ? "Exit expanded tester" : "Expand tester");
  expand.querySelector("use").setAttribute("href", expanded ? "#collapse" : "#expand");
  for (const element of document.querySelectorAll("header, .chapter, footer, .skip")) {
    element.inert = expanded;
  }
  if (!expanded) byId("tester").scrollIntoView();
}
byId("expand-tester").onclick = () => expandTester(!document.body.classList.contains("expanded"));

function tryInTester() {
  byId("tester").scrollIntoView();
  const focus = matchMedia("(pointer: coarse)").matches ? byId("tester") : text;
  focus.focus({preventScroll: true});
}

for (const [index, name] of ["Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold"].entries()) {
  const row = document.createElement("div");
  row.className = "weight-row";
  const value = (index + 1) * 100;
  const number = document.createElement("span");
  number.textContent = value;
  row.append(number);
  for (const slanted of [false, true]) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = slanted ? (value === 400 ? "Italic" : name + " Italic") : name;
    button.setAttribute("aria-label", "Try " + button.textContent + ", weight " + value);
    button.style.fontWeight = value;
    button.onclick = () => {
      weight.value = value;
      italic.checked = slanted;
      updateTester();
      tryInTester();
    };
    row.append(button);
  }
  byId("weights").append(row);
}

// Live test controls and the comparison below share the same examples.
function displayFeature() {
  const [tag, name, example, lang = "en"] = currentFeature;
  const enabled = byId("demo-toggle").checked;
  byId("demo-state").textContent = enabled ? "On" : "Off";
  byId("demo-title").textContent = name;
  byId("demo-text").lang = lang;
  byId("demo-text").textContent = example;
  byId("demo-text").dataset.tag = tag;
  byId("demo-text").style.fontFeatureSettings = '"' + tag + '" ' + Number(enabled);
  for (const button of byId("feature-list").children) {
    button.setAttribute("aria-pressed", String(button.dataset.tag === tag));
  }
}

for (const feature of features) {
  const [tag, name] = feature;
  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.name = tag;
  checkbox.defaultChecked = tag === "liga" || tag === "kern" || tag === "calt";
  const label = document.createElement("label");
  label.append(checkbox, name);
  byId("extras").append(label);

  const button = document.createElement("button");
  const code = document.createElement("span");
  button.type = "button";
  button.dataset.tag = tag;
  code.textContent = tag;
  button.append(name, code);
  button.onclick = () => {
    currentFeature = feature;
    byId("demo-toggle").checked = tag !== "zero";
    displayFeature();
  };
  byId("feature-list").append(button);
}
currentFeature = features[0];
displayFeature();
byId("demo-toggle").onchange = displayFeature;
byId("try-feature").onclick = () => {
  const [tag, , example, lang] = currentFeature;
  controls.reset();
  tracking.dataset.custom = "true";
  tracking.value = 0;
  controls.elements.namedItem(tag).checked = byId("demo-toggle").checked;
  toggle(byId("more"), byId("extras"), true);
  setText(example.split("\n")[0], lang);
  tryInTester();
};

// A curated set of encoded characters. The grid is a single tab stop.
const block = (first, last) => Array.from({length: last - first + 1}, (_, i) => String.fromCodePoint(first + i)).join("");
const glyphSets = [
  "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
  "ÁĂÂÄÀĀĄÅǺÃÆĆČÇĈĊÐĎĐÉĔĚÊËĖÈĒĘẼĞĜĢĠĦÍĬÎÏİÌĪĮĨĴĶĹĽĻŁŃŇŅŊÑÓŎÔÖÒŐŌØÕŒÞŔŘŖŚŠŞŜȘẞŦŤŢȚÚŬÛÜÙŰŪŲŮŨẂŴẄẀÝŶŸỲŹŽŻĲĿƷǍǓǤǦǨǮǾȞ" +
  "áăâäàāąåǻãæćčçĉċðďđéĕěêëėèēęẽğĝģġħíĭîïıìīįĩȷĵķĺľļłńňņŋñóŏôöòőōøõœþŕřŗśšşŝșßŧťţțúŭûüùűūųůũẃŵẅẁýŷÿỳźžżﬁﬂĳŀſǎǔǥǧǩǯǿȟʒʻ",
  "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯЀЂЃЄЅІЇЈЉЊЋЌЍЎЏҐӘҒҘҚҠҢӨҪҰҮҺҖҲҶӢӮѢѪҔҜҤҸӀӉӐӔӖӜӞӤӦӰӲӴ" +
  "абвгдеёжзийклмнопрстуфхцчшщъыьэюяѐђѓєѕіїјљњћќѝўџґәғҙқҡңөҫұүһҗҳҷӣӯѣѫҕҝҥҹӏӊӑӕӗӝӟӥӧӱӳӵ",
  "0123456789¹²³⁴¼½¾ªº⁄∕¢¤$€£¥៛₿₽₸₮₴₺₹₩\uE000+−×÷=><≥≤±¬~^µ%‰°©®™§¶№",
  ".,:;…!¡?¿·•*#/\\(){}[]-–—_‚„“”‘’«»‹›\"'ʼ′″|¦†‡@&`¨¯´¸ˆ˚˜ˇ˘˙˛˝◌" +
  block(0x0300, 0x0304) + block(0x0306, 0x0308) + block(0x030A, 0x030C) +
  "\u0312\u0326\u0327\u0328\u0335\u0336",

];
const characters = byId("characters");

// Entire Unicode ranges live on their option so inserting another language
// cannot change the mapping. Other options use the curated strings above.
const curated = [...byId("script").options].filter(option => !option.dataset.ranges);
function glyphsFor(option) {
  if (!option.dataset.ranges) return glyphSets[curated.indexOf(option)];
  return option.dataset.ranges.split(" ").map(range => {
    const [first, last = first] = range.split("-").map(value => parseInt(value, 16));
    return block(first, last);
  }).join("");
}
// Some compound signs are more than three em wide. Keep the shorter
// signs large enough to see their individual wedges in the grid.
function fitGlyph(element, glyph, maxWidth) {
  context.font = "500 100px " + getComputedStyle(characters).fontFamily;
  context.lang = characters.lang;
  context.direction = characters.dir;
  const width = context.measureText(glyph).width;
  element.style.setProperty("--fit", Math.min(1, maxWidth / width));
}
function fitGrid() {
  let maxWidth = characters.classList.contains("cuneiform") ? 210 : 0;

  if (!maxWidth) return;
  for (const button of characters.children) fitGlyph(button, button.textContent, maxWidth);
}
function chooseGlyph(button) {
  const selected = characters.querySelector('[aria-pressed="true"]');
  if (selected) {
    selected.setAttribute("aria-pressed", "false");
    selected.tabIndex = -1;
  }
  button.setAttribute("aria-pressed", "true");
  button.tabIndex = 0;
  byId("glyph").textContent = button.textContent;
  fitGlyph(byId("glyph"), button.textContent, 148);
  byId("glyph-code").textContent = button.title;
}
function displayGlyphs() {
  characters.replaceChildren();
  const option = byId("script").selectedOptions[0];
  const set = glyphsFor(option);
  const group = option.parentElement.label;
  characters.classList.toggle("cuneiform", group === "Cuneiform");
  characters.lang = option.dataset.lang || (group === "Japanese" ? "ja" : "und");
  if (option.value === "Cyrillic" && language === "ba") characters.lang = "ba";
  characters.dir = option.dataset.dir || "ltr";
  byId("glyph").lang = characters.lang;
  byId("glyph").dir = characters.dir;

  for (const glyph of set) {
    const button = document.createElement("button");
    button.type = "button";
    // A dotted base makes the combining marks visible without changing their code label.
    // Older browsers do not yet classify these two Unicode 18 marks.
    button.textContent = /^[\p{Mark}\u05C8\u05C9]/u.test(glyph) ? "◌" + glyph : glyph;

    button.title = [...glyph].map(ch => "U+" + ch.codePointAt(0).toString(16).toUpperCase().padStart(4, "0")).join(" ");
    const name = glyph === "\uE000" ? "Sora sign" : glyph;
    button.setAttribute("aria-label", name + ", " + button.title);
    button.tabIndex = -1;
    button.setAttribute("aria-pressed", "false");
    button.onclick = () => chooseGlyph(button);
    characters.append(button);
  }
  fitGrid();
  chooseGlyph(characters.firstElementChild);
}
characters.onkeydown = event => {
  const columns = getComputedStyle(characters).gridTemplateColumns.split(" ").length;
  const i = [...characters.children].indexOf(event.target);
  const step = characters.dir === "rtl" ? -1 : 1;
  const target = {
    ArrowLeft: i - step, ArrowRight: i + step, ArrowUp: i - columns, ArrowDown: i + columns,
    Home: 0, End: characters.childElementCount - 1
  }[event.key];
  if (target === undefined) return;
  event.preventDefault();
  const next = characters.children[target];
  if (next) {
    chooseGlyph(next);
    // Native focus scrolling can leave a row behind the sticky mobile preview.
    next.focus({preventScroll: true});
    next.scrollIntoView({block: "nearest", inline: "nearest", behavior: "instant"});
  }
};
byId("script").onchange = displayGlyphs;
byId("try-glyph").onclick = () => {
  setText(byId("glyph").textContent, characters.lang, characters.dir);
  tryInTester();
};
const requestedSet = [...byId("script").options].find(option =>
  option.dataset.lang === (language === "sux" ? "akk" : language));
if (requestedSet) requestedSet.selected = true;
else if (["ba", "kk", "uk"].includes(language)) byId("script").value = "Cyrillic";
displayGlyphs();

const menu = byId("menu");
const nav = byId("nav");
function showMenu(open) {
  menu.setAttribute("aria-expanded", String(open));
  nav.classList.toggle("open", open);
  menu.querySelector("use").setAttribute("href", open ? "#plus" : "#menu-icon");
}
menu.onclick = event => {
  const open = !nav.classList.contains("open");
  showMenu(open);
  if (open && event.detail === 0) nav.firstElementChild.focus();
};
document.addEventListener("focusin", event => {
  if (nav.classList.contains("open") && !event.target.closest("header")) showMenu(false);
});
document.addEventListener("click", event => {
  if (nav.classList.contains("open") && !menu.contains(event.target)) showMenu(false);
});
document.addEventListener("keydown", event => {
  if (event.key !== "Escape") return;
  if (document.body.classList.contains("expanded")) {
    expandTester(false);
    byId("expand-tester").focus();
  } else if (nav.classList.contains("open")) {
    showMenu(false);
    menu.focus();
  } else if (!byId("extras").hidden && byId("tester").contains(event.target)) {
    toggle(byId("more"), byId("extras"), false);
    byId("more").focus();
  }
});
function updateNav() {
  const threshold = document.querySelector("header").offsetHeight + innerHeight * .2;
  let active;
  for (const section of document.querySelectorAll("main > section")) {
    if (section.getBoundingClientRect().top < threshold) active = section.id;
  }
  for (const link of nav.children) {
    if (link.hash === "#" + active) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
}
document.addEventListener("scroll", updateNav, {passive: true});
new ResizeObserver(() => {
  updateNav();
  updateTester();
}).observe(stage);

// Measure the final glyphs after a script-specific font loads.
document.fonts.addEventListener("loadingdone", () => {
  updateTester();
  fitGrid();
  fitGlyph(byId("glyph"), byId("glyph").textContent, 148);
});
document.fonts.addEventListener("loadingerror", () => { byId("font-error").hidden = false; });
showSample(initialSample);
Promise.all(["normal", "italic"].map(style => document.fonts.load(style + " 400 100px Sora")))
  .then(updateTester)
  .catch(() => { byId("font-error").hidden = false; });
