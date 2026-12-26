# Amharic · አማርኛ

[![Sora Amharic and English with Ethiopic numerals, upright and italic](../docs/sora-amharic.png)](../docs/index.html?lang=am)

Try [ሰማያዊ ሰማይ](../docs/index.html?lang=am) in the interactive specimen. The **Amharic syllables** chart shows the seven orders of each consonant. Use the next group for labialized syllables such as ቋ in ቋንቋ.

## Desktop and web

Choose **Sora** for both Amharic and English. Install the [upright](../fonts/variable/Sora%5Bwght%5D.ttf) and [italic](../fonts/variable/Sora-Italic%5Bwght%5D.ttf) variable fonts. If an app needs static fonts, choose one set of [TTFs](../fonts/ttf/) or [OTFs](../fonts/otf/). Each set has eight weights from Thin to ExtraBold with matching italics.

For the web, extract [Sora-Multilingual-Variable.zip](Building.md#multilingual-release) and keep `sora.css`, `fonts/woff2/` and `OFL.txt` together. Both variable webfonts contain all 523 Ethiopic characters. The same family works for a whole bilingual line.

```html
<link rel="stylesheet" href="sora.css">
<p style="font-family: 'Sora', sans-serif">
  <span lang="am">ሰላም፣ ዓለም።</span> · <span lang="en">Hello, world.</span>
</p>
```

For pages that only use a few scripts at a time, `Sora-Multilingual-Web.zip` lets the browser load the writing systems it needs. Keep its entire `fonts/` folder beside `sora.css` and use the same markup above.

If you use that web kit to show a mark on a dotted circle, load `sora-marks.css` after `sora.css`. This keeps the circle and the mark in the same font. Ordinary syllables such as **ሀ፟** and the complete variable webfonts work without the extra stylesheet.

```html
<link rel="stylesheet" href="sora-marks.css">
<span class="sora-mark" lang="am">◌፝ ◌፞ ◌፟</span>
```

The optional [Sora Amharic edition](../output/Sora-Amharic/) contains Ethiopic, Latin and Cyrillic. It has its own family name, **Sora Amharic**, [offline specimen](../output/Sora-Amharic/Sora-Amharic.html) and `sora-amharic.css` stylesheet.

## Typesetting

Enter ordinary Unicode text. Try the traditional wordspace **፡** alongside the full stop **።**. The optional marks U+135D–U+135F sit above each syllable without changing its width. Their height follows the top of the letter, including raised strokes.

In **፻፳፫** (123), the numerals share an upper and lower bar. Keep normal letter spacing for continuous bars. Turn off **Joined numerals** in the specimen or use `font-variant-ligatures: no-contextual` to separate them. Sora’s tabular setting applies to decimal figures such as **12,108.00 ብር**. See the W3C’s [Ethiopic Layout Requirements](https://www.w3.org/TR/elreq/) for examples of both numeral styles.

## Letterforms

Compare **ሀ** with **U**. The two use the same outer and inner bends, refitted to the narrower Ethiopic letter. Turning the curves upside down gives **በ** and the arch in **ሰ**. The differing leg lengths of **ባ** and **ቦ** distinguish the two orders. Small loops such as the one in **ግ** use the outlines of **o**. The dots in **፡** and **።** come from Sora’s **i**.

In the [interactive specimen](../docs/index.html?lang=am#features), switch **Kerning** off and on. Watch the space between **ኢ** and **ት** in **ኢትዮጵያ**, then between **ማ** and **ይ** in **ሰማይ**.

The main body is 650 units high on Sora’s 1,000-unit grid, between its lowercase and capitals. Wider counters leave room for the small loops in heavier weights. The italics follow the Latin 9° angle.

The 523 Ethiopic characters include 358 in the main block, 26 in the Supplement, 79 in Extended, 32 in Extended-A and 28 in Extended-B. The repertoire extends beyond the letters used in Amharic.

## Sources and checks

The [compressed Glyphs file](../sources/extensions/amharic.glyphs.gz) contains [Noto Sans Ethiopic 2.102](https://github.com/notofonts/ethiopic/blob/47adb3385a3f15b0a7d0da0928594135f1ddb160/sources/NotoSansEthiopic.glyphs) by the Monotype Design Team. Copyright 2022 The Noto Project Authors. Distributed under the [SIL Open Font License 1.1](../OFL.txt). The [Sora extension](../sources/extensions/amharic.py) refits the three upright masters, changes the curves and terminals, adjusts spacing and builds the italic, numeral and mark forms. All drawing data is local.

Set up the Python environment as described in [Building Sora](Building.md). The default multilingual build includes Amharic. Run the [Amharic tests](../sources/check_amharic.py) directly on the main Sora family with the following command.

```sh
python sources/check_amharic.py --fonts fonts
```

The tests check all 523 characters, measure stems against the Latin U, test all three marks on each syllable, check kerning and verify both bars across a sequence of numerals. They also check that tabular decimal figures work alongside Ethiopic numerals. Add `--variable-only` for a quick check of the two variable TTFs and their webfonts.

To build the separate Amharic edition, run these commands.

```sh
sources/build.sh --amharic --output .build/am/fonts
python sources/check.py --fonts .build/am/fonts --amharic
for format in variable ttf otf; do
  fontbakery check-universal --skip-network --full-lists --error-code-on WARN \
    --loglevel INFO --json ".build/am/$format.json" ".build/am/fonts/$format/"*
done
python sources/package_amharic.py --fonts .build/am/fonts --publish --update-site
```

Check each desktop format separately. The compact edition should have no Universal warnings. The Amharic checks also inspect static outlines in the webfonts for retraced lines after rounding, including the join in **ሤ** at Medium.

The packager writes `dist/Sora-Amharic.zip` and an offline specimen. The `--update-site` option refreshes the two Amharic webfonts in `docs/fonts/`. The `--publish` option also extracts the package into `output/Sora-Amharic/`. To verify the contents, run `shasum -a 256 -c SHA256SUMS` inside that directory.
