"""Write the offline Sora reading proof beside the kit's fonts directory."""

import argparse
import json
from pathlib import Path

from metadata import EXPANDED_VERSION

# Each row supplies a language tag, menu label, display line and reading text.
# Keep the text in Unicode. In particular, the dot below plus a tone in Igbo
# and Yoruba, the Persian join control and the Lao clusters are intentional.
SAMPLES = {
    "Latin": [
        ("vi", "Vietnamese", "Bầu trời",
         "Tiếng Việt · Đường phố Hà Nội\nNguyễn Thị Hương · Ở ĐÂY\nẮ ằ ẳ ẵ ặ   Ấ ầ ẩ ẫ ậ   Ơ ớ ờ ở ỡ ợ   Ư ứ ừ ử ữ ự"),
        ("az", "Azerbaijani", "Günəş",
         "Azərbaycan dili · Bakı\nƏli və Aysel · Çç Əə Ğğ Iı İi Öö Şş Üü\n12,50 ₼"),
        ("eo", "Esperanto", "Ĉielo",
         "La ĉielo estas blua.\nĈĉ Ĝĝ Ĥĥ Ĵĵ Ŝŝ Ŭŭ"),
    ],
    "West African Latin": [
        ("yo", "Yoruba", "Yorùbá",
         "Èdè Yorùbá · Ẹ káàárọ̀\nỌjọ́ · Ilé ẹ̀kọ́ · Ṣé àlàáfíà ni?\nẸ́ ẹ̀ Ọ́ ọ̀ Ṣ ṣ   É̩ è̩ Ó̩ ò̩\nǏ ǐ Ǒ ǒ   Ǒ̩ ǒ̩"),
        ("ig", "Igbo", "Nnọọ",
         "Asụsụ Igbo · Ụlọ akwụkwọ\nỊ́ ị̀ Ọ́ ọ̀ Ụ́ ụ̀ Ṅ ṅ   Ḿ ḿ Ǹ ǹ\nƟ ɵ   Ọ ọ"),
        ("ha", "Hausa", "Barka!",
         "Ƙasar Hausa · Ɓangare · ɗaya\nƁɓ Ɗɗ Ƙƙ Ƴƴ   ₦1,250"),
        ("bm", "Bambara", "Bamanankan",
         "I ni ce · I ni sogoma\nƐɛ Ɔɔ Ɲɲ Ŋŋ   Ɛ́ ɛ̀ Ɔ́ ɔ̀"),
    ],
    "Greek": [
        ("el", "Modern Greek", "Ουρανός",
         "Καλημέρα από την Αθήνα!\nΓλώσσα · Φως · Άνοιξη · Μαΐου\nΆ Έ Ή Ί Ό Ύ Ώ   ά έ ή ί ό ύ ώ   ϊ ϋ ΐ ΰ"),
    ],
    "Arabic script": [
        ("fa", "Persian", "آسمان آبی",
         "زبان فارسی · صبح بخیر\nخانۀ من · خانهٔ من · کتاب‌ها"),
        ("ckb", "Sorani Kurdish", "سڵاو",
         "کوردیی ناوەندی · ڕۆژ باش\nڕ ڤ ڵ ۆ ێ ە"),
        ("ug", "Uyghur", "ئۇيغۇرچە",
         "ئۇيغۇر تىلى · ياخشىمۇسىز\nئا ئە ئو ئۇ ئۆ ئۈ ئې ئى"),
        ("ps", "Pashto", "پښتو",
         "پښتو ژبه · نړۍ · سهار مو پخیر\nځ څ ډ ړ ږ ښ ګ ڼ ۍ ې"),
        ("sd-Arab", "Sindhi", "سنڌي ٻولي",
         "سنڌي · ڪتاب · ٻولي\nٿ ڀ ڄ ڃ ڇ ڊ ڌ ڍ ڏ ڙ ڦ ڪ ڱ ڳ ڻ"),
    ],
    "South and Southeast Asia": [
        ("pa-Guru", "Punjabi (Gurmukhi)", "ਪੰਜਾਬੀ",
         "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ ਜੀ।\nਪੰਜਾਬੀ ਭਾਸ਼ਾ · ਗੁਰਮੁਖੀ · ਅੱਖਰ\n੦੧੨੩੪੫੬੭੮੯"),
        ("gu", "Gujarati", "ગુજરાતી",
         "નમસ્તે · ગુજરાતી ભાષા\nઅક્ષર · પુસ્તક · શિક્ષણ\n૦૧૨૩૪૫૬૭૮૯"),
        ("or", "Odia", "ଓଡ଼ିଆ",
         "ନମସ୍କାର · ଓଡ଼ିଆ ଭାଷା\nଅକ୍ଷର · ପୁସ୍ତକ · ଶିକ୍ଷା\n୦୧୨୩୪୫୬୭୮୯"),
        ("ta", "Tamil", "வணக்கம்",
         "தமிழ் மொழி · தமிழ்நாடு\nஎழுத்து · புத்தகம் · பள்ளி\n௦௧௨௩௪௫௬௭௮௯"),
        ("te", "Telugu", "తెలుగు",
         "నమస్కారం · తెలుగు భాష\nఅక్షరం · పుస్తకం · విద్య\n౦౧౨౩౪౫౬౭౮౯"),
        ("kn", "Kannada", "ಕನ್ನಡ",
         "ನಮಸ್ಕಾರ · ಕನ್ನಡ ಭಾಷೆ\nಅಕ್ಷರ · ಪುಸ್ತಕ · ಶಿಕ್ಷಣ\n೦೧೨೩೪೫೬೭೮೯"),
        ("ml", "Malayalam", "മലയാളം",
         "നമസ്കാരം · മലയാള ഭാഷ\nഅക്ഷരം · പുസ്തകം · കേരളം\n൦൧൨൩൪൫൬൭൮൯"),
        ("si", "Sinhala", "ආයුබෝවන්",
         "සිංහල භාෂාව · ශ්‍රී ලංකාව\nඅකුරු · පොත · පාසල"),
        ("lo", "Lao", "ສະບາຍດີ",
         "ພາສາລາວ · ວຽງຈັນ\nປື້ມ · ໂຮງຮຽນ · ນ້ຳ\n໐໑໒໓໔໕໖໗໘໙"),
    ],
    "Signs and figures": [
        ("en", "Interface symbols", "← ↑ → ↓",
         "✓ Saved   ✗ Cancel   ↗ Open\n○ Off   ● On   ↔ Switch\nSign‐in · Wi‑Fi · 10–12"),
        ("en", "Mathematics", "π ≈ 3.14",
         "√49 = 7   1 ≠ 0   ∑   ∫   ∞\nx² + y² = z²   H₂O\n⁰¹²³⁴⁵⁶⁷⁸⁹   ₀₁₂₃₄₅₆₇₈₉"),
        ("en", "Currency", "₦ ₵ ₫ ₼",
         "₦1,250   ₵48.50   ₱399\n25.000 ₫   18,40 ₼   ₭90,000   ₨500\n₹ € £ $ ¥ ₩ ₽ ₴ ₸ ₮ ₿"),
        ("en", "Fractions", "⅓ ⅔ ⅞",
         "⅛   ⅜   ⅝   ⅞   ⅓   ⅔\n1/8   3/8   5/8   7/8   1/3   2/3\n¼   ½   ¾"),
    ],
    "Cuneiform": [
        ("sux-Xsux", "Sumerian", "𒀭𒂗𒆠",
         "𒀭𒂗𒆠   𒀭𒂗𒆤   𒀭𒈹\n𒀭   𒂗   𒆠   𒆤   𒈹"),
        ("akk-Xsux", "Akkadian", "𒀭𒄑𒂆𒈦",
         "𒃻 𒅘𒁀 𒄿𒈬𒊒 𒅖𒁲 𒈠𒀀𒋾\n𒀭𒄑𒂆𒈦 𒃻 𒅘𒁀 𒄿𒈬𒊒"),
    ],
    "Regional editions": [
        ("ja", "Japanese", "空と光",
         "① 東京 → ② 京都 → ③ 大阪\n①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳\n←↑→↓ ○●◎ △▲▽▼ □■◇◆ ★☆ ‥ ≠ ∞"),
        ("ko", "Korean", "하늘과 빛",
         "① 서울 → ② 부산 → ③ 제주\n㉠ ㉡ ㉢   ㈜   ㎡   ㎏   ₩12,000\n←↑→↓ ○●◎ △▲▽▼ □■◇◆ ★☆ ‥ ≠ ∞"),
    ],
    "Comparison": [
        ("mul", "Mixed text", "Sora · Σόρα",
         "Bakı · Αθήνα · Hà Nội\nਭਾਸ਼ਾ · தமிழ் · తెలుగు · ಕನ್ನಡ · മലയാളം\nآسمان · ສະບາຍດີ · 𒀭𒂗𒆠\nန့်꠸   န့်꠹   ငွေ့꠸   လှူ့꠹"),
    ],
}


def faces(suffixes=("", "JP", "KR")):
    rules = []
    for suffix in suffixes:
        for style, italic in (("normal", ""), ("italic", "-Italic")):
            rules.append(
                f'@font-face{{font-family:Sora{suffix};font-style:{style};font-weight:100 800;'
                f'src:url("fonts/woff2/Sora{suffix}{italic}%5Bwght%5D.woff2") format("woff2");'
                'font-display:swap}'
            )
    return "\n".join(rules)


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sora __RELEASE__</title>
__LINK__
<style>
__FACES__
:root {
  --paper:#f9f8f4;--ink:#201f1e;--muted:#696763;--line:#d4d2ca;--red:#d71e29;
  --family:Sora;--slant:normal;--weight:500;--features:normal;
  font:400 16px/1.5 Sora,system-ui,sans-serif;color:var(--ink);background:var(--paper);
  font-synthesis:none;
}
* {box-sizing:border-box}
body {max-width:1512px;margin:0 auto;padding:0 clamp(16px,4.6vw,76px)}
button,select,input {font:inherit;color:inherit;cursor:pointer}
button,select {background:none;border:0;padding:0}
button {display:inline-flex;gap:8px;align-items:center;justify-content:center}
button:hover {text-decoration:underline;text-underline-offset:4px}
:focus-visible {outline:2px solid currentColor;outline-offset:4px}
svg {display:block;width:20px;height:20px;stroke:currentColor;stroke-width:1.7;fill:none}
h1,h2,p {margin:0}
header,footer,.bar,.row,.tag,.switch {display:flex;align-items:center;justify-content:space-between;gap:14px}
header {height:92px;border-bottom:1px solid var(--ink)}
h1 {font-size:32px;display:flex;align-items:center;gap:10px;font-weight:650;letter-spacing:-.055em}
h1 svg {width:31px;height:31px;fill:var(--red);stroke:none}
h1 small {font-size:14px;align-self:baseline;letter-spacing:0;font-weight:450;margin-left:1px}
header .bar {gap:24px;font-size:14px}
header button[aria-pressed=true] {color:var(--red)}
#single {display:grid;grid-template-columns:minmax(0,1fr) minmax(320px,29%);gap:clamp(24px,3.8vw,58px);padding:32px 0 40px}
.poster {background:var(--red);color:white;border-radius:4px;min-height:430px;
  display:grid;grid-template-rows:auto 1fr auto;align-items:center;padding:22px 26px}
.poster[data-tone=ink] {background:#201f1e}
.poster[data-tone=paper] {background:#fff;color:var(--ink);box-shadow:inset 0 0 0 1px var(--line)}
.poster .bar {font-size:13px;font-weight:500;min-height:32px}
.poster .bar button {min-height:32px}
.poster .bar button:disabled,button:disabled {opacity:.48;cursor:default;text-decoration:none}
.count {font-variant-numeric:tabular-nums;white-space:nowrap}
nav {display:flex;align-items:center;gap:12px}
nav button {width:36px;height:36px;border-radius:50%;border:1px solid currentColor;font-size:19px}
nav button:hover {text-decoration:none;background:#ffffff24}
.proof {__FAMILY_RULE__font-style:var(--slant);font-weight:var(--weight);
  font-feature-settings:var(--features);font-kerning:normal;white-space:pre-wrap;overflow-wrap:anywhere;
  min-width:0;line-height:1.65}
[contenteditable] {cursor:text;caret-color:currentColor}
#display {min-width:0;text-align:center;padding:.08em 0;line-height:1.54;font-size:100px;min-height:1.54em}
#display:focus {outline:1px dashed currentColor;outline-offset:3px}
#measure {position:fixed;left:-100000px;top:0;white-space:pre;visibility:hidden;font-size:100px}
#settings {display:flex;flex-direction:column;justify-content:space-between;gap:24px}
.meta,.label {font-size:12px;font-weight:500;letter-spacing:.09em;text-transform:uppercase;color:var(--muted)}
.chooser {position:relative;border-bottom:1px solid var(--ink);display:flex;align-items:center;
  justify-content:space-between;gap:10px;padding:8px 0 12px}
.chooser select {position:absolute;inset:0;width:100%;height:100%;opacity:0}
.chooser:focus-within {outline:2px solid var(--red);outline-offset:3px}
.chooser strong {font-size:clamp(24px,2.1vw,34px);font-weight:550;line-height:1.28;letter-spacing:-.04em}
.chooser svg {min-width:22px}
#language {font-size:13px;color:var(--muted);margin-top:10px}
.slider {display:block;font-size:14px}
output {font-weight:550;font-variant-numeric:tabular-nums}
input[type=range] {appearance:none;width:100%;height:24px;background:transparent;margin:5px 0 0;display:block}
input[type=range]::-webkit-slider-runnable-track {height:2px;background:var(--ink)}
input[type=range]::-moz-range-track {height:2px;background:var(--ink)}
input[type=range]::-webkit-slider-thumb {appearance:none;width:16px;height:16px;margin-top:-7px;background:var(--ink);border-radius:50%}
input[type=range]::-moz-range-thumb {width:16px;height:16px;background:var(--ink);border:none;border-radius:50%}
.small {font-size:13px;color:var(--muted);text-decoration:underline;text-underline-offset:3px}
.axes {display:grid;gap:9px}
.switch {font-size:14px;justify-content:start;gap:7px;cursor:pointer}
.switch input {margin:0;width:17px;height:17px;accent-color:var(--ink)}
.switches {display:flex;gap:12px 18px;flex-wrap:wrap}
#caps {font-size:14px;border-bottom:1px solid var(--line);padding:4px 0;width:100%}
.swatches {display:flex;align-items:center;gap:10px}
.swatches button {border-radius:50%;width:23px;height:23px;background:var(--red);border:1px solid #0002}
.swatches button[data-tone=paper] {background:#fff}
.swatches button[data-tone=ink] {background:var(--ink)}
.swatches button[aria-pressed=true] {outline:1px solid;outline-offset:3px}
#settings>.bar {border-top:1px solid var(--line);padding-top:17px}
#direction {font-size:14px;max-width:158px}
.reading {min-width:0;border-top:1px solid var(--ink);padding-top:20px}
h2 {font-size:19px;line-height:1.25;font-weight:550;letter-spacing:-.025em}
#paragraph {font-size:clamp(22px,2vw,32px);padding:18px 0;line-height:1.8;min-height:3em}
#scale {margin-top:14px}
#scale>div {display:grid;grid-template-columns:44px minmax(0,1fr);align-items:baseline;padding:6px 0;
  border-bottom:1px solid var(--line)}
#scale .proof {font-size:clamp(20px,1.8vw,28px);line-height:1.55}
#scale small {font-variant-numeric:tabular-nums;color:var(--muted);font-size:11px}
footer {padding:20px 0 36px;font-size:12px;color:var(--muted);border-top:1px solid var(--line)}
#all {padding:24px 0 48px}
#all h2 {margin:30px 0 14px}
#all button {display:grid;width:100%;grid-template-columns:minmax(165px,22%) 1fr auto;
  gap:20px;align-items:center;padding:14px 0;border-top:1px solid var(--line);text-align:left}
#all button:hover {text-decoration:none;color:var(--red)}
#all .proof {font-size:clamp(24px,2.8vw,45px)}
#all small {display:block;color:var(--muted);font-size:12px;margin-top:2px}
#alert {padding:16px 0;color:#ab141e}
[hidden] {display:none!important}
@media(max-width:900px) {
  #single {grid-template-columns:minmax(0,1fr);padding-top:20px;gap:24px}
  .poster {min-height:clamp(265px,48vw,410px);padding:16px 20px}
  #settings {gap:16px}
  .axes {grid-template-columns:1fr 1fr;gap:24px}
  header {height:72px}
  #scale .proof {font-size:27px}
}
@media(max-width:560px) {
  h1 {font-size:24px;gap:7px} h1 svg {width:23px;height:23px} h1 small {font-size:11px}
  header .bar {gap:13px;font-size:13px} header button svg {width:17px}
  header button {gap:5px} #print span {display:none} .poster {padding:14px}
  #all button {grid-template-columns:minmax(0,1fr) auto;gap:8px}
  #all button .proof {grid-column:1/-1;grid-row:2}
  #all small {display:inline;margin-left:10px}
  .switches {gap:10px} .switch {font-size:13px}
  .meta,.label {font-size:11px}
  .poster .bar {font-size:12px} .axes {gap:16px}
  .swatches button {width:21px;height:21px}
  footer {display:block}
}
@media print {
  body {padding:0;background:white}
  header {height:56px}
  header .bar,nav,#settings .axes,#settings .switches,#settings>.bar,#settings select,
  .poster button,.reading button,footer,.chooser svg,#all svg {display:none}
  #single {display:block}
  .poster {min-height:0;background:white!important;color:black;padding:0}
  #display {font-size:52pt!important}
  #settings {margin:16px 0}
  .reading {break-inside:avoid;border:0}
  #paragraph,#scale .proof {font-size:15pt}
  #all h2 {break-after:avoid} #all button {break-inside:avoid}
}
</style>
</head>
<body>
<header>
  <h1><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M1 1h30v4H18v4h13v4H20l11 18h-5L16 15 6 31H1l11-18H1V9h13V5H1Z"/></svg>Sora <small>__RELEASE__</small></h1>
  <div class="bar">
    <button id="browse" aria-pressed="false" aria-controls="all"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z"/></svg><span>All samples</span></button>
    <button id="print" aria-label="Print proof"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 8V3h12v5M6 17H3V8h18v9h-3M6 14h12v7H6zM17 11h1"/></svg><span>Print</span></button>
  </div>
</header>
<p id="alert" role="alert" hidden></p>
<main>
  <section id="single" aria-label="Type specimen">
    <div class="poster" data-tone="red" id="poster">
      <div class="bar">
        <span id="family">Sora</span>
        <nav aria-label="Samples">
          <button id="previous" aria-label="Previous sample">←</button>
          <span class="count" id="counter"></span>
          <button id="next" aria-label="Next sample">→</button>
        </nav>
      </div>
      <div class="proof" id="display" role="textbox" contenteditable="plaintext-only" aria-label="Display text" aria-multiline="true" spellcheck="false"></div>
      <div class="bar">
        <button id="edit"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20l1-5L17 3l4 4L9 19zM14 6l4 4"/></svg>Edit text</button>
        <button id="restore" disabled>Restore text</button>
      </div>
    </div>
    <div id="settings" role="group" aria-label="Type settings">
      <div>
        <div class="meta" id="group"></div>
        <div class="chooser">
          <strong id="sample-name" aria-live="polite"></strong>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8l8 8 8-8"/></svg>
          <select id="sample" aria-label="Choose sample"></select>
        </div>
        <div class="row" id="language">
          <span id="tag"></span>
          <select id="direction" aria-label="Reading direction">
            <option value="ltr">Left to right</option><option value="rtl">Right to left</option><option value="auto">Automatic</option>
          </select>
        </div>
      </div>
      <div class="axes">
        <div class="slider">
          <div class="row"><label for="weight">Weight</label><output for="weight" id="weight-out"></output></div>
          <input type="range" min="100" max="800" step="1" value="500" id="weight">
        </div>
        <div class="slider">
          <div class="row"><label for="size">Size</label><button id="fit" class="small" aria-pressed="true">Fit</button><output for="size" id="size-out"></output></div>
          <input type="range" min="12" max="240" value="120" id="size">
        </div>
      </div>
      <div class="switches">
        <label class="switch"><input type="checkbox" id="italic">Italic</label>
        <label class="switch"><input type="checkbox" id="tabular">Tabular</label>
        <label class="switch"><input type="checkbox" id="fractions">Fractions</label>
        <select id="caps" aria-label="Latin capitalization">
          <option value="normal">Standard case</option>
          <option value="small">Small caps</option>
          <option value="all">All small caps</option>
        </select>
      </div>
      <div class="bar">
        <div class="swatches" role="group" aria-label="Display background">
          <button data-tone="red" aria-pressed="true" aria-label="Red"></button>
          <button data-tone="paper" aria-pressed="false" aria-label="White"></button>
          <button data-tone="ink" aria-pressed="false" aria-label="Black"></button>
        </div>
        <button class="small" id="reset">Reset settings</button>
      </div>
    </div>
    <section class="reading">
      <div class="bar"><h2>Reading text</h2><button id="edit-reading" class="small">Edit</button></div>
      <div class="proof" id="paragraph" role="textbox" contenteditable="plaintext-only" aria-label="Reading text" aria-multiline="true" spellcheck="false"></div>
    </section>
    <section class="reading">
      <h2>Weight range</h2>
      <div id="scale"></div>
    </section>
  </section>
  <section id="all" aria-label="All samples" hidden></section>
  <span id="measure" class="proof" aria-hidden="true"></span>
</main>
<footer><span>Edits stay on this page until you reload it.</span><span>Sora __RELEASE__ · Offline specimen</span></footer>
<noscript>Enable JavaScript to edit and compare samples.</noscript>
<script>
"use strict";
const groups = __SAMPLES__;
const byId = id => document.getElementById(id);
const samples = [];
const picker = byId('sample'), display = byId('display'), paragraph = byId('paragraph');
const direction = byId('direction'), measure = byId('measure'), scale = byId('scale');
const weight = byId('weight'), size = byId('size'), all = byId('all');
const family = lang => (__FAMILIES__)[lang] || 'Sora';
let current, autoFit = true;
function element(tag, text = '') {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}
for (const [group, rows] of Object.entries(groups)) {
  const options = document.createElement('optgroup');
  options.label = group;
  picker.append(options);
  for (const [lang, name, line, body] of rows) {
    const dir = group === 'Arabic script' ? 'rtl' : lang === 'mul' ? 'auto' : 'ltr';
    options.append(new Option(name, samples.length));
    samples.push({group,lang,name,dir,line,body,headline:line,reading:body,direction:dir});
  }
}
for (let w=100; w<=800; w+=100) {
  const row = element('div'), word = element('span');
  word.className = 'proof';
  word.style.fontWeight = w;
  row.append(element('small', w), word);
  scale.append(row);
}
function fit() {
  if (all.hidden && autoFit) {
    measure.textContent = current.headline || current.line;
    const width = Math.max(1,measure.getBoundingClientRect().width);
    size.value = Math.min(205,Math.floor(display.clientWidth * 90 / width));
  }
  display.style.fontSize = size.value+'px';
  byId('size-out').textContent = size.value+' px';
  byId('fit').setAttribute('aria-pressed', autoFit);
}
function compare() {
  for (const span of scale.querySelectorAll('.proof')) span.textContent = current.headline;
  byId('restore').disabled = current.headline === current.line && current.reading === current.body;
  fit();
}
function setDirection(value) {
  current.direction = direction.value = value;
  for (const node of [display,paragraph,measure,...scale.querySelectorAll('.proof')]) {
    node.lang = current.lang;
    node.dir = value;
  }
  fit();
}
function refresh() {
  const style = document.documentElement.style;
  style.setProperty('--weight',weight.value);
  style.setProperty('--slant',byId('italic').checked ? 'italic' : 'normal');
  const caps = byId('caps').value;
  style.setProperty('--features',[
    '"tnum" '+Number(byId('tabular').checked), '"frac" '+Number(byId('fractions').checked),
    '"smcp" '+Number(caps !== 'normal'), '"c2sc" '+Number(caps === 'all')
  ].join(', '));
  byId('weight-out').textContent = weight.value;
  fit();
}
function show(index) {
  all.hidden = true;
  byId('single').hidden = false;
  byId('browse').setAttribute('aria-pressed','false');
  byId('browse').querySelector('span').textContent = 'All samples';
  index = (index + samples.length) % samples.length;
  current = samples[index];
  picker.value = index;
  byId('sample-name').textContent = current.name;
  byId('group').textContent = current.group;
  byId('tag').textContent = 'lang="' + current.lang + '"';
  byId('family').textContent = family(current.lang).replace('Sora','Sora ').trim();
  document.documentElement.style.setProperty('--family',family(current.lang));
  byId('counter').textContent = String(index+1).padStart(2,'0') + ' / ' + samples.length;
  display.textContent = current.headline;
  paragraph.textContent = current.reading;
  setDirection(current.direction);
  compare();
}
function browse() {
  if (!all.hidden) { show(picker.selectedIndex); return; }
  all.replaceChildren();
  let last = '';
  samples.forEach((s,i) => {
    if (s.group !== last) all.append(element('h2',last = s.group));
    const button = element('button'), info = element('span',s.name), word = element('span',s.headline);
    info.append(element('small',s.lang));
    word.lang = s.lang;
    word.dir = s.direction;
    word.className = 'proof';
    word.style.setProperty('--family',family(s.lang));
    button.append(info,word,element('span','→'));
    button.onclick = () => { show(i); picker.focus({preventScroll:true}); window.scrollTo(0,0); };
    all.append(button);
  });
  byId('single').hidden = true;
  all.hidden = false;
  byId('browse').setAttribute('aria-pressed','true');
  byId('browse').querySelector('span').textContent = 'Type tester';
}
function tone(value) {
  byId('poster').dataset.tone = value;
  for (const btn of document.querySelectorAll('.swatches button')) {
    btn.setAttribute('aria-pressed',btn.dataset.tone === value);
  }
}
function edit(target) {
  target.focus();
  const selection = getSelection();
  selection.selectAllChildren(target);
}
byId('previous').onclick = () => show(picker.selectedIndex-1);
byId('next').onclick = () => show(picker.selectedIndex+1);
byId('browse').onclick = browse;
byId('print').onclick = async () => { await document.fonts.ready; window.print(); };
picker.onchange = () => show(picker.selectedIndex);
byId('edit').onclick = () => edit(display);
byId('edit-reading').onclick = () => edit(paragraph);
byId('restore').onclick = () => {
  current.headline = current.line;
  current.reading = current.body;
  show(picker.selectedIndex);
};
display.oninput = () => { current.headline = display.innerText; compare(); };
paragraph.oninput = () => { current.reading = paragraph.innerText; compare(); };
direction.onchange = () => setDirection(direction.value);
weight.oninput = refresh;
byId('caps').onchange = refresh;
size.oninput = () => { autoFit = false; fit(); };
byId('fit').onclick = () => { autoFit = true; fit(); };
for (const control of document.querySelectorAll('.switch input')) control.onchange = refresh;
for (const btn of document.querySelectorAll('.swatches button')) btn.onclick = () => tone(btn.dataset.tone);
byId('reset').onclick = () => {
  autoFit = true;
  weight.value = 500;
  byId('caps').value = 'normal';
  for (const input of document.querySelectorAll('.switch input')) input.checked = false;
  setDirection(current.dir);
  tone('red');
  refresh();
};
document.fonts.addEventListener('loadingdone',fit);
document.fonts.addEventListener('loadingerror',() => {
  const warning = byId('alert');
  warning.textContent = 'A font could not load. Keep __ASSETS__ beside this page and reopen the proof.';
  warning.hidden = false;
});
window.addEventListener('resize',fit);
show(0);
refresh();
</script>
</body>
</html>
"""


def write_proof(output_dir: Path, web=False):
    """Write the full kit index or the on-demand kit's local Specimen.html."""
    output_dir.mkdir(parents=True, exist_ok=True)
    samples = dict(SAMPLES)
    if web:
        # Keep font-family unset on the sample nodes. The generated stylesheet
        # has zero-specificity :lang() rules for marks, joiners and punctuation.
        del samples["Regional editions"]
        page = PAGE.replace("__LINK__", '<link rel="stylesheet" href="sora.css">')
        page = page.replace("__FACES__", "").replace("__FAMILY_RULE__", "")
        page = page.replace("__FAMILIES__", "{}").replace("__ASSETS__", "sora.css and the fonts folder")
    else:
        page = PAGE.replace("__LINK__", "").replace("__FACES__", faces())
        page = page.replace("__FAMILY_RULE__", "font-family:var(--family),Sora,sans-serif;")
        page = page.replace("__FAMILIES__", "{ja:'SoraJP',ko:'SoraKR'}")
        page = page.replace("__ASSETS__", "the fonts/woff2 folder")
    data = json.dumps(samples, ensure_ascii=False).replace("<", r"\u003c")
    target = output_dir / ("Specimen.html" if web else "index.html")
    target.write_text(page.replace("__RELEASE__", EXPANDED_VERSION).replace("__SAMPLES__", data), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--web", action="store_true", help="use the on-demand sora.css beside Specimen.html")
    args = parser.parse_args()
    write_proof(args.output_dir, web=args.web)
