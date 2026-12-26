# Cuneiform in Sora

Install [Sora Variable](../fonts/variable/Sora%5Bwght%5D.ttf) and [Sora Italic Variable](../fonts/variable/Sora-Italic%5Bwght%5D.ttf), or choose a static weight. All eight weights of Sora include the same signs in upright and italic.

For a release with Latin, Cyrillic and cuneiform, use **Sora-Cuneiform-Variable.zip** for desktop apps with variable font support. **Sora-Cuneiform.zip** also includes static TTFs, OTFs, WOFF2s and the offline tester. The core and cuneiform editions share the Sora family name. Remove a previous installation before switching editions.

In the [specimen](../docs/index.html?lang=sux), use **Glyphs → Character set** to browse the six sets below. Selecting a sign shows its code point. **Try in tester** lets you compare the same sign at different weights and sizes. You can also paste Unicode text directly into the tester.

## Reading proof

Read [Tablet I, lines 1–8 of the Epic of Gilgamesh](../docs/gilgamesh.html) or open the [printable PDF](../output/pdf/Gilgamesh-Sora.pdf). The English translation was prepared for this specimen. The Akkadian text combines readings from multiple manuscripts and supplies missing signs without brackets. Spaces between words are editorial. The enlarged signs in the heading spell Gilgamesh’s name as it appears at the start of line 3.

The reconstruction follows [A. R. George’s Standard Babylonian edition](https://www.ebl.lmu.de/corpus/L/1/4/SB/I), with spellings checked against the [manuscript readings](https://www.ebl.lmu.de/api/texts/L/1/4/chapters/SB/I) and sign values from the [Oracc Sign List](https://oracc.museum.upenn.edu/osl/signlist/).

## Coverage

Sumerian and Akkadian share the main cuneiform inventory. Sora uses one contemporary drawing for each encoded character. Individual scribal hands, regional variants and historical periods can differ in shape. The font expects encoded signs, so typing a Latin transliteration leaves it in Latin.

| Set | Assigned range in [Unicode 18.0](https://www.unicode.org/Public/18.0.0/ucd/Scripts.txt) | Characters |
| --- | --- | ---: |
| [Cuneiform](https://www.unicode.org/Public/18.0.0/charts/nameslist/12000/) | U+12000–12399 | 922 |
| [Numbers and punctuation](https://www.unicode.org/Public/18.0.0/charts/nameslist/12400/) | U+12400–1247F | 128 |
| [Early Dynastic](https://www.unicode.org/Public/18.0.0/charts/nameslist/12480/) | U+12480–12543 | 196 |
| [Archaic numerals](https://www.unicode.org/Public/18.0.0/charts/nameslist/12550/) | U+12550–12686 | 311 |
| [Ugaritic](https://www.unicode.org/Public/18.0.0/charts/nameslist/10380/) | U+10380–1039D, U+1039F | 31 |
| [Old Persian](https://www.unicode.org/Public/18.0.0/charts/nameslist/103A0/) | U+103A0–103C3, U+103C8–103D5 | 50 |
| **Total** | | **1,638** |

Some signs have the same conventional shape but different uses. For example, the sign DIŠ (U+12079) and the Old Assyrian word divider (U+12470) are both single vertical wedges. Each has its own Unicode mapping. Applications with older Unicode data may treat the newest numerals as unassigned.

## Historical review

The [review of all six sets](CuneiformReview.md) documents 268 revised drawings and the sources used to check them. Compare [eight examples before and after revision](Sora-Cuneiform-Changes.png). Both release archives include the review and a [sign index](CuneiformIndex.tsv) with a Unicode chart link for every character, correction aliases and historical catalogue numbers where available.

For a proposed correction, include the code point, a reference drawing and the date or period of the source if known.

## Design and sources

The drawings use Sora’s 1,000-unit em and 730-unit cap height. A flat head tapers into a square-ended stem. Horizontal strokes are optically lighter than vertical ones. Complex signs can extend above and below the capitals. To keep the small spaces open, the weight adjustment takes the distance to neighboring edges into account. The italics lean 9° around mid-cap height and keep the upright advances.

The [extension sources](../sources/extensions/) are editable and build offline.

- `wedges.txt` and `alphabets.txt` give the centerlines of individual strokes. Each row starts with a hexadecimal code point. A straight wedge has a head, tip and head width. An angle wedge has two tips separated by an elbow position, followed by the elbow width.
- `cuneiform.txt` contains angular contours for joined signs and compounds, with each closed contour written as a space-separated group of x,y pairs. Exterior contours run counterclockwise. `cuneiform.py` draws the three optical masters from these outlines and the stroke layouts.
- `archaic.py` constructs the archaic and proto-cuneiform numerals from repeated impressions and their modifiers, following the sign series in the Unicode charts.

The compound drawings and stroke layouts adapt the [Noto Sans Cuneiform](https://github.com/notofonts/cuneiform/tree/1ce983e6fb016bddab9311703ea3cc44d767f858), [Noto Sans Old Persian](https://github.com/notofonts/old-persian/tree/cea0080e2e01f9b9f7750df0e72da6c117a999ea) and [Noto Sans Ugaritic](https://github.com/notofonts/ugaritic/tree/7c0da782a7b8d67cac3937ad68beffe27be2c5a0) sources. Copyright 2022 The Noto Project Authors. Sora and the adapted drawings are distributed under the [SIL Open Font License 1.1](../OFL.txt).

## Build and test

Use Python 3.12 and the [pinned dependencies](../requirements.txt). From the repository root, run the following commands.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python sources/test_cuneiform_repro.py
bash sources/build.sh --cuneiform --output .build/cuneiform-release
python sources/check.py --cuneiform --fonts .build/cuneiform-release
python sources/check_outlines.py --fonts .build/cuneiform-release
python sources/package_cuneiform.py
(cd dist && shasum -a 256 -c Sora-Cuneiform-SHA256SUMS)
```

For a quicker preview, add `--variable-only` to the build, `check.py` and packaging commands. The preview goes to `.build/cuneiform-preview/` by default so the full ZIP and its checksums stay together. Use the full build before preparing a release.

The checks cover shaping, bounds, variation data and source credits. They catch collapsed contours in TrueType and CFF and duplicate on-curve points in hinted TrueType. Packaging checks six revised details, the sign index, the specimen character set and the exact contents of both archives. It rejects the general multilingual build, which has different script coverage.

The archives, checksums, interactive tester and single-file Gilgamesh reader go to `dist/`. To check the packaged tester and regenerate the PDF and PNG from the full release, use Node.js 22, Chromium and WebKit.

```sh
npm install --prefix .build/browser --no-save playwright@1.66.1
.build/browser/node_modules/.bin/playwright install chromium webkit
unzip -oq dist/Sora-Cuneiform.zip -d .build/cuneiform-extracted
CUNEIFORM_EXTRACTED=.build/cuneiform-extracted CHECK_WEBKIT=1 \
  NODE_PATH="$PWD/.build/browser/node_modules" node sources/proof_cuneiform.cjs
python -m pip install pypdf==6.21.4
python sources/check_cuneiform_pdf.py
```

The browser test checks the standalone and extracted testers offline. It verifies keyboard navigation, all six cuneiform menus, both webfont downloads and the license. Chromium also checks the actual font used for each character set. It prints the proof on one landscape US Letter page, using static Sora faces for searchable PDF text. The PDF check verifies the embedded fonts and compares both columns of extracted text with the HTML source. The browser version uses the variable upright font.

## Reproducible font builds

The [cuneiform workflow](../.github/workflows/cuneiform.yml) compiles the same sources independently on Linux and macOS. It extracts the fonts from the Linux release ZIP, requires 52 files and compares the entire directory with the macOS output using `diff -qr`. To repeat the comparison locally, copy the two clean output directories to one machine and run `diff -qr linux-fonts macos-fonts`. Use the same dependency versions and the same `SOURCE_DATE_EPOCH` on both hosts. The build supplies a fixed epoch by default.

Compound signs use dot products on the integer design grid to decide whether a corner projects inside an edge. This keeps floating-point rounding at the endpoints from changing wedge spacing. Fourteen perpendicular joins retain the clearances of the reviewed 2.100 drawings. After overlap removal the compiler orders repeated impressions and the dotted circle consistently, and removes a redundant baseline point from the straight stem of Cyrillic small dje before hinting.

The static WOFF2 writer uses Brotli quality 9. At quality 11, Linux and macOS produced different compressed streams for two faces even though the transformed tables were identical. Quality 9 trades a modest increase in file size for reproducible compression. The variable WOFF2 files retain their original compression.

The [published 2.100 archives](https://github.com/sora-xor/sora-font/releases/tag/cuneiform-v2.100) predate this change. Their variable fonts are unchanged. Static files rebuilt from the updated sources can have different checksums from the original release because contour order affects hinting and CFF compression. The comparison covers the TTF, OTF and WOFF2 files. ZIP container metadata and the browser-generated proof are outside the comparison.
