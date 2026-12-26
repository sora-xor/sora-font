# Georgian in Sora · ქართული

[![Blue sky and ლურჯი ცა in Sora, followed by Thin, Regular, ExtraBold and Italic samples](../docs/sora-georgian.png)](../docs/index.html?lang=ka)

Open [Georgian in the Sora tester](../docs/index.html?lang=ka). In the glyph browser choose **Georgian** to compare the two alphabets. The tester uses the main Sora webfonts.

The [offline outline comparison](../output/Sora-Georgian-Alphabet.html) shows all 33 letters and their capitals in the main Sora variable fonts. Choose any weight and style, select a letter, then zoom in on its strokes. Red marks removed areas and teal marks additions.

## Installation

Install the main [upright](../fonts/variable/Sora%5Bwght%5D.ttf) and [italic](../fonts/variable/Sora-Italic%5Bwght%5D.ttf) variable fonts and choose **Sora** for both Georgian and English. The weight range is 100 through 800. For apps with static font menus, install the Sora styles you need from either [TTF](../fonts/ttf/) or [OTF](../fonts/otf/).

For a website, extract the [multilingual release](Building.md#multilingual-release) and keep `sora.css`, `fonts/woff2/` and `OFL.txt` together. Tabular figures give the lari sign the width of one digit in a price column.

```html
<link rel="stylesheet" href="sora.css">
<style>
  .ticket { font-family: "Sora", sans-serif; line-height: 1.4; }
  .price { font-variant-numeric: tabular-nums; }
</style>
<p class="ticket" lang="ka">თბილისი · ბათუმი <span class="price">35,00 ₾</span></p>
```

The optional [compact edition](../output/Sora-Georgian/) includes only Georgian, Latin and Cyrillic and appears in menus as **Sora Georgian**. Its [offline tester](../output/Sora-Georgian/Sora-Georgian.html) embeds both variable fonts.

## Drawing and coverage

The broad shoulders and short straight sides of **ბ** follow Sora’s **o**. The arch of **ი** rises to the same optical height as the Latin lowercase. The stem of **ს** ends in a flat cut, while the open top of **კ** distinguishes it from the swept stroke of **პ**. The close-set arches in **ლ** use slightly lighter stems to keep the openings clear at ExtraBold.

In **დ** and **ჩ** the arch ends within the adjoining stroke so the inside edge stays smooth. The lower bars of **დ**, **ლ** and **ღ** extend farther left as the strokes get heavier. The [before and after proof](../docs/georgian-refinements.png) shows these details in both cases and styles.

The arch in **თ** starts inside the rounded stroke. The diagonal and hook in **ჟ** share one edge, and the short strokes on **შ** and **წ** end flat. In **Ჭ**, extra space inside the upper loop and above the lower hook keeps the opening clear in heavy text. Compare [ExtraBold](../docs/georgian-alphabet-refinements.png) and [ExtraBold Italic](../docs/georgian-alphabet-refinements-italic.png).

Compare **საქართველო** and **ᲡᲐᲥᲐᲠᲗᲕᲔᲚᲝ**. The descenders in the first word reach below the Latin baseline. In the second, the loops and tails fit between the baseline and cap height. Italics follow Sora’s 9° slant and keep the upright advances.

| Repertoire | Code points |
| --- | --- |
| 33 modern Mkhedruli letters | U+10D0–10F0 |
| 33 corresponding Mtavruli capitals | U+1C90–1CB0 |
| Georgian paragraph separator ჻ | U+10FB |
| Lari sign ₾ with a tabular alternate | U+20BE |

The [Georgian](https://www.unicode.org/charts/PDF/U10A0.pdf) and [Georgian Extended](https://www.unicode.org/charts/PDF/U1C90.pdf) charts also include letters outside this modern Georgian set. Historical alphabets and additional regional letters are outside this edition’s coverage.

## Building and testing

The [multilingual build](Building.md#multilingual-release) and compact edition share the [original Georgian drawings](../sources/extensions/georgian.py). Run the following check from the project root to compare the outlines and advances in all main fonts with the compact edition. It also checks every same-case letter pair and both lari forms.

```sh
python sources/check_georgian.py --fonts fonts --reference output/Sora-Georgian
```

The variable exports recess the hidden stroke ends in **ჟ ფ შ ც წ ჰ** and their capitals. This leaves one visible edge where two strokes meet. The outline check looks for coincident edges before merging overlaps. The static exports already merge the strokes during compilation.

Check the joins and counters of all 66 letters at every integer variable weight from 100 to 800 and in all static exports. This also tests the exposed ends of the bars on **დლღ** and the gap under the bowl of **Ჭ**.

```sh
python sources/check_georgian_joins.py --fonts fonts
```

To rebuild just the compact edition with the [project dependencies](Building.md), run these commands.

```sh
sources/build.sh --georgian --output .build/ka/release
python sources/check.py --fonts .build/ka/release --georgian
python sources/check_georgian.py --fonts .build/ka/release
python sources/check_georgian_joins.py --fonts .build/ka/release
python sources/package_georgian.py --fonts .build/ka/release --publish
```

The package command writes `dist/Sora-Georgian.zip`, the offline specimen and the unpacked files in `output/Sora-Georgian/`.
