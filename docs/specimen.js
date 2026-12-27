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
/* additional-scripts */
/* mongolian */
if (/^mnc(?:-Mong)?(?:-CN)?$/i.test(language)) language = "mnc";
if (/^mn-Mong(?:-CN|-MN)?$/i.test(language)) language = "mn-Mong";
if (/^mn(?:-Cyrl)?(?:-MN)?$/i.test(language)) language = "mn";
/* /mongolian */
/* korean */
const koreanEdition = document.documentElement.dataset.sample === "ko";
if (/^ko(?:-KR)?$/i.test(language)) language = "ko";
/* /korean */
/* thaana */
if (/^dv(?:-Thaa)?(?:-MV)?$/i.test(language)) language = "dv";
/* /thaana */
/* urdu */
if (/^ur(?:-Arab)?(?:-PK|-IN)?$/i.test(language)) language = "ur";
/* /urdu */
/* tibetan */
if (/^bo(?:-Tibt)?(?:-[A-Z]{2})?$/i.test(language)) language = "bo";
if (/^dz(?:-Tibt)?(?:-BT)?$/i.test(language)) language = "dz";
/* /tibetan */
if (/^ja(?:-Jpan)?(?:-JP)?$/i.test(language)) language = "ja";
if (/^zh(?:-Hans)?(?:-CN)?$/i.test(language)) language = "zh-CN";
if (/^zh-(?:Hant(?:-TW)?|TW)$/i.test(language)) language = "zh-Hant";
if (/^zh-(?:Hant-)?(?:HK|MO)$/i.test(language)) language = "zh-HK";
/* /additional-scripts */

const samples = [
  ["Sora", "en"],
/* additional-scripts */
  ["Sora 空", "ja"],
  ["そら・ソラ・ｿﾗ", "ja"],
/* korean */
  ["Sora 한글", "ko"],
  ["맑은 하늘", "ko"],
  ["訓民正音", "ko"],
  ["ᄒᆞᆫ글", "ko"],
/* /korean */
  ["Sora 蓝天", "zh-CN"],
  ["风轻云淡", "zh-CN"],
  ["Sora 雲海", "zh-Hant"],
  ["雨停了，天晴了。", "zh-Hant"],
  ["搭小輪去尖沙咀", "zh-HK"],
/* tibetan */
  ["ནམ་མཁའ་སྔོན་པོ།", "bo"],
  ["Sora བོད་ཡིག", "bo"],
  ["རྫོང་ཁ", "dz"],
  ["Sora སྤྱི་ལོ་༢༠༢༦", "dz"],
/* /tibetan */
/* mongolian */
  ["Үүлгүй хөх тэнгэр", "mn"],
  ["ᠮᠣᠩᠭᠣᠯ", "mn-Mong"],
  ["《ᠪᠢᠴᠢᠭ》", "mn-Mong"],
  ["12,500 ₮", "mn"],
  ["ᠮᠠᠨᠵᡠ", "mnc"],
  ["ᠮᠠᠨᠵᡠ ᡤᡳᠰᡠᠨ", "mnc"],
/* /mongolian */
  ["שָׁמַיִם", "he", "rtl"],
/* thaana */
  ["ދިވެހި ބަސް", "dv", "rtl"],
  ["މާލެ · Malé", "dv", "rtl"],
/* /thaana */
/* urdu */
  ["نیلا آسمان", "ur", "rtl"],
  ["ٹھنڈی ہوا چل رہی ہے۔", "ur", "rtl"],
  ["کاغذ کی کشتیاں", "ur", "rtl"],
  ["سماء صافية", "ar", "rtl"],
  ["أَهْلًا وَسَهْلًا", "ar", "rtl"],
/* /urdu */
/* /additional-scripts */
  ["Clear skies", "en"],
  ["Київ", "uk"],
  ["Аспан", "kk"],
  ["Йондоҙҙар аҫтында", "ba"],
  ["₺12,960.00", "tr"],
  ["Affinity", "en"],
/* additional-scripts */
  ["Sora 𓋹𓅓𓇳𓂀", "egy"],
  ["𓆣𓄿𓂋𓐰𓈖𓅱𓇼", "egy"],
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
/* additional-scripts */
  ["hwid", "Half widths", "青い空とソラ", "ja"],
  ["fwid", "Full widths", "ﾃﾞｻﾞｲﾝ", "ja"],
/* /additional-scripts */
];
/* additional-scripts */
function containsEgyptian(value) {
  // In an Egyptian sample, keep Latin transliteration in the same family
  // even when all signs have been replaced with a reading such as ḥtp.
  return /[\u{13000}-\u{13455}\u{13460}-\u{143FA}ꜢꜣꜤꜥꞼꞽ]/u.test(value) ||
    (byId("announcement").lang === "egy" && /[\u0313\u0323\u032e\u0331⸢⸣⟨⟩⟦⟧⟪⟫]/u.test(value.normalize("NFD")));
}

// Upgrade the complete run, including controls, if it contains Extended-A.
// A unicode-range split would prevent joins across the two blocks.
function selectEgyptianFont(value, ...elements) {
  const extended = /[\u{13460}-\u{143FA}]/u.test(value);
  for (const element of elements) element.classList.toggle("egyptian-extended", extended);
}
/* korean */
if (koreanEdition) {
  samples.push(["ᄒᆞᄂᆞᆯ  하늘", "ko"], ["ᄉᆞᄅᆞᆷ  사람", "ko"], ["한글과 漢字", "ko"],
    ["山川 산과 강", "ko"], ["₩12,345", "ko"]);
  // Keep Korean examples together at the start of the offline edition.
  samples.sort((a, b) => Number(b[1] === "ko") - Number(a[1] === "ko"));
  const tabular = features.find(item => item[0] === "tnum");
  tabular[2] = "₩12,108.00\n₴44,996.73\n₸80,377.11";
  const brackets = new Option("Title brackets");
  brackets.dataset.lang = "ko";
  brackets.dataset.ranges = "3008-300F";
  byId("script").querySelector('option[data-lang="ko"]').parentElement.append(brackets);
}
/* /korean */
/* devanagari */
const devanagari = {
  hi: ["नीला आकाश", "हिंदी · Hindi", "सूर्य की पहली किरण", "खिड़की से चाँद दिखा।"],
  mr: ["निळे आभाळ", "मराठी · Marathi", "शाळेतली सकाळ", "पाऊस थांबला."],
  ne: ["झरीपछि घाम लाग्यो।", "नेपाली · Nepali", "नीलो आकाश", "ताराहरू चम्किन्छन्।"]
};
if (/^(hi|mr|ne)(?:-Deva)?(?:-IN|-NP)?$/i.test(language)) {
  language = language.slice(0, 2).toLowerCase();
  const examples = [...devanagari[language], "क्ष त्र ज्ञ श्र", "०१२३४५६७८९"];
  samples.unshift(...examples.map(value => [value, language]));
  for (const option of byId("script").querySelectorAll('option[data-lang="hi"]')) option.dataset.lang = language;
  const tabular = features.find(item => item[0] === "tnum");
  const prefix = language === "ne" ? "रु " : "₹";
  tabular[2] = ["१२,१०८.००", "४४,९९६.७३", "८०,३७७.११"].map(value => prefix + value).join("\n");
  tabular[3] = language;
  const alternates = features.find(item => item[0] === "ss01");
  alternates[2] = "१९७९ · 1979";
  alternates[3] = language;
} else {
  for (const [lang, [value]] of Object.entries(devanagari)) samples.push([value, lang]);
}
/* /devanagari */
/* amharic */
const amharicSamples = [["ሰማያዊ ሰማይ", "am"], ["ሰላም · Hello", "am"]];
const joinedNumerals = ["calt", "Joined numerals", "፲፪፻፴፬", "am"];
if (/^am(?:-Ethi)?(?:-ET)?$/i.test(language)) {
  language = "am";
  tracking.defaultValue = 0;
  samples.unshift(...amharicSamples, ["አማርኛ", "am"], ["አዲስ አበባ", "am"],
    ["ሰማዩ ጥርት ብሏል።", "am"], ["U · ሀሁሂሃሄህሆ", "am"], ["፲፪፻፴፬ · 1,234", "am"]);
  features.unshift(joinedNumerals);
  const kerning = features.find(item => item[0] === "kern");
  kerning[2] = "ኢትዮጵያ\nሰማይ";
  kerning[3] = "am";
  const tabular = features.find(item => item[0] === "tnum");
  tabular[2] = "12,108.00 ብር\n44,996.73 ብር\n80,377.11 ብር";
  tabular[3] = "am";
} else {
  samples.push(...amharicSamples);
  features.push(joinedNumerals);
}
/* /amharic */
/* bengali */
const bengaliSamples = [["নীল আকাশ", "bn"], ["Sora বাংলা", "bn"]];
if (/^bn(?:-Beng)?(?:-BD|-IN)?$/i.test(language)) {
  language = "bn";
  samples.unshift(...bengaliSamples, ["চাঁদের আলো", "bn"], ["নক্ষত্র", "bn"],
    ["বৃষ্টির পর সূর্য উঠেছে।", "bn"], ["০১২৩৪৫৬৭৮৯", "bn"], ["৳১২,৫০০.০০", "bn"]);
  const tabular = features.find(item => item[0] === "tnum");
  tabular[2] = "৳১২,১০৮.০০\n৳৪৪,৯৯৬.৭৩\n৳৮০,৩৭৭.১১";
  tabular[3] = "bn";
} else samples.push(...bengaliSamples);
/* /bengali */
/* armenian */
const armenianSamples = [["Կապույտ երկինք", "hy"], ["Երևան · Yerevan", "hy"]];
if (/^hy(?:-Armn)?(?:-AM)?$/i.test(language)) {
  language = "hy";
  samples.unshift(...armenianSamples, ["ԱՐԱՐԱՏ", "hy"], ["Որտե՞ղ ես։", "hy"], ["12\u00A0500\u00A0֏", "hy"]);
  const tabular = features.find(item => item[0] === "tnum");
  tabular[2] = "12\u00A0108 ֏\n44\u00A0996 ֏\n80\u00A0377 ֏";
  tabular[3] = "hy";
} else samples.push(...armenianSamples);
/* /armenian */
/* georgian */
const georgianSamples = [["ლურჯი ცა", "ka"], ["თბილისი · Tbilisi", "ka"]];
if (/^ka(?:-Geor)?(?:-GE)?$/i.test(language)) {
  language = "ka";
  samples.unshift(...georgianSamples, ["ᲡᲐᲥᲐᲠᲗᲕᲔᲚᲝ", "ka"], ["მზე მთებს მიღმა ჩადის.", "ka"], ["ბილეთი 12,50\u00A0₾", "ka"]);
  const tabular = features.find(item => item[0] === "tnum");
  tabular[2] = "12\u00A0108,00\u00A0₾\n44\u00A0996,73\u00A0₾\n80\u00A0377,11\u00A0₾";
  tabular[3] = "ka";
} else samples.push(...georgianSamples);
/* /georgian */
/* burmese */
const burmeseSamples = [["မင်္ဂလာပါ", "my"], ["Sora မြန်မာ", "my"]];
if (/^my(?:-Mymr)?(?:-MM)?$/i.test(language)) {
  language = "my";
  samples.unshift(...burmeseSamples, ["မိုးကောင်းကင်", "my"], ["ကမ္ဘာ", "my"],
    ["ကြယ်ရောင်", "my"], ["လပြည့်ည", "my"], ["၀၁၂၃၄၅၆၇၈၉", "my"]);
  const tabular = features.find(item => item[0] === "tnum");
  tabular[2] = "၁၂,၁၀၈.၀၀\n၄၄,၉၉၆.၇၃\n၈၀,၃၇၇.၁၁";
  tabular[3] = "my";
} else samples.push(...burmeseSamples);
/* /burmese */
/* khmer */
const khmerSamples = [["អក្សរខ្មែរ", "km"], ["មេឃស្រឡះ", "km"]];
if (/^km(?:-Khmr)?(?:-KH)?$/i.test(language)) {
  language = "km";
  samples.unshift(...khmerSamples, ["Sora ភ្នំពេញ", "km"], ["ខ្ញុំស្រឡាញ់ភាសាខ្មែរ។", "km"], ["១២៣ ៤៥៦ ៛", "km"]);
  const tabular = features.find(item => item[0] === "tnum");
  tabular[2] = "១២,១០៨ ៛\n៤៤,៩៩៦ ៛\n៨០,៣៧៧ ៛";
  tabular[3] = "km";
} else samples.push(...khmerSamples);
/* /khmer */
/* thai */
const thaiSamples = [["ท้องฟ้าสีคราม", "th"], ["Sora ภาษาไทย", "th"]];
if (/^th(?:-Thai)?(?:-TH)?$/i.test(language)) {
  language = "th";
  samples.unshift(...thaiSamples, ["น้ำค้างยามเช้า", "th"], ["ผีเสื้อกับดอกไม้", "th"],
    ["ปู่ปลูกต้นไม้", "th"], ["๐๑๒๓๔๕๖๗๘๙", "th"], ["฿๑๒,๕๐๐.๐๐", "th"]);
  const tabular = features.find(item => item[0] === "tnum");
  tabular[2] = "฿๑๒,๑๐๘.๐๐\n฿44,996.73\n฿๘๐,๓๗๗.๑๑";
  tabular[3] = "th";
} else samples.push(...thaiSamples);
/* /thai */
/* /additional-scripts */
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
/* additional-scripts */
/* mongolian */
  const vertical = text.lang === "mn-Mong" || text.lang === "mnc";
  size.min = text.lang === "mn" || text.lang === "mn-Mong" ? 3 : 12;
  tracking.disabled = vertical;
  // Measure the sideways run horizontally, then fit it down the column.
  if (vertical) {
    [width, height] = [height, width];
    stage.style.setProperty("--column-length", width + "px");
  }
/* /mongolian */
  if (!koreanEdition && text.lang === "ko" && !byId("korean-print")) {
    const printSupport = document.createElement("script");
    printSupport.id = "korean-print";
    printSupport.src = "fonts/SoraKR-print.js";
    document.head.append(printSupport);
  }
/* korean */
  const conjoining = text.lang === "ko" && /[\u1100-\u11ff\u302e\u302f\ua960-\ua97c\ud7b0-\ud7fb]/u.test(text.value);
  tracking.disabled = tracking.disabled || conjoining;
/* /korean */
/* khmer */
  tracking.disabled = tracking.disabled || text.lang === "km";
/* /khmer */
/* thaana */
  tracking.disabled = tracking.disabled || text.lang === "dv";
/* /thaana */
/* tibetan */
  tracking.disabled = tracking.disabled || ["bo", "dz"].includes(text.lang);
/* /tibetan */
/* urdu */
  tracking.disabled = tracking.disabled || ["ar", "ur"].includes(text.lang);
/* /urdu */
/* devanagari */
  tracking.disabled = tracking.disabled || Object.hasOwn(devanagari, text.lang);
/* /devanagari */
/* bengali */
  tracking.disabled = tracking.disabled || text.lang === "bn";
/* /bengali */
/* amharic */
  // Tracking would break the bars connecting adjacent Ethiopic numerals.
  tracking.disabled = tracking.disabled || /[፩-፼]{2}/u.test(text.value);
/* /amharic */
/* burmese */
  tracking.disabled = tracking.disabled || text.lang === "my";
/* /burmese */
/* thai */
  tracking.disabled = tracking.disabled || text.lang === "th";
/* /thai */
  const egyptian = containsEgyptian(text.value);
  tracking.disabled = tracking.disabled || text.lang === "egy" || egyptian;
  selectEgyptianFont(text.value, text, measure);
  // A mixed sample still needs the other script's shaping language and
  // font stack. Resolve that stack afresh when the user changes scripts.
  text.style.fontFamily = measure.style.fontFamily = "";
  if (egyptian && text.lang !== "egy") {
    const fallback = getComputedStyle(text).fontFamily;
    text.style.fontFamily = measure.style.fontFamily = `var(--egyptian-face, "Sora Egyptian Core"), ${fallback}`;
  }
  // Keep the designed spacing for kana and Ethiopic unless the reader adjusts it.
  if (!tracking.dataset.custom) {
    tracking.value = ["ja", "am", "und-Ethi"].includes(text.lang) ? 0 : tracking.defaultValue;
  }
/* /additional-scripts */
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
/* additional-scripts */
/* korean */
  if (text.lang === "ko") poster.style.setProperty("--kr-ems", widthAtOne);
/* /korean */
/* tibetan */
  // Overhanging vowels on a single stack can extend beyond its advance.
  // The input centres the advance, so reserve the larger overhang on both sides.
  if (text.lang === "bo" || text.lang === "dz") {
    const overhang = Math.max(metrics.actualBoundingBoxLeft, metrics.actualBoundingBoxRight - metrics.width);
    widthAtOne = Math.max(widthAtOne, (metrics.width + 2 * overhang) / 100);
  }
/* /tibetan */
/* urdu */
  // WebKit's canvas bounds can omit mark offsets on cursive joins.
  // Reserve the largest measured rise or drop, relative to the baseline.
  if ((text.lang === "ur" || text.lang === "ar") && /[\u064B-\u0658\u0670]/.test(text.value)) {
    const stacked = /[\u064B-\u0658\u0670]{2}/.test(text.value);
    const above = /[\u064B\u064C\u064E\u064F\u0651-\u0654\u0657\u0658\u0670]/.test(text.value);
    extent = Math.max(extent, stacked ? 1.44 : above ? 1.2 : .96);
  }
/* /urdu */
/* /additional-scripts */
  const fitWidth = width * (width < 760 ? .87 : .75) / widthAtOne;
  const fitHeight = height * .42 / extent;
  size.max = Math.max(Number(size.min), Math.floor(Math.min(width * .91 / widthAtOne, height * .46 / extent)));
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
/* additional-scripts */
  selectEgyptianFont(value, byId("announcement"));
/* /additional-scripts */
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
/* korean */
  if (koreanEdition && /[\p{Script=Hangul}\p{Script=Han}\u302e\u302f]/u.test(text.value)) lang = "ko";
/* /korean */
/* urdu */
  if (/[\u0600-\u06ff]/.test(text.value)) {
    // Retain the Urdu sample's language when editing letters shared with Arabic.
    const urdu = /[پٹچڈڑژکگںہھیےۓۂۃ۔۰-۹]/.test(text.value) ||
      (byId("announcement").lang === "ur" && !/[ةيكىٱ٠-٩]/.test(text.value));
    lang = urdu ? "ur" : "ar";
  }
/* /urdu */
  else if (/[\u0590-\u05ff]/.test(text.value)) lang = "he";
  else if (/[\p{Script=Hangul}\u302e\u302f]/u.test(text.value)) lang = "ko";
  else if (/[\p{Script=Hiragana}\p{Script=Katakana}\u{1B11F}-\u{1B128}\uFF61-\uFF9F]/u.test(text.value)) lang = "ja";
  else if (/\p{Script=Bopomofo}/u.test(text.value)) lang = "zh-Hant";
  // Keep the chosen region for shared Han characters and Pinyin through edits.
  else if (byId("announcement").lang.startsWith("zh-")) lang = byId("announcement").lang;
  // Older browsers may not yet classify newer supplementary ideographs as Han.
  else if (/[\p{Script=Han}\u{20000}-\u{3347f}\u3000-\u303f\uff01-\uff60\uffe0-\uffe6]/u.test(text.value)) {
    // A pasted Han-only sample has no language tag. Recognize common
    // traditional spellings, while leaving an explicit locale untouched.
    const traditional = /[體臺灣國漢語書圖龍風雲學藝廣門開關見車時讀寫聲歡愛為與萬經濟設計榮夢藍綠還裡點這來長東華際]/u;
    const selected = byId("announcement").lang;
    lang = ["ko", "ja"].includes(selected) ? selected : traditional.test(text.value) ? "zh-Hant" : "zh-CN";
  } else if (/[Ǎ-ǜǸǹḾḿ]|[mM][\u0300\u0304\u030c]|[êÊ][\u0304\u030c]/u.test(text.value.normalize())) lang = "zh-CN";
/* armenian */
  if (/[\u0531-\u0556\u0558-\u058F\uFB13-\uFB17]/.test(text.value)) lang = "hy";
/* /armenian */
/* georgian */
  if (/[\p{Script=Georgian}჻₾]/u.test(text.value)) lang = "ka";
/* /georgian */
/* devanagari */
  // Preserve Marathi and Nepali forms when editing or clearing the shared script.
  if (/[\p{Script=Devanagari}\u0900-\u097F\u1CD0-\u1CF6\u1CF8\u1CF9\uA830-\uA839]/u.test(text.value)) {
    const selected = byId("announcement").lang;
    lang = Object.hasOwn(devanagari, selected) ? selected : "hi";
  }
/* /devanagari */
/* bengali */
  if (/\p{Script=Bengali}/u.test(text.value)) lang = "bn";
/* /bengali */
/* amharic */
  if (/\p{Script=Ethiopic}/u.test(text.value)) lang = "am";
/* /amharic */
/* burmese */
  if (/\p{Script=Myanmar}/u.test(text.value)) lang = "my";
/* /burmese */
/* thai */
  if (/[\u0E01-\u0E3A\u0E3F-\u0E5B]/.test(text.value)) lang = "th";
/* /thai */
/* tibetan */
  // Tibetan and Dzongkha share the script. Keep the chosen sample's language after clearing the field.
  if (/[\u0f00-\u0fff]/.test(text.value)) lang = byId("announcement").lang === "dz" ? "dz" : "bo";
/* /tibetan */
/* thaana */
  // Arabic punctuation and figures also occur in Divehi.
  if (/[\u0780-\u07b1]/.test(text.value)) lang = "dv";
/* /thaana */
/* khmer */
  if (/[\u1780-\u17ff\u19e0-\u19ff]/.test(text.value)) lang = "km";
/* /khmer */
/* mongolian */
  // Follow the current writing mode through edits, falling back to the selected sample.
  const mongolianLanguage = [text.lang, byId("announcement").lang].find(code =>
    ["mn", "mn-Mong", "mnc"].includes(code));
  if (/\p{Script=Mongolian}/u.test(text.value)) {
    // Use the Manchu forms when pasting distinctive letters or editing a shared one.
    const editingManchu = text.lang === "mnc" || byId("announcement").lang === "mnc";
    const manchu = /[\u1808\u1809\u185D\u185F-\u1861\u1864-\u1869\u186C-\u1871\u1873-\u1877]/.test(text.value) ||
      (editingManchu && !/[\u1821\u1822\u1824-\u1827\u182B-\u182D\u1831-\u1833\u1837\u1839\u183B-\u1842]/.test(text.value));
    lang = manchu ? "mnc" : "mn-Mong";
  } else if (mongolianLanguage && /^[\p{Punctuation}∙0-9\s]*$/u.test(text.value)) {
    lang = mongolianLanguage;
  } else if (["mn", "mn-Mong"].includes(mongolianLanguage) && /[\p{Script=Cyrillic}₮]/u.test(text.value)) {
    lang = "mn";
  }
/* /mongolian */
  if (lang === "und" && containsEgyptian(text.value)) lang = "egy";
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
/* additional-scripts */
  if (event.target === tracking) tracking.dataset.custom = "true";
  if (event.target.name === "hwid") controls.elements.fwid.checked = false;
  if (event.target.name === "fwid") controls.elements.hwid.checked = false;
/* /additional-scripts */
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
/* additional-scripts */
/* urdu */
  "ابتثجحخدذرزسشصضطظعغفقكلمنهويءآأؤإئةىٱـ" +
  block(0x0660, 0x066D) + "،؛؟" + block(0x064B, 0x0655) + "\u0670",
  "اآبپتٹثجچحخدڈذرڑزژسشصضطظعغفقکگلمنںوہھءیئےۓؤۂأۃ" +
  "۰۱۲۳۴۵۶۷۸۹،؍؛؟۔٫٬" + block(0x064B, 0x0658) + "\u0670",
/* /urdu */
/* devanagari */
  // Keep conjuncts and their reordered vowels intact in the grid and tester.
  "क्ष त्र ज्ञ श्र क्र ग्र प्र ब्र द्य द्व द्ध न्द न्त स्त श्च ष्ट स्व ह्न ह्म ह्य र्क र्थ र्श स्त्र क्षि प्रि र्कि".split(" "),
/* /devanagari */
/* bengali */
  // Keep the virama sequences together in the grid and when copied to the tester.
  "ক্ষ ক্ত ক্র ক্য ঙ্ক ঙ্গ চ্ছ জ্ঞ ঞ্জ ট্ট ত্ত ত্র দ্ধ ন্ত ন্দ প্র ম্প র্ক র্য শ্ব শ্র ষ্ট স্ত স্থ স্ব".split(" "),
/* /bengali */
/* tibetan */
  "ཀཁགངཅཆཇཉཏཐདནཔཕབམཙཚཛཝཞཟའཡརལཤསཧཨ" +
  "\u0F72\u0F74\u0F7A\u0F7C\u0F90\u0F92\u0FA4\u0FAB\u0FB1\u0FB2" +
  "༠༡༢༣༤༥༦༧༨༩་།༎༄༅༔",
/* /tibetan */
  "空日本語文字漢仮名青白赤黒光風雲雨雪星月朝昼夜夕暮春夏秋冬海山川森花鳥魚水火木金土天地東西南北東京大阪京都北海道駅旅新幹線会社情報画面設計書体世界未来愛楽美髙﨑𠮷葛辻鬱々",
  block(0x3041, 0x3096) + block(0x309B, 0x309F),
  block(0x30A0, 0x30FF) + block(0x31F0, 0x31FF),
  block(0xFF61, 0xFF9F),
/* korean */
  // This selection covers all 19 initials, 21 vowels and 27 finals.
  "한글맑은하늘소라서울아침별빛구름바람비눈달해봄여가을겨꽃숲들산강물땅길집사학교책읽고쓰다예쁜꿈새벽웃음행복세계" +
  "평화오내일좋랑우리함께대민국안녕요의원위외왜왕뭐웬값넓닭많앉없밝있찮싫밖옷같앞흙짝키토야얘유넋곧삶곬핥읊낮부엌",
  // Keep old Hangul blocks intact when selecting them or copying them to the tester.
  "ᄒᆞᆫ ᄒᆞ ᄂᆞᆫ ᄉᆞ ᄊᆞ ᄀᆡ ᄆᆞᆯ ᄎᆞᆷ ᄋᆞ ᄋᆢ ᄫᅡ ᅀᅵ ᅌᅥ ᅙᅡ ᄯᅡ ᄝᅵ 가ᇫ 가ᇰ 말〮 말〯 ꥠᅡ ꥼᅵ ᄋힰ ᄋퟅ 가ퟋ 가ퟻ".split(" "),
  "訓民正音韓國語漢字大朝鮮世宗王高麗百濟新羅歷史文化學校書美術山川河海天地日月火水木金土" +
  "東西南北春夏秋冬風雨雪雲花鳥龍虎龜門道安平和光明心人父母兄弟男女子姓名李朴崔鄭林柳申姜",
/* /korean */
  "简体中文汉字书写阅读设计排版屏幕显示色彩蓝天空白风轻云淡阳光日月星辰春夏秋冬雨雪山川湖泊江河森林花草" +
  "鱼鸟龙马车门东西南北京津上海广州深圳重庆城市乡村道路桥梁交通学习爱好梦想未来世界一二三四五六七八九十",
  "āáǎàēéěèīíǐìōóǒòūúǔùüǖǘǚǜĀÁǍÀĒÉĚÈĪÍǏÌŌÓǑÒŪÚǓÙÜǕǗǙǛ",
  "，。！？、：；“”‘’（）《》〈〉【】「」『』—…·￥％＋＝０１２３４５６７８９",
  "雲海天空繁體中文臺灣香港龍鳳島嶼山嵐風雨晴曉暮星月陽光藍綠紅黃黑白春夏秋冬" +
  "東西南北高雄花蓮馬祖新竹捷運車站轉乘時間分鐘票價元圓壹貳參拾萬億" +
  "傳統漢字注音符號讀寫書畫學習資訊網路軟設計視覺藝術愛樂夢想飛鳥魚龜鬱鑰齒" +
  "骨令直門道「」『』、。，：！？",
  // CNS 11643 planes 5–7, from two to 64 strokes, in Sora TC Ext.
  "𠀀𠀉𠄣𠇐𠔃𠕄𠗦𠦌𠦜𠬛𠱞𡈎𡑞𡝠𡴎𡿧𢃕𢅏𢜫𢪓𢶅𢺞𣄙𣇨𣔼" +
  "𣪕𣽉𤁳𤍕𤢪𤥗𤰡𥐘𥴦𦀇𦟤𦽊𧀹𧌇𧜭𧶶𧿛𨅛𨍳𨧮𩠑𩷸𪇜𪔂𪚥",
  "香港九龍新界維多利亞海灣仔銅鑼尖沙咀旺角深水埗鰂魚涌赤鱲觀塘中環天星小輪" +
  "搭車轉線巴士電鐵站臺廣東話粵語街市茶餐廳凍奶鴛鴦菠蘿包雞蛋撻" +
  "嘅喺唔係冇嚟咗啲睇嘢畀佢哋嗰邊邨裏𨋢骨令直門過道",
/* /additional-scripts */
];
const characters = byId("characters");
/* additional-scripts */
/* tibetan */
// Map a Tibetan combining sign to a two-character example for the glyph grid.
const tibetanExamples = new Map(
  "རྐ རྒ སྔ ལྕ རྗ སྙ ལྟ རྡ སྣ སྤ སྦ སྨ རྩ རྫ ལྷ ཕ༹ ༡༘ ༡༙ ༡༾ ༡༿ ࿄࿆".split(" ").map(pair => [pair[1], pair])
);
/* /tibetan */
/* /additional-scripts */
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
/* additional-scripts */
/* devanagari */
  if (Object.hasOwn(devanagari, characters.lang)) maxWidth = 180;
/* /devanagari */
/* khmer */
/* tibetan */
/* burmese */
/* thai */
/* bengali */
  if (["bn", "my", "km", "bo", "dz", "th"].includes(characters.lang)) maxWidth = 180;
/* /bengali */
/* /thai */
/* /burmese */
/* /tibetan */
/* /khmer */
/* /additional-scripts */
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
/* additional-scripts */
  selectEgyptianFont(characters.lang === "egy" ? set : "", characters, byId("glyph"));
/* /additional-scripts */
  for (const glyph of set) {
    const button = document.createElement("button");
    button.type = "button";
    // A dotted base makes the combining marks visible without changing their code label.
    // Older browsers do not yet classify these two Unicode 18 marks.
    button.textContent = /^[\p{Mark}\u05C8\u05C9]/u.test(glyph) ? "◌" + glyph : glyph;
/* additional-scripts */
/* devanagari */
    if (Object.hasOwn(devanagari, characters.lang) && /^\p{Mark}/u.test(glyph)) {
      // Vedic visarga accents need a visarga before the mark.
      const base = /[\u1CE2-\u1CE8]/u.test(glyph) ? "कः" : "क";
      button.textContent = base + glyph;
    }
/* /devanagari */
/* amharic */
    if (characters.lang === "am" && /\p{Mark}/u.test(glyph)) button.textContent = "ሀ" + glyph;
/* /amharic */
/* thaana */
    // Show Thaana vowels and sukun on haa, keeping the mark's own code point.
    if (characters.lang === "dv" && /\p{Mark}/u.test(glyph)) button.textContent = "ހ" + glyph;
/* /thaana */
/* tibetan */
    // Show Tibetan and Dzongkha vowels and subjoined letters in context.
    if (["bo", "dz"].includes(characters.lang) && /\p{Mark}/u.test(glyph)) {
      button.textContent = tibetanExamples.get(glyph) || "ཀ" + glyph;
    }
/* /tibetan */
    // Dal carries the Arabic mark anchors and has no dots of its own.
/* urdu */
    if (characters.lang === "ur" && /\p{Mark}/u.test(glyph)) button.textContent = "د" + glyph;
/* /urdu */
/* bengali */
    // Show nukta on dda and the au length mark as part of the split vowel.
    if (characters.lang === "bn" && /^\p{Mark}/u.test(glyph)) {
      const base = glyph === "\u09BC" ? "ড" : glyph === "\u09D7" ? "কে" : "ক";
      button.textContent = base + glyph;
    }
/* /bengali */
/* burmese */
    // Show tall AA on kha, virama in a stack and other marks on ka.
    if (characters.lang === "my" && /\p{Mark}/u.test(glyph)) {
      const base = glyph === "\u102B" ? "ခ" : "က";
      button.textContent = base + glyph + (glyph === "\u1039" ? "က" : "");
    }
/* /burmese */
/* thai */
    // Show tone marks, vowels and the two parts of sara am on ko kai.
    if (characters.lang === "th") {
      if (/\p{Mark}/u.test(glyph) || glyph === "ำ") button.textContent = "ก" + glyph;
      if (glyph === "ๅ") button.textContent = "ฤๅ";
    }
/* /thai */
/* khmer */
    // Use familiar bases for Khmer register shifters and show coeng in a stack.
    if (characters.lang === "km" && /\p{Mark}/u.test(glyph)) {
      const base = {"\u17C9": "ម", "\u17CA": "ស"};
      button.textContent = (base[glyph] || "ក") + glyph + (glyph === "\u17D2" ? "រ" : "");
    }
/* /khmer */
/* /additional-scripts */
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
