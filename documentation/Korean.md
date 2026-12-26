# Sora KR · 한국어

**Version 2.102** fixes half-width vowel bounds and improves copying from PDFs. Replace older copies of both Sora KR fonts before exporting a new PDF.

![Sora KR in modern and historical Hangul, Hanja and Latin](../docs/sora-kr.png)

Install the [upright](../fonts/variable/SoraKR%5Bwght%5D.ttf) and [italic](../fonts/variable/SoraKR-Italic%5Bwght%5D.ttf) variable TTFs, then choose **Sora KR**. Both include Sora’s Latin and Cyrillic. The weight range is 100–800 with Regular at 400. In the [interactive specimen](../docs/index.html?lang=ko), open **Glyphs** and choose **Historical Hangul**, **Historical jamo** or **Hanja** to inspect individual forms.

## Drawing the letters

Compare the **o** in *Sora* with **ㅇ** in **아**, **오** and **강**. The outer curve and the counter come from the corresponding Latin master. Fitting them separately preserves the opening when the circle has to sit below two other letters. The same construction appears in **ㅎ**. Square stroke endings, slightly lighter horizontal strokes and a 9° italic carry through from Sora.

The shape of each letter depends on its position. In **가**, the right stroke of **ㄱ** sweeps down and left. In **고** and at the bottom of **각**, the square corner leaves room for the next row. In **읽** and **값**, narrower strokes keep the two final consonants distinct.

The historical letters **ㆁ** and **ㆆ** use the same bowl as **ㅇ**. The flat tip of **ㅿ** echoes the capital **A**, and the dots of **ㆍ** and the tone marks echo Sora’s period. In **日**, **田** and **正**, lighter horizontal bars keep the spaces between strokes open. More intricate Hanja such as **韓** and **漢** have a little more room and gain weight more slowly.

![Sora KR at reading sizes from 14 to 27 px with display samples, historical blocks and unit signs](../docs/sora-kr-text.png)

## Typing Old Hangul

Try copying `ᄒᆞᆫ글` or `ᄒᆞᄂᆞᆯ` into the specimen. The first block in `ᄒᆞᆫ글` uses U+1112, U+119E and U+11AB. The three conjoining letters share one em. The compatibility letters in `ㅎㆍㄴ` stay separate. Type a tone mark after the block, as in `ᄆᆞᆯ〮` or `ᄆᆞᆯ〯`.

Use an application with [OpenType Hangul shaping](https://learn.microsoft.com/en-us/typography/script-development/hangul). The font combines letter clusters with `ccmp` and selects initial, medial and final forms with `ljmo`, `vjmo` and `tjmo`. A renderer without these features may display the letters separately.

## Searchable PDFs

Select `ᄒᆞᆫ글`, `ᄆᆞᆯ〯` or `大韓民國` in the [PDF proof](../output/pdf/SoraKR-2.102-Hangul.pdf) and paste it into a Unicode text editor. In `ᄆᆞᆯ〯` the double dot sits on the left and copies last, after U+1106 U+119E U+11AF. The last code point is U+302F.

The font gives all 1,481 positional forms a PostScript name tied to the original jamo. Hanja and their lookalike radicals have separate glyph IDs. These changes let macOS write usable Unicode mappings for the tested historical text. A reader may still infer spaces before consecutive tone-marked blocks. When a shaping engine combines multiple letters into a single form, the resulting glyph alone cannot tell a reader which spelling you used.

### Print from Chrome

Open `SoraKR-Print.html` in Chrome and replace the sample with your passage. Press **⌘P** on Mac or **Ctrl+P** on Windows and Linux, or click **Print**. Choose **Save as PDF**, turn off **Headers and footers** and save. The editor works offline. Find it in `Web/` in the full ZIP or at the top level of the web ZIP. Use the updated editor and companion files together. The 2.102 fonts are unchanged.

**Check the blank lines.** Open the [five-page native Chrome sample](../output/pdf/SoraKR-Chrome-Blank-Lines.pdf), select all and compare with the [original text](../output/pdf/SoraKR-Chrome-Blank-Lines.txt). The 70 line breaks include 22 blank lines. The editor keeps the lines on either side of a gap on the same page and includes the extra line feeds in the PDF text mapping of the next printed glyph. Long series of gaps can make a page taller.

**Copy indentation and blank lines at both ends.** Open the [spacing sample](../output/pdf/SoraKR-Chrome-Whitespace.pdf) in Chrome’s PDF viewer. Use **Select All** and **Copy**, then paste into a plain-text editor and compare with the [source](../output/pdf/SoraKR-Chrome-Whitespace.txt). It starts with two line feeds and ends with three. The test includes indents and repeated spaces between words. Selecting only the visible letters can miss the surrounding whitespace.

Leave **Copy in → Chrome** selected for this workflow. Chrome’s PDF viewer normally collapses adjacent spaces. In this mode the print script separates them with zero-width characters that Chrome removes on copy. The optional **Download PDF** button has its own [four-page example](../output/pdf/SoraKR-Blank-Lines.pdf) and [source](../output/pdf/SoraKR-Blank-Lines.txt).

**Copy in other PDF readers.** Choose **Copy in → Other PDF readers** before exporting. Both exports use ordinary spaces and literal line feeds without adding invisible separators.

- **Print → Save as PDF** produces a [plain PDF](../output/pdf/SoraKR-Literal-Whitespace.pdf). The original whitespace is available to tools such as pypdf and MuPDF’s text-box extractor.
- **Download PDF** also includes the complete passage in a nonprinting note on the first page. Open the [sample with a note](../output/pdf/SoraKR-Reader-Note.pdf), open the note in the upper-left margin, click inside its text, then select all and copy. The [original text](../output/pdf/SoraKR-Chrome-Whitespace.txt) starts with two line feeds and ends with three. Use a reader that lets you select note text.

Page selection depends on the reader. PDFKit trims outer line breaks and can drop indentation. MuPDF’s selection API can replace line feeds with replacement characters, and PDF.js can skip initial whitespace. Use the note when exact spacing matters. It stores the original passage separately from the page text. If you remove comments, flatten the PDF or print it again, the note may disappear. If you redact the PDF, remove the note too.

**Keep the original lines.** Text wraps in the editor to fit your screen. The PDF keeps every nonempty source line on a single baseline so a reader has no margin wrap to copy. Short lines use A4. For longer lines, the editor widens the sheet to keep your chosen size. Select **Fit to A4** to keep A4 paper and reduce the type size across the document instead. Very long lines can make the type small, especially on fixed paper. The maximum automatic width is 14,400 pt, after which the editor also reduces the size.

For native printing from your own HTML, load `SoraKR-print.js` once alongside the [stylesheet](#web-use). On a plain-text article with `data-sora-kr-lines`, the script handles blank lines before Hangul blocks. Use the packaged editor for paragraphs beginning with Latin, Hanja or other scripts. It includes both styles and [HarfBuzz](../sources/vendor/harfbuzzjs/README.md) for local shaping and font subsetting. Ordinary web pages keep their own layout and printing behavior.

The script builds a temporary TrueType font for each weight and style used in the passage. This allows Chromium to embed the Hangul in a format that preserves word spaces in PDFKit. Each historical block maps to the complete sequence, including a trailing tone mark. Everything runs locally, and the script restores the screen fonts when the print dialog closes. Keep each block together in one text run. The script handles up to 48,000 distinct blocks per print job.

Try Select All in Preview on the [wide-page sample](../output/pdf/SoraKR-Original-Lines.pdf) and compare with its [source](../output/pdf/SoraKR-Original-Lines.txt). Its 36 source lines include 1,035 spaces and 35 line breaks. The [four-page sample](../output/pdf/SoraKR-PDFKit-Long.pdf) uses the same blocks with [shorter lines](../output/pdf/SoraKR-PDFKit-Long.txt).

### Preserve the typed sequence

For automated transcription, use the [plain-text exporter](../sources/export_korean_pdf.py) in the complete ZIP. Like **Download PDF**, it maps each shaped block to its original text, preserving even the difference between `ᄒᆞᆫᆫ` and `ᄒᆞᇿ`. Run these commands from the extracted folder in a Python 3.12 virtual environment.

```sh
python -m pip install -r PDF/requirements.txt
python PDF/export_korean_pdf.py input.txt output.pdf
```

Use a UTF-8 file. The exporter embeds the selected outlines and widens the sheet for long lines. Use `--fit-a4` for a fixed A4 width. Other options include `--italic`, `--weight 625` and `--size 16`. The exporter encodes blank rows with the following text and expands tabs to four-column stops. PDF readers may trim empty lines at document or page boundaries. Keep the original file for exact whitespace. In the repository, install `requirements-korean-pdf.txt` and use the scripts in `sources/`.

### Previously exported PDFs

Re-export the source with the print page or updated website when possible. In PDFs printed without the script, Chromium may have recorded the correct letters in an `ActualText` tag while assigning null values to individual glyphs. Some readers use only the glyph mappings. The [repair tool](../sources/repair_korean_pdf.py) copies the tagged text into those mappings, preserving glyphs, positions and the original file.

```sh
python PDF/repair_korean_pdf.py browser.pdf repaired.pdf
```

Choose a new output filename. This targets unsigned, unencrypted Chromium PDFs containing Sora KR Type 3 text in supported page-level spans. It cannot recover missing source text from untagged glyphs, scans or outlines. The reader may retain existing spaces or line breaks. Installing a font update does not change existing PDFs. If no usable tags remain, export again from the source.

## Coverage

- All 11,172 modern Hangul syllables from 가 to 힣 (U+AC00–D7A3), each one em wide.
- All 357 assigned conjoining jamo in Hangul Jamo, Extended-A and Extended-B, including the two fillers. Modern sequences such as `한` compose to the same block as `한`.
- All 94 compatibility jamo (U+3131–318E), including the filler, and the single and double tone marks (U+302E–302F).
- 30,289 unified and compatibility ideographs in Korean forms, including all 4,888 KS X 1001 Hanja entries. The font also retains 306 variation sequences.
- All 52 half-width Hangul forms, including the filler. Each occupies half an em and stays separate from its neighbours.
- Half-em title brackets 〈 〉, 《 》, 「 」 and 『 』, enclosed letters such as ㉠ and ㈜, full-width letters and punctuation, unit signs such as ㎡ and ㎏, and Sora’s proportional, tabular and full-width won signs.

Use a fallback for rare ideographs outside this set. The family is designed for horizontal text.

## Web use

For public pages, extract `SoraKR-Web-2.102.zip` to a directory on your server. Keep all the WOFF2 files beside `SoraKR.css`. Link the stylesheet once, then set `lang="ko"` on Korean content. The browser can load Hangul, punctuation, Latin and Cyrillic in one file per style and request the Hanja ranges used on the page. The 2.102 release starts at 436 KB for upright or 477 KB for italic. Each style has 34 further files for ideographs and radicals.

Include the optional 3.1 MiB script on pages where readers print historical Hangul. For a dedicated text sheet, place `data-sora-kr-lines="auto"` on one plain-text article, with a single font size and no extra padding. Use `"a4"` to fit the text to A4. Omit the attribute to keep your website’s own page layout.

```html
<link rel="stylesheet" href="/fonts/sora-kr/SoraKR.css">
<script defer src="/fonts/sora-kr/SoraKR-print.js"></script>
<style>@media print { body { margin: 0 } }</style>
<article lang="ko" data-sora-kr-lines="auto">ᄒᆞᆫ글 ᄆᆞᆯ〯
훈민정음 · 訓民正音</article>
```

For an offline app, the complete pair in `SoraKR-2.102.zip` keeps all glyphs in two files. Place the [upright](../fonts/woff2/SoraKR%5Bwght%5D.woff2) and [italic](../fonts/woff2/SoraKR-Italic%5Bwght%5D.woff2) files beside this stylesheet. Use only one of the two stylesheets per page.

```css
@font-face {
  font-family: "Sora KR";
  src: url("SoraKR[wght].woff2") format("woff2");
  font-weight: 100 800;
  font-display: swap;
}
@font-face {
  font-family: "Sora KR";
  src: url("SoraKR-Italic[wght].woff2") format("woff2");
  font-weight: 100 800;
  font-style: italic;
  font-display: swap;
}
:lang(ko) { font-family: "Sora KR", sans-serif; }
```

## Build and verify

Follow the [build guide](Building.md) to install the Python dependencies. Run the following commands from the repository root to build and check both styles, then package the complete and on-demand editions in `dist/`.

```sh
python -m pip install -r requirements-korean-pdf.txt
sources/build.sh --korean
python sources/check_korean.py fonts/variable/SoraKR*.ttf fonts/woff2/SoraKR*.woff2
python sources/check_korean_spacing.py fonts/variable/SoraKR*.ttf
fontbakery check-opentype --skip-network --error-code-on WARN fonts/variable/SoraKR*.ttf
python sources/check_korean_pdf.py
python sources/korean_pdf_proof.py output/pdf/SoraKR-2.102-Hangul.pdf
python sources/korean_print.py docs/fonts/SoraKR-print.js
python sources/package_korean.py --proof output/pdf/SoraKR-2.102-Hangul.pdf
python sources/korean_web.py
python sources/check_korean_web.py dist/SoraKR-Web-2.102.zip
```

The [browser test](../sources/check_korean_browser.py) uses Node.js and Playwright to print both styles from the extracted web package. It checks font fallback, PDF font encoding and exact Unicode extraction, including a four-page passage covering all 357 conjoining jamo. The test compares native Chromium output and **Download PDF** independently, checking every character and blank line across both page layouts. It runs the native tests with and without PDF tags, verifies the Skia producer and checks that printing restores the original text. Add `--pdfkit` on macOS to check the entire document selection and `--mupdf` with PyMuPDF installed to check a third reader.

```sh
npm install --no-save --prefix .build/browser playwright@1.66.1
.build/browser/node_modules/.bin/playwright install chromium
unzip -oq dist/SoraKR-Web-2.102.zip -d .build/kr/browser-test
PLAYWRIGHT=.build/browser/node_modules/playwright python sources/check_korean_browser.py .build/kr/browser-test/SoraKR.css
PLAYWRIGHT=.build/browser/node_modules/playwright node sources/check_korean_selection.cjs .build/kr/browser-test/SoraKR-Print.html
```

The [selection test](../sources/check_korean_selection.cjs) requires full Chromium with the built-in PDF viewer. It prints the editor offline, selects the whole PDF and compares the exact text with the input, including lines containing only spaces. It leaves your clipboard untouched. The browser test separately checks the literal mode with raw pypdf text, MuPDF text boxes and the note contents exposed by pypdf, MuPDF and PDFKit. It compares leading and trailing line feeds without trimming them.

The [Hangul source](../sources/extensions/hangul.py) defines the drawings at Thin, Regular and ExtraBold. The [builder](../sources/build_korean.py) adds them to Sora’s variable core as reusable TrueType components. The build copies both webfonts to `docs/fonts/`. Use `--output DIR` to keep a test build separate.

The [Hanja](../sources/extensions/hanja.py) and [Old Hangul](../sources/extensions/old_hangul.py) sources combine Sora drawings with adapted Korean outlines and positional rules from [Noto Sans CJK KR 2.004](https://github.com/notofonts/noto-cjk/tree/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans/Variable/TTF). The first build downloads the source to `.build/kr/NotoSansCJKkr-VF.ttf`. The builder checks its SHA-256 digest on every run and reuses the cached file offline.

© 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'. Distributed under the [SIL Open Font License 1.1](../OFL.txt).

The [checks](../sources/check_korean.py) run OpenType Sanitizer and compare the HarfBuzz output for every precomposed and decomposed modern syllable. They also check historical composition, tone placement, Hanja coverage, duplicate Hangul outlines, advances and changes in stroke weight. The [spacing test](../sources/check_korean_spacing.py) measures the clearance between actual jamo outlines at weights 100, 400, 635 and 800.

The [web package test](../sources/check_korean_web.py) sanitizes all 70 WOFF2 files. It compares the combined repertoire, variation sequences, advances and glyph bounds with the corresponding desktop font. The two styles were also tested with macOS CoreText and Chromium. At weight 625, rounding of spaces produced a 0.07 px difference at 16 px in one mixed-script test line.

The [PDF test](../sources/check_korean_pdf.py) compares two pages of extracted Unicode against the input without normalization. It exercises all 357 conjoining letters, including fillers, adjacent tone marks, mixed Latin and Hangul, Hanja, radicals and variation selectors. The same 1,570 characters matched in PDFKit, MuPDF and pypdf in the 2.102 release tests.

On macOS, the [native copy test](../sources/check_korean_macos.swift) prints both fonts through CoreText in memory, checks extracted text byte by byte and verifies PDFKit selections. Pass the proof as well to test the adjacent marked syllables. The test opens the font files directly without installing them.

```sh
swift sources/check_korean_macos.swift fonts/variable/SoraKR*.ttf output/pdf/SoraKR-2.102-Hangul.pdf
```
