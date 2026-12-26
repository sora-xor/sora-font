# Building Sora

Use Python 3.12. Work from the repository root and install into a fresh virtual environment.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

## Multilingual release

Use the same Python environment as above. The default build includes the Latin and Cyrillic core, Armenian, Georgian, Hebrew, Arabic with Urdu, Ethiopic for Amharic, Thaana, Bengali, Devanagari, Myanmar, Khmer, Thai, Mongolian with Manchu, Tibetan with Dzongkha, and cuneiform including Ugaritic and Old Persian. The CJK and Egyptian families have separate builds.

```sh
fonts=.build/multilingual
sources/build.sh --output "$fonts"
sources/build.sh --armenian --variable-only --output .build/armenian-reference
python sources/check_armenian.py --fonts "$fonts" --variable-only --reference .build/armenian-reference
sources/build.sh --thaana --output .build/divehi-reference
python sources/check_thaana.py --fonts "$fonts" --reference .build/divehi-reference --extended
python sources/check.py --fonts "$fonts" --amharic --arabic --armenian --bengali --burmese --cuneiform \
  --devanagari --dzongkha --georgian --hebrew --khmer --mongolian --thaana --thai --tibetan --urdu
python sources/check_cyrillic.py --fonts "$fonts"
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
for format in variable ttf otf; do
  fontbakery check-universal --skip-network --full-lists --error-code-on FAIL \
    --loglevel INFO --json ".build/$format.json" "$fonts/$format/"*
done
python sources/check_multilingual_fontbakery.py --fonts "$fonts" --reports .build
python sources/check_multilingual_contours.py --fonts "$fonts"
fontbakery check-profile sources/fontbakery_sora.py --jobs 0 --skip-network --error-code-on WARN \
  --loglevel INFO --json .build/sora-desktop.json \
  "$fonts"/variable/*.ttf "$fonts"/ttf/*.ttf "$fonts"/otf/*.otf
python sources/package_multilingual.py --fonts "$fonts"
python sources/check_multilingual_delivery.py --fonts "$fonts" --report .build/web-sizes.json
(cd dist && shasum -a 256 -c Sora-Multilingual-SHA256SUMS)
```

The 2.102 spacing checks shape Bengali **(মেনু)**, Hebrew **(לָאוֹר֙)**, Burmese **(နေ့)** and Dzongkha **(རྫོང་ཁ)** with their language tags. They test the filled outlines against the surrounding punctuation at every integer variable weight and in both slants. The [lightweight checks](../lightweight/README.md#verification) also compare vertical punctuation in both desktop families with the full OTFs.

The [multilingual workflow](../.github/workflows/multilingual.yml) runs these checks and compares the extracted family with the tested files. Keep the desktop formats separate during validation because they share family and style names.

FontBakery runs the Universal profile offline with its default size limits. The [report verifier](../sources/check_multilingual_fontbakery.py) rejects incomplete runs, errors, failures and unreviewed warnings. Every desktop font must pass the OpenType Sanitizer, TTX round trip, FreeType rasterization, cap centering, glyph name and reachability checks. TrueType fonts must also pass the overlapping segment check, and both variable fonts must pass interpolation. A skipped check cannot satisfy these requirements. The verifier prints the two known advisories.

* Each full desktop font exceeds the 1 MiB web delivery recommendation. The 9 MiB failure threshold still applies. Use the on-demand web package for smaller downloads.
* Static TrueTypes have six Devanagari and three Thai drawings whose contour counts differ from FontBakery’s reference fonts. For example, the visarga includes a headline above two dots and the Thai fongman has a solid centre. The verifier checks the reported counts and character mappings against the actual outlines. A warning about any other glyph or a changed count stops the build. The [outline comparison](../sources/check_multilingual_contours.py) also checks the visible contours at every integer weight in both styles. At 1,000 px per em, each unhinted static drawing must differ from the matching variable instance by less than 2% of its ink.

The additional [Sora desktop profile](../sources/fontbakery_sora.py) runs alongside Universal. It compares each file against the [2.100 multilingual baseline](../sources/sora-desktop-baseline.json) and warns if the same style and format grows by more than 1%. It fails if a required character is lost or if a shape loses a filled region or counter. It checks the nine drawings at every integer variable weight and in every static desktop font. The baseline identifies the reviewed ZIP by SHA-256. Review changes to this baseline against a measured release before accepting them.

For a site that uses only some scripts on each page, extract `dist/Sora-Multilingual-Web.zip` and deploy `sora.css`, `fonts/` and `OFL.txt` together. Its CSS uses `unicode-range` to request variable WOFF2 files as needed. The packager verifies the character maps and compares HarfBuzz shaping against the full family after sanitizing each compressed file. Every individual web subset must be smaller than 1 MiB. The [delivery check](../sources/check_multilingual_delivery.py) runs FontBakery’s default file size check on each compressed download in the ZIP. It also checks CSS ranges against the two desktop character maps and verifies advances and variation axes.

In the on-demand kit, load `sora-marks.css` after `sora.css`. Use `sora-run` on a single-language passage to keep punctuation with its letters for contextual spacing. Use `sora-mark` for examples with dotted circles or explicit joining controls. Set the language on the example or its parent. Both classes reuse the same webfonts as the main stylesheet. The full fonts already contain these rules in a single face.

```html
<link rel="stylesheet" href="sora.css">
<link rel="stylesheet" href="sora-marks.css">
<span class="sora-run" lang="he" dir="rtl">(וַ֚)</span>
<span class="sora-mark" lang="he" dir="rtl">◌ַ</span>
<span class="sora-mark" lang="hi">◌ि</span>
<span class="sora-mark" lang="my">က‌ျ</span>
```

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

For Cyrillic stress, enter a combining acute (U+0301) after the vowel, as in **Ки́їв**, **Украї́на** or **молоко́**. The Cyrillic check covers acute, grave and comma below on all supported Cyrillic letters in every file. It also tests intermediate variable weights, equivalent Unicode spellings and the soft dots of і and ј.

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

See the [native Windows checklist](../TODO.md#native-windows-testing-for-the-full-multilingual-family) for the WPF, Win32 Edit and desktop editor tests. Record the platform, font hashes and visual results for each release.
