# Sora Hebrew · עברית

[![Hebrew and English at four weights](../docs/sora-hebrew.png)](../docs/index.html?lang=he)

Use the [upright](../fonts/variable/Sora%5Bwght%5D.ttf) and [italic](../fonts/variable/Sora-Italic%5Bwght%5D.ttf) variable fonts or any current static weight of Sora. Hebrew is part of the default family. The Latin and Cyrillic review build (`--core`) is separate.

In the [interactive specimen](../docs/index.html?lang=he), try **שָׁמַיִם**, **שָׁלוֹם עוֹלָם** and **מֶלֶךְ**. Compare the two dots on the right and left of **שׁ שׂ** and the placement of the final vowel inside **ךָ**. Under **Glyphs**, choose **Hebrew** or **Hebrew cantillation**. Isolated marks appear on a dotted circle.

## Text and numbers

Use the appropriate final letters ך ם ן ף ץ at the ends of words. The font preserves the letters you type. For pointed text, enter a base letter followed by its combining marks. Keep Hebrew in reading order and set the paragraph direction in the application. For example, on the web use a right-to-left paragraph and isolate embedded English and numbers.

```html
<p lang="he" dir="rtl">
  מחיר הספר <bdi lang="en">Sora</bdi> הוא <bdi dir="ltr">125.00 ₪</bdi>.
</p>
```

For columns of prices, `font-variant-numeric: tabular-nums` gives ₪ the same advance as a tabular digit. The default width is proportional.

For small interface labels, start with Regular or SemiBold. In Chromium on a 1× display, some points are faint in Thin at 14–16 px. For dense niqqud, try 20–24 px at weight 400–600 with a line height of 1.4.

## Design and coverage

The flat Hebrew roof sits 26 units above Sora’s x-height on a 1,000-unit em. The shoulder on ר rounds into the stem, while ד keeps a square corner and projecting bar. The flags on ו and י echo the Latin i. The lowest curves on ס, ט and ש dip below the baseline to align optically with o. The italics lean 9° and keep the upright advances.

The drawings cover the [Hebrew block in Unicode 18.0](https://www.unicode.org/Public/18.0.0/charts/PDF/U0590.pdf), plus the new shekel sign.

| Characters | Unicode |
| --- | --- |
| Cantillation and masora circle | U+0591–05AF |
| Vowel and consonant points, marks and punctuation | U+05B0–05C9 |
| Alphabet and five final forms | U+05D0–05EA |
| Yod triangle, Yiddish digraphs, geresh and gershayim | U+05EF–05F4 |
| ₪ | U+20AA |

The original master drawings are in [hebrew.py](../sources/extensions/hebrew.py) and [hebrew_accents.py](../sources/extensions/hebrew_accents.py). Compare **קָ** with **קָ֣**. The vowel shifts when a lower accent needs space beside the descending stroke. In **אֲֽ** the meteg sits to the left of the compound vowel. A holam and sin dot remain distinct in **שֹׂ**.

The release checks cover modern Hebrew and representative combinations of biblical accents. For liturgical or scholarly editions, have a specialist proof the actual marked text in the intended layout engine.

## Build and check

With the [build dependencies](Building.md) installed, run these commands from the repository root for the Hebrew, Latin and Cyrillic edition.

```sh
sources/build.sh --hebrew --output .build/hebrew-release
python sources/check.py --fonts .build/hebrew-release --hebrew
python sources/check_hebrew.py --fonts .build/hebrew-release
python sources/package_hebrew.py --fonts .build/hebrew-release --output dist
```

The outline check shapes the installed glyphs, measures intersections between marks and letters, and counts contours at 71 weights in each variable font. For a quick proof, add `--variable-only` to the first three commands and skip packaging.

The complete build produces `Sora-Hebrew.zip` for variable fonts and `Sora-Hebrew-Static.zip` for fixed weights. Both contain webfonts and the license. Open `Sora-Hebrew.html` offline to test your text. Verify the downloads with `cd dist && shasum -a 256 -c Sora-Hebrew-SHA256SUMS`. Install one desktop format at a time because the editions share the Sora family name.
