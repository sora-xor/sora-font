# Building Sora

Use Python 3.12. Work from the repository root and install into a fresh virtual environment.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

## Multilingual release

The main build [packs both variable TrueTypes](../sources/extensions/variable_packing.py)
after script-specific adjustments. It shares positioning records that fit
within OpenType's offset limits and compresses weight deltas. Before writing
the output it compares every decoded positioning record and every glyph's
variation tuples. The full and on-demand WOFF2s also use the standard
horizontal metrics transform. See [one variable Sora family](Multilingual-Variable.md)
to package the same desktop pair with on-demand webfonts.

Sora Multilingual is the main production release. The default build includes the Latin and Cyrillic core, Armenian, Georgian, Hebrew, Arabic with Urdu, Ethiopic for Amharic, Thaana, Bengali, Devanagari, Myanmar, Khmer, Thai, Mongolian with Manchu, Tibetan with Dzongkha, and cuneiform including Ugaritic and Old Persian. The CJK and Egyptian families have separate builds.

```sh
fonts=.build/multilingual
sources/build.sh --output "$fonts"
sources/build.sh --armenian --variable-only --output .build/armenian-reference
python sources/check_armenian.py --fonts "$fonts" --variable-only --reference .build/armenian-reference --all-weights
sources/build.sh --thaana --output .build/divehi-reference
python sources/check_thaana.py --fonts "$fonts" --reference .build/divehi-reference --extended
python sources/check.py --fonts "$fonts" --amharic --arabic --armenian --bengali --burmese --cuneiform \
  --devanagari --dzongkha --georgian --hebrew --khmer --mongolian --thaana --thai --tibetan --urdu
python sources/check_cyrillic.py --fonts "$fonts"
python sources/check_bengali.py --fonts "$fonts" --sentences --paired-weight
python sources/check_bashkir.py --fonts "$fonts"
python sources/check_webfonts.py --fonts "$fonts"
python sources/check_multilingual_marks.py --fonts "$fonts" --static --dotted-circle
python sources/check_outlines.py --fonts "$fonts"
python sources/check_spacing.py --fonts "$fonts"
python sources/check_multilingual_spacing.py --fonts "$fonts"
python sources/check_armenian.py --fonts "$fonts"
python sources/check_georgian.py --fonts "$fonts"
python sources/check_hebrew.py --fonts "$fonts"
python sources/check_tibetan.py --fonts "$fonts" --extended
python sources/check_khmer.py --fonts "$fonts"
python sources/check_thai.py --fonts "$fonts" --variable-only --extended
python sources/check_burmese.py --fonts "$fonts"
python sources/check_devanagari.py --fonts "$fonts" --variable-only
python sources/check_multilingual_fontbakery.py --fonts "$fonts" --reports .build --record-inputs
for format in variable ttf otf; do
  fontbakery check-universal --skip-network --full-lists --error-code-on FAIL \
    --loglevel INFO --json ".build/$format.json" "$fonts/$format/"*
done
python sources/check_multilingual_fontbakery.py --fonts "$fonts" --reports .build --require-manifest
python sources/check_multilingual_contours.py --fonts "$fonts"
reports=.build/sora-release
python sources/check_multilingual_fontbakery.py --fonts "$fonts" --reports "$reports" --record-inputs
for format in variable ttf otf; do
  fontbakery check-profile sources/fontbakery_sora_release.py --skip-network --full-lists \
    --error-code-on WARN --loglevel INFO --json "$reports/$format.json" "$fonts/$format/"*
done
python sources/check_sora_release.py --fonts "$fonts" --universal .build --release "$reports"
python sources/package.py --fonts "$fonts"
python sources/check_multilingual_delivery.py --fonts "$fonts" --report .build/web-sizes.json
(cd dist && shasum -a 256 -c Sora-Multilingual-SHA256SUMS)
```

The [multilingual workflow](../.github/workflows/multilingual.yml) runs these checks and compares the extracted family with the tested files. Keep the desktop formats separate during validation because they share family and style names.

Record the 52 font hashes before running Universal. Keep `fonts.sha256` with the three JSON reports. To verify an existing run, use `--require-manifest` with the saved reports and the extracted `fonts/` directory. The verifier checks the files, check names, logs and totals, then reruns the size and static TrueType contour checks to compare their full diagnostics.

FontBakery runs the Universal profile offline with its default size limits. The [report verifier](../sources/check_multilingual_fontbakery.py) rejects incomplete runs, errors, failures and unreviewed warnings. Every desktop font must pass the OpenType Sanitizer, TTX round trip, FreeType rasterization, cap centering, glyph name and reachability checks. TrueType fonts must also pass the overlapping segment check, and both variable fonts must pass interpolation. A skipped check cannot satisfy these requirements. The verifier prints the two known advisories.

* Each full desktop font exceeds the 1 MiB web delivery recommendation. The 9 MiB failure threshold still applies. Use the on-demand web package for smaller downloads.
* Static TrueTypes have six Devanagari and three Thai drawings whose contour counts differ from FontBakery’s reference fonts. For example, the visarga includes a headline above two dots and the Thai fongman has a solid centre. The verifier checks the reported counts and character mappings against the actual outlines. A warning about any other glyph or a changed count stops the build. The [outline comparison](../sources/check_multilingual_contours.py) also checks the visible contours at every integer weight in both styles. At 1,000 px per em, each unhinted static drawing must differ from the matching variable instance by less than 2% of its ink.

The [Sora release profile](../sources/fontbakery_sora_release.py) runs separately on the same files. For complete desktop files it uses a 6 MiB warning threshold and the standard 9 MiB failure threshold. It compares static TrueType contours against the Sora designs for the nine reviewed drawings and the standard reference elsewhere. The [desktop checks](../sources/fontbakery_sora.py) also catch growth beyond 1% of the [baseline for each file](../sources/sora-desktop-baseline.json), missing characters and changes to filled regions or counters. They check the nine drawings at every integer variable weight and in every static desktop font. Any warning in the complete Sora profile stops the release.

The [report comparison](../sources/check_sora_release.py) verifies the two input manifests, all 19 script tags and the full repertoire in all 52 files. It requires the same result for every unchanged check, including family checks. Keep both sets of reports when distributing QA results. A clean Sora profile can coexist with size and contour warnings in stock Universal.

For a single webfont per style containing all 19 scripts, run `python sources/package_multilingual_static_web.py --fonts "$fonts"`. The [static web packager](../sources/package_multilingual_static_web.py) converts the 16 main Sora OTFs to WOFF2. It compares every decompressed table with its desktop source, runs OpenType Sanitizer and applies the stock FontBakery file size check to every webfont. Deploy `sora.css`, `fonts/` and `OFL.txt` together from `dist/Sora-Multilingual-Static-Web.zip`. These fonts use the Sora family name and individual weights from 100 to 800.

For a site that uses only some scripts on each page, extract `dist/Sora-Multilingual-Web.zip` and deploy `sora.css`, `fonts/` and `OFL.txt` together. Its CSS uses `unicode-range` to request variable WOFF2 files as needed. The packager verifies the character maps and compares HarfBuzz shaping against the full family after sanitizing each compressed file. Every individual web subset must be smaller than 1 MiB. The [delivery check](../sources/check_multilingual_delivery.py) runs FontBakery’s default file size check on each compressed download in the ZIP. It also checks CSS ranges against the two desktop character maps and verifies advances and variation axes.

Browsers can split punctuation and nearby letters across font files, which prevents kerning between them. In the on-demand kit, load `sora-marks.css` after `sora.css`. For a passage in one language, put `sora-run` on an element that includes the punctuation. For isolated marks and explicit joining controls, use `sora-mark`. Both classes use the language of the element or its parent to select a single script font from the same set of URLs.

```html
<link rel="stylesheet" href="sora.css">
<link rel="stylesheet" href="sora-marks.css">
<span class="sora-run" lang="hi">(मैं यहाँ हूँ)</span>
<span class="sora-run" lang="he" dir="rtl">(וַ֚)</span>
<span class="sora-mark" lang="he" dir="rtl">◌ַ</span>
<span class="sora-mark" lang="hi">◌ि</span>
<span class="sora-mark" lang="my">က‌ျ</span>
```

Run `python sources/package.py` without arguments to package the corrected family in `fonts/`. It calls the [multilingual packager](../sources/package_multilingual.py), which checks Khmer and multilingual spacing in all 52 files before writing the archives. The [lightweight edition](Multilingual-Lightweight.md) offers a separate static build for a 1 MiB limit per file.

For variable fonts under the same limit, build the [nine-script Sora package](Armenian.md#nine-script-sora). It keeps all 99 Armenian characters in the main Sora family and includes static files for each weight. Its desktop fonts must pass the stock Universal profile with zero warnings.

Both `dist/Sora-Multilingual.zip` and `dist/Sora-Multilingual-Variable.zip` contain the upright and italic variable TTF and WOFF2 files, an offline specimen, CSS, the license and checksums. The full ZIP also includes eight static weights in both styles in TTF, OTF and WOFF2. Install one desktop format at a time. For the web, deploy `sora.css` with the matching `fonts/woff2/` paths and keep the license with the fonts.

Run the packaged specimens offline in Chromium to check for fallback fonts, missing resources and broken style selection at desktop and phone widths.

```sh
npm install --no-save --prefix .build/browser playwright@1.66.1
.build/browser/node_modules/.bin/playwright install chromium
export NODE_PATH="$PWD/.build/browser/node_modules"
for edition in Sora-Multilingual Sora-Multilingual-Variable Sora-Multilingual-Web; do
  node sources/check_multilingual_browser.cjs "dist/$edition.zip"
done
node sources/check_multilingual_web_spacing.cjs dist/Sora-Multilingual-Web.zip "$fonts"
```

The main family checks include mixed-script punctuation. Keep the parentheses in an English run for `See (মেনু)`, then compare that result with the same phrase in a single Bengali run. The browser test also exercises Khmer `(រ៉្វា)`, `(រួ)` and `ហឺរីរ៉ូ`. On macOS, run the following command from the repository root with the full ZIP extracted in a clean directory and `fonts` set to its `fonts/` folder. The test compares the position of each vowel relative to its base across punctuation contexts.

```sh
swift sources/check_khmer_macos.swift "$fonts"/variable/*.ttf "$fonts"/ttf/*.ttf "$fonts"/otf/*.otf
```

For Cyrillic stress, enter a combining acute (U+0301) after the vowel, as in **Ки́їв**, **Украї́на** or **молоко́**. The Cyrillic check covers acute, grave and comma below on all supported Cyrillic letters in every file. It also tests intermediate variable weights, equivalent Unicode spellings and the soft dots of і and ј.

### Sora desktop

The standard multilingual packaging command also builds `dist/Sora-Multilingual-Desktop.zip`. Install one format at a time. All 34 files use the **Sora** menu name and include all 4,349 characters across 19 scripts. The desktop package shares names with the original fonts in the combined desktop and web package.

* The 16 static TTFs have new text forms for ः ख छ ख़ १ ॿ ฐ ๏ ๕. These include a two-dot visarga, an open top on १ and loops on the Thai forms. Two tabular digits, the contextual form of ฐ and 19 additional Devanagari forms including ख्र and छ्य follow the same design. These 31 glyphs per style omit the original point hints. The build repacks other glyph programs without changing their instructions.
* The 16 static OTFs keep the original outlines and the names of every encoded character. Some unencoded alternates have shorter internal CFF names. Their mapping through the Adobe Glyph List stays the same.
* The two variable TTFs use compact encodings of the same variation deltas. They cover weights 100 through 800, upright and italic.

The desktop builder compares all glyph advances, character mappings, substitution and positioning data against the source and tests Armenian at every integer variable weight. The stock Universal contour check must pass on every static TTF. All 34 native files still exceed FontBakery’s 1 MiB warning threshold. The reports retain these size warnings. The combined 52-file release keeps the original static TrueType drawings and its separate contour review.

To rebuild only the desktop package from a complete multilingual build and run its checks, use the following commands from the project root.

```sh
fonts=fonts
python sources/build_sora_desktop.py --fonts "$fonts"
(cd dist && shasum -a 256 -c Sora-Multilingual-Desktop-SHA256SUMS)
desktop=$(mktemp -d)
unzip -q dist/Sora-Multilingual-Desktop.zip -d "$desktop"
(cd "$desktop" && shasum -a 256 -c SHA256SUMS)
mkdir -p .build/desktop-reports
for format in variable ttf otf; do
  fontbakery check-universal --skip-network --full-lists --error-code-on FAIL \
    --loglevel INFO --json ".build/desktop-reports/$format.json" "$desktop/fonts/$format/"*
done
python sources/check_sora_desktop.py --fonts "$fonts" --desktop "$desktop" --reports .build/desktop-reports
```

Keep `sizes.json` from the archive with the three JSON reports. It records the before and after byte counts and SHA-256 hashes. To reproduce a published ZIP, point `--fonts` at the `fonts` directory in its extracted combined release. The builder uses the accompanying credits and changelog when available. The [desktop verifier](../sources/check_sora_desktop.py) reruns the size and contour checks against the extracted files, compares every glyph drawing with its source and runs the multilingual shaping tests.

### Safari, Firefox and Windows

Test the release ZIP files from the repository root. The Safari test opens a local tab in the installed macOS application and closes its loopback server when the test finishes. The on-demand check compares glyph order, advances and rendered pixels against the full variable fonts. It records which webfonts the browser requested for English, Ukrainian and Hebrew before loading the remaining files.

```sh
python sources/check_multilingual_safari.py dist/Sora-Multilingual.zip --out .build/safari/full
python sources/check_multilingual_safari.py dist/Sora-Multilingual-Web.zip --out .build/safari/web \
  --compare dist/Sora-Multilingual.zip
```

For Firefox use Selenium 4, a local Firefox installation and geckodriver on the search path. Pass `--firefox` and `--driver` to select specific executables. The script uses a temporary profile, tests the extracted specimen at two window widths and saves its results and screenshots. It checks writing direction, fallback, accent placement and equivalent Unicode spellings.

```sh
python -m pip install 'selenium>=4,<5'
python sources/check_multilingual_firefox.py dist/Sora-Multilingual.zip --out .build/firefox/full
python sources/check_multilingual_firefox.py dist/Sora-Multilingual-Web.zip --out .build/firefox/web
```

See the [native Windows checks](../sources/qa/windows/) for the WPF, Win32 Edit and desktop editor tests. Record the platform, font hashes and visual results for each release.

## Core release

For the separate Latin and Cyrillic edition and its Google Fonts review files, use the same environment and build with `--core`.

```sh
sources/build.sh --core --output .build/core --sources .build/core-masters
python sources/check.py --fonts .build/core
python sources/check_core_latin.py .build/core/variable/*.ttf .build/core/ttf/*.ttf .build/core/otf/*.otf
python sources/check_outlines.py --fonts .build/core
python sources/check_webfonts.py --fonts .build/core
python sources/check_spacing.py --fonts .build/core
fontbakery check-universal --error-code-on WARN --loglevel INFO --skip-network .build/core/variable/*.ttf
python sources/package.py --fonts .build/core --masters .build/core-masters
```

The core release includes Latin, Cyrillic, symbols and financial features. The package command creates the core ZIP, an alternative Office ZIP, a Google Fonts review ZIP, a standalone `Sora-Specimen.html` and SHA-256 checksums in `dist/`. Pass `--output` to the package command to choose a different destination.

## Bashkir package

After building the core above, run the following from the repository root.

```sh
python sources/package_bashkir.py --fonts .build/core
(cd dist && shasum -a 256 -c Sora-Bashkir-SHA256SUMS)
```

The packager checks all 52 files, including desktop and web outlines, Cyrillic punctuation and combining marks, and the proportional and tabular currency signs. Run `python sources/check_bashkir.py --fonts .build/core` to repeat just the Bashkir and currency checks.

Open `dist/Sora-Bashkir.html` offline or extract `dist/Sora-Bashkir.zip`. The ZIP includes a second checksum list, the two-page HTML proof and a stylesheet for self-hosting. Pass `--proof path/to/proof.pdf` to include a reviewed print of this build. To check the extracted files, run `shasum -a 256 -c SHA256SUMS` from the extracted directory.

## Build choices

- To build the compact [Sora Armenian](Armenian.md) edition, run `sources/build.sh --armenian --output .build/hy/compact` followed by `python sources/check_armenian.py --fonts .build/hy/compact`. Use `python sources/package_armenian.py` to package the family, offline tester and CSS. The main specimen uses the multilingual Sora webfonts.

- The default family includes [Devanagari](Devanagari.md). Run `sources/build.sh --devanagari --output .build/devanagari` for the compact family and `python sources/check.py --fonts .build/devanagari --devanagari` to verify the compiled files.

- Use `sources/build.sh --georgian --output .build/ka/release` to build [Sora Georgian](Georgian.md) with Latin and Cyrillic. Run `python sources/check_georgian.py --fonts .build/ka/release` to check spacing, weight changes and lari amounts.

- The default family includes [traditional Mongolian](Mongolian.md). Use `sources/build.sh --mongolian --output .build/sora-mn` to build the core with Mongolian and Manchu, then `python sources/check.py --fonts .build/sora-mn --mongolian`. Mongolian Cyrillic and the tugrik sign also ship in the core.

- The default family includes [Manchu](Manchu.md). Use `sources/build.sh --manchu --output .build/sora-mnc` for the core plus Mongolian script with a single weight axis. Run `python sources/check.py --fonts .build/sora-mnc --manchu` to check the compiled fonts.

- `sources/build.sh --egyptian` builds [Sora Egyptian](Egyptian.md) with 5,067 signs. Follow the [Egyptian release checks](Egyptian.md#drawing-sources-and-build) for the static cover, regional ink tests, SVG typesetter and Core web subsets.

- The default family includes [Arabic](Arabic.md). Use `sources/build.sh --arabic --output .build/arabic-fonts` for the smaller Arabic, Urdu, Latin and Cyrillic build. Run `python sources/check.py --fonts .build/arabic-fonts --arabic` to verify joining, marks, figures and weight variation.

- The default family includes [Divehi](Divehi.md). Run `python sources/check.py --thaana` to verify right-to-left shaping and mark placement. For a smaller build with Thaana and the core scripts, use `sources/build.sh --thaana --output dist/Sora-Divehi`.

- The default family includes [Urdu](Urdu.md). Run `python sources/check.py --urdu` to check shaping, marks, numerals and weight variation. Use `sources/build.sh --urdu --output .build/urdu-fonts` for a smaller build with Urdu, Arabic and the core scripts.

- For the [Amharic edition](Amharic.md), run `sources/build.sh --amharic --output .build/am/fonts`. Use `python sources/check.py --amharic --fonts .build/am/fonts` to check the Ethiopic letters, combining marks and contextual numerals.

- The default family includes [Bengali](Bengali.md). Run `sources/build.sh --bengali --output .build/bengali` for the compact edition and `python sources/check.py --fonts .build/bengali --bengali` to check coverage, shaping and tabular figures.
- The default family includes [Burmese](Burmese.md). Run `python sources/check.py --burmese` to verify coverage and Myanmar shaping. For a smaller build with Burmese and the Latin/Cyrillic core, run `sources/build.sh --burmese --output .build/burmese`.

- The default family includes [Thai](Thai.md). For Thai with just the Latin and Cyrillic core, run `sources/build.sh --thai --output .build/sora-th`. Check the compiled files with `python sources/check.py --thai --fonts .build/sora-th`.

- The default family includes [Khmer](Khmer.md). Run `python sources/check.py --khmer` to check the 146 characters and complex shaping. For the core plus Khmer alone, use `sources/build.sh --khmer --output .build/sora-km`.

- The default family includes [Dzongkha](Dzongkha.md). Use `sources/build.sh --dzongkha --output .build/dz-proof` for a smaller edition with Tibetan, Latin and Cyrillic. Run `python sources/check.py --fonts .build/dz-proof --dzongkha` to verify localized letters, stacks and vowel placement.

- The default build includes [Tibetan](Tibetan.md). Run `python sources/check.py --tibetan` to verify the 211 characters, OpenType stacking, vowel placement and weight variation.

- The default family includes [Hebrew](Hebrew.md). Run `python sources/check.py --hebrew` to verify right-to-left shaping, niqqud and tabular ₪. For just the core and Hebrew, use `sources/build.sh --hebrew --output .build/sora-he`.

- The default `sources/build.sh` builds Sora with [cuneiform](Cuneiform.md). Run `python sources/check.py --cuneiform` to check all 1,638 signs in the compiled family.
- To make the dedicated Latin, Cyrillic and cuneiform release, run `sources/build.sh --cuneiform --output .build/cuneiform-release`. Follow the [packaging and proof instructions](Cuneiform.md#build-and-test) to verify the desktop and web fonts and reproduce the Gilgamesh specimen.

- `sources/build.sh --simplified-chinese` builds [Sora SC](SimplifiedChinese.md) with mainland Hanzi, Pinyin and Sora’s Latin and Cyrillic. Run `python sources/package_chinese.py` to check both styles and formats and create the release ZIP with checksums.

- `sources/build.sh --traditional-chinese` builds [Sora TC and Sora TC Ext](TraditionalChinese.md) with Taiwan and Hong Kong forms. Run `python sources/check_traditional_chinese.py --unihan .build/tc/Unihan.zip fonts/variable/SoraTC*.ttf fonts/woff2/SoraTC*.woff2` to check both families against Unicode 18.

- `sources/build.sh --japanese` builds the separate [Sora JP family](Japanese.md) from Sora’s Latin and Cyrillic core and the Japanese outlines. Run `python sources/package_japanese.py --update-site` to check the desktop and web fonts, refresh the kana chart and create the Sora JP ZIP and checksum. Use `python sources/package_japanese_web.py` for the web package that downloads less common kanji on demand.

- `sources/build.sh --korean` builds [Sora KR](Korean.md) with modern and historical Hangul and Hanja. The first build downloads the pinned Noto Sans CJK KR source to `.build/kr/`. Run `python sources/check_korean.py fonts/variable/SoraKR*.ttf fonts/woff2/SoraKR*.woff2` to check both styles and formats.

- `--variable-only` builds two variable TTFs and their WOFF2 equivalents. Use the same option with `sources/check.py`. When adding characters, use `--output .build/proof` for this step. A variable-only build into `fonts/` checks that all installed static weights have the same character set before replacing any files.
- `--sources PATH` exports the six UFO masters and both designspaces to a dedicated output directory. Regeneration replaces the exported UFOs, so keep edits in the original sources.
- `--serial` builds one style at a time on machines with limited memory.
- Without `--output`, the build updates `fonts/` and the specimen’s two WOFF2s after both styles compile. Use a separate directory for experiments.
- Use `--core` for the release described here. The repository also supports development builds with additional scripts. Keep their sources, notices and QA separate from the core Google Fonts submission.

## Where to edit

`sources/sora.glyphs` and `sources/sora-italic.glyphs` hold the base drawings at 100, 400 and 800. The `extensions/` modules build outlines and layout rules in each master before interpolation. Edit those modules for currency signs, the zero option, Cyrillic and extra accents. The build shares kerning classes and pairs between styles, preserving explicit italic exceptions.

`sources/build.py` compiles the variable fonts, derives overlap-free static TrueType instances, hints them with ttfautohint and compiles the CFF fonts from the cubic sources. `sources/metadata.py` defines legacy and typographic names, STAT values, style links and consistent metrics. Webfonts come from the completed TTFs. The script uses a fixed timestamp by default. Set `SOURCE_DATE_EPOCH` to override it.

## Review

Run `python sources/check_multilingual_spacing.py --fonts "$fonts"` on the multilingual build. The test shapes the upright and italic variable fonts at 29 weights and checks each static face at its own weight. It checks individual letters, cluster edges and punctuation separately so that an intentional join or an attached vowel does not count as a collision. The traditional Mongolian checks also require a single connection at the spine. Use `--quick` for a smaller sample during development.

`python sources/check.py` checks the 52 main release files against the upright variable font’s character set. It shapes ₺ ₽ ₸ ₮ ₴ ₹ ₩ ₿ in both proportional and tabular forms. Each sign needs a distinct, visible drawing, a tabular advance of 676 units and the same spacing with slashed zero enabled. The companion family checks also test these signs. Run `python sources/check_outlines.py --fonts fonts` to inspect the joins and counters across 71 weights in both styles.

Check the specimen at small text sizes and across the full weight range. In particular, compare Regular and Medium in aligned tables, try *AV*, *To*, *ГА* and *То*, toggle tabular figures with slashed zero, and review Cyrillic text with native readers. Test [Windows Office](Office.md) separately.

Core CI checks the variable, TrueType and OpenType families separately. It treats any Universal warning as a failed build. Use `--error-code-on WARN` with `fontbakery check-universal` to reproduce that threshold. CI also verifies the ZIP checksums, compares the extracted fonts with the build and runs the binary tests again on the extracted copies.

The outline tests sample every tenth weight from 100 through 800 in both styles. They check counters, joined strokes, alternate forms, currency signs and soft dots. They also compare the glyphs and positions produced by precomposed letters and their decomposed equivalents. The spacing check shapes individual pairs and full words at 29 weights and checks the outlines for intersections.

For the additional Google Fonts profile install `requirements-googlefonts.txt` and run `python sources/check_googlefonts.py`. The offline profile skips checks that require a live service. The script writes the full report and a separate `web-coverage.md` showing exactly which code points the declared subsets omit. The review archive includes the family article, draft metadata and a submission checklist.

CI also checks outline alignment, language shaping and dot removal in both variable fonts. To repeat this check locally and run the full online review, use the following commands. The full review also runs when you start the workflow manually.

```sh
fontbakery check-googlefonts --error-code-on WARN --loglevel PASS --no-colors \
  -c outline_alignment_miss -c soft_dotted -c googlefonts/glyphsets/shape_languages \
  --ghmarkdown dist/languages.md .build/core/variable/*.ttf
python sources/check_googlefonts.py --online --check-warnings --report dist/live.md
python sources/package_core_web.py --fonts .build/core
```

With `--check-warnings`, the Google Fonts review keeps the full report and fails on any new warning. The three outstanding issues concern the inherited vendor ID, the existing designer profile gap and the specific code points listed in the coverage report. New omissions fail the check even if the total stays the same. The [self-hosted package](CoreWeb.md) includes the complete upright and italic variable webfonts.
