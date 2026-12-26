# Khmer · ភាសាខ្មែរ

[![Sora in Khmer and English at four weights with matching tabular figures](../docs/sora-khmer.png)](../docs/index.html?lang=km)

Choose **Sora** for Khmer and English in the same paragraph. The [interactive specimen](../docs/index.html?lang=km) opens on អក្សរខ្មែរ. Try the text below at Regular and ExtraBold, then switch to italic.

> សួស្តី ភ្នំពេញ  
> ខ្ញុំស្រឡាញ់ភាសាខ្មែរ។  
> ១២៣ ៤៥៦ ៛

## Setting text

Use an application with Khmer shaping support. Enter ordinary Unicode text, including coeng (U+17D2) for a subscript consonant. The layout engine and the font work together to reorder vowels, join letterforms and place marks on the correct level. For example, compare ក, ក្រ, កោ and កុំ.

Leave tracking at its normal setting and allow room above and below each line. For the web, start with the [Sora webfont declarations](../README.md#use-on-the-web) and set the language to Khmer.

```html
<p lang="km">មេឃស្រឡះ</p>
```

```css
:lang(km) { font-family: "Sora", sans-serif; line-height: 1.7; letter-spacing: normal; }
.amount { font-variant-numeric: tabular-nums; }
```

The default digits are proportional. The `tnum` feature places each Khmer digit, Latin digit and riel sign on a 676-unit advance for aligned columns.

## Design and coverage

The body of ក is 568 units high on Sora’s 1,000-unit grid, slightly above the Latin x-height. The arches of ក, គ and ឝ follow the curve of Sora’s U, including in their subscript and vowel forms. Khmer zero ០ borrows the curves of the lowercase o, with its own counter and overshoot. The italic follows Sora’s 9° angle. The advance widths stay the same in both styles.

The default family covers all 114 assigned characters in [Khmer](https://www.unicode.org/charts/PDF/U1780.pdf) and 32 in [Khmer Symbols](https://www.unicode.org/charts/PDF/U19E0.pdf). This includes the ten numeric symbols at U+17F0–17F9 and the lunar calendar symbols at U+19E0–19FF. Subscripts, joined vowels and contextual alternates are additional unencoded glyphs.

## Sources and checks

The [three upright drawing masters](../sources/extensions/khmer.glyphs) and [OpenType layout](../sources/extensions/khmer.fea) are adapted from [Noto Sans Khmer 2.004](https://github.com/notofonts/khmer/blob/a44f559c7f4bc7e458f1cc3a095d9d03e152b4f0/sources/NotoSansKhmer.glyphs), designed by Danh Hong and the Monotype Design Team. Copyright 2022 The Noto Project Authors. Distributed under the [SIL Open Font License 1.1](../OFL.txt).

The [letter refinements](../sources/extensions/khmer_letters.py) reshape the arches. The [Khmer extension](../sources/extensions/khmer.py) fits the drawings, anchors and placement adjustments to Sora, adds tabular digits and reuses Sora’s riel and dotted circle. All source data is local.

Follow [Building Sora](Building.md) to set up Python. The default build includes Khmer. For a smaller build with the Latin and Cyrillic core plus Khmer, use a separate output directory.

```sh
sources/build.sh --khmer --output .build/sora-km
python sources/check.py --fonts .build/sora-km --khmer
python sources/check_khmer.py --fonts .build/sora-km
python sources/package_khmer.py --fonts .build/sora-km --site-fonts docs/fonts
```

The packaging command creates `dist/Sora-Khmer.zip` and an offline tester in `dist/Sora-Khmer.html`. The optional `--site-fonts docs/fonts` also updates the upright and italic WOFF2 downloads for the Khmer specimen. Run `shasum -a 256 -c SHA256SUMS` inside the extracted folder to check the contents. All editions use the family name Sora. Install one desktop edition and format at a time.

The [Khmer checks](../sources/check_khmer.py) measure vowel joins and intersections between positioned glyphs in the compiled fonts. They cover all 1,225 pairs of consonants and subscripts at the three drawing masters. Each variable file is also checked at 71 weights. For a quick proof, add `--variable-only` to the first three commands and skip packaging.

For the [multilingual build](Building.md), run `python sources/check_khmer.py --fonts .build/multilingual` against the full family. Both packagers also check the compiled glyphs before writing an archive. They check the three masters in each variable font and every static weight, including the WOFF2 files.

On macOS, also check that Core Text keeps the high vowels in place when it adds space next to punctuation. Use the directory of the edition under review.

```sh
fonts=.build/multilingual
swift sources/check_khmer_macos.swift "$fonts"/variable/*.ttf "$fonts"/ttf/*.ttf "$fonts"/otf/*.otf
```

## Reviewing an application

Try these strings at your actual display and print sizes. Compare upright and italic, especially at Thin and ExtraBold.

| Text | What to inspect |
| --- | --- |
| ខា ចា ញា ទា នា ហា | The vowel strokes join the consonants without a hairline gap. |
| ទ្រួសត្រាយ ទ្រូ ខ្រួ | The vowel clears the curve of the subscript. |
| សេរីនៃ វិរិយៈ | Adjacent vowel signs remain distinct. |
| រ្មឿ រ្ភឿ រ្មៀ រ្ភៀ | The right half of each split vowel clears the subscript, especially in ExtraBold. |
| (សេរី) (រី) | The high vowel clears the closing parenthesis even if the application shapes the punctuation separately. |
| ខ្ញុំ ញ៊ាំ | All three levels of the cluster are visible. |
| ០១២៣៤៥៦៧៨៩៛ | Digits and the riel sign align when tabular figures are enabled. |

The font follows the [Khmer shaping model](https://learn.microsoft.com/en-us/typography/script-development/khmer). Vowel joins use the contextual ligature step that [HarfBuzz enables for Khmer](https://github.com/harfbuzz/harfbuzz/blob/main/src/hb-ot-shaper-khmer.cc). The standard Latin ligature switch can be turned off independently.
