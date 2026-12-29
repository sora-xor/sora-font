# Sora 2.202

[Download](https://github.com/sora-xor/sora-font/releases/tag/v2.202) · [Test results](../output/Sora-2.202-QA/README.md) · [Changelog](../FONTLOG.txt)

Sora 2.202 covers **5,756 Unicode characters** across 29 script tags in eight weights and matching italics. Sora 2.100 covered 4,349 characters in 19. Versions 2.200 and 2.201 were internal builds and were not published.

## New since 2.100

| Area | Added |
| --- | --- |
| Ten scripts | Greek, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam, Sinhala and Lao, with conjuncts, reordering and mark positioning |
| Vietnamese and Azerbaijani | All stacked tone marks, horn and hook vowels, Əə and language-specific dotted i |
| West African Latin | The complete Google Fonts PriAfrican set, including Ɓɓ Ɔɔ Ɗɗ Ɛɛ Ƙƙ Ɲɲ Ƴƴ Ṣṣ, the Yoruba line below and Ǐ ǐ Ǒ ǒ Ɵ ɵ |
| Arabic script | Persian ezafe, and letters, marks and joining forms for Sorani Kurdish, Uyghur, Pashto and Sindhi |
| Small capitals | 197 small capitals for 398 Latin letters, through `smcp` and `c2sc` |
| Symbols and figures | Arrows, status and math signs, more currency signs, hyphens, fractions, all superscript and subscript digits, and tabular figures for the new scripts |
| Spacing | The Burmese lower dot no longer changes the width of န့ and န့် at a line, style or script break |

The [Latin](../sources/extensions/latin_more.py), [Arabic](../sources/extensions/arabic_more.py) and [symbol](../sources/extensions/everyday.py) additions are drawn in Sora's own masters. The [ten scripts](../sources/extensions/script_sources.py) adapt SIL OFL Noto Sans sources pinned to [google/fonts revision d50d12f](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl). The build checks the SHA-256 of each input.

## Packages

Choose one edition and one format. Remove older copies of Sora first, because all editions share the same menu name.

| Archive | Contents |
| --- | --- |
| [Sora-2.202-Variable.zip](https://github.com/sora-xor/sora-font/releases/download/v2.202/Sora-2.202-Variable.zip) | Upright and italic variable TTFs for weights 100–800, two complete WOFF2s, CSS and an offline specimen. Start here for desktop use. |
| [Sora-2.202-Web.zip](https://github.com/sora-xor/sora-font/releases/download/v2.202/Sora-2.202-Web.zip) | WOFF2 files that load only the scripts on a page, with CSS and a specimen |
| [Sora-2.202-Cuneiform.zip](https://github.com/sora-xor/sora-font/releases/download/v2.202/Sora-2.202-Cuneiform.zip) | A smaller Latin and Cuneiform edition |
| [Sora-2.202.zip](https://github.com/sora-xor/sora-font/releases/download/v2.202/Sora-2.202.zip) | Everything above, 16 static TTFs, 16 static OTFs, and the separate Sora JP and Sora KR families |

Keep each stylesheet beside its fonts folder and keep the license with the fonts. See the [archive checksums](Coverage-2.202-SHA256SUMS), [coverage report](Coverage-2.202.json) and [web report](Coverage-2.202-Web.json). The [fonts](../fonts/) folder in this repository still holds the 2.100 files.

```html
<link rel="stylesheet" href="Web/sora.css">
<style>
  body { font-family: Sora, sans-serif; }
  .names { font-variant-caps: small-caps; }
</style>
<p lang="vi">Tiếng Việt</p>
<p lang="ckb" dir="rtl">سڵاو ڕۆژ باش</p>
<p lang="ta" class="names">தமிழ் வணக்கம் Sora</p>
```

Set the language of each passage so that local letterforms and spacing apply.

## Build and verify

Run from the repository root with Python 3.12. The first build downloads and caches the pinned source fonts.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-coverage.txt
export SOURCE_DATE_EPOCH=1798243200
sources/build.sh --coverage
python sources/package_coverage.py --copy-to output/Sora-2.202
(cd dist && shasum -a 256 -c ../documentation/Coverage-2.202-SHA256SUMS)
```

The following checks need only the finished build.

```sh
kit=dist/Sora-2.202
python sources/check_coverage.py
python sources/check_coverage_metrics.py
python sources/check_static_overlaps.py
python sources/check_reader_languages.py
python sources/check_mixed_signs.py --skip-core-text
python sources/check_multilingual_marks.py --fonts "$kit/fonts" --static --dotted-circle
python sources/check_small_caps.py --fonts "$kit/fonts"
python sources/check_burmese.py --fonts "$kit/fonts" --split-runs --neighbours
python sources/check_main_correctness.py --fonts "$kit/fonts" --require-language-sets
python sources/check_outlines.py --fonts "$kit/fonts"
python sources/check_multilingual_contours.py --fonts "$kit/fonts"
python sources/check.py --fonts "$kit/Cuneiform/fonts" --cuneiform
python sources/check_japanese.py "$kit"/fonts/variable/SoraJP*.ttf "$kit"/fonts/woff2/SoraJP*.woff2
python sources/check_korean.py "$kit"/fonts/variable/SoraKR*.ttf "$kit"/fonts/woff2/SoraKR*.woff2
```

On macOS, omit `--skip-core-text` and run `swift sources/check_coverage_macos.swift`. The [Windows guide](../sources/qa/coverage_windows/README.md) covers DirectWrite. `check_coverage_revision.py`, `check_coverage_preservation.py` and `check_optional_layout.py` compare this release with the internal builds, which are not in the repository. Their [reports](../output/Sora-2.202-QA/README.md) are.
