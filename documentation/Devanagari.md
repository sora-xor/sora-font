# Devanagari · देवनागरी

[![Devanagari and English in Sora, from Thin through ExtraBold](../docs/sora-devanagari.png)](../docs/index.html?lang=hi)

Try [Hindi](../docs/index.html?lang=hi), [Marathi](../docs/index.html?lang=mr) or [Nepali](../docs/index.html?lang=ne) in the interactive specimen. The main **Sora** family includes Devanagari in every weight and both styles.

## Setting text

Install the [upright](../fonts/variable/Sora%5Bwght%5D.ttf) and [italic](../fonts/variable/Sora-Italic%5Bwght%5D.ttf) variable fonts and choose **Sora** in your app. For static menus, pick one desktop format from [TrueType](../fonts/ttf/) or [OpenType CFF](../fonts/otf/).

Use Unicode text with normal letter spacing. Tracking can separate the horizontal line above the letters. Set the language on each passage for the localized forms of श and ल in Marathi, and झ, ५ and ८ in Nepali. Compare कि and की, then try शक्ति, क्षेत्र, राष्ट्र and विद्यार्थी to see how the vowel signs fit different consonant groups.

For the web, keep `sora.css`, `fonts/` and `OFL.txt` together after extracting the [multilingual web kit](Building.md#multilingual-release). The browser loads the Indic subset when it encounters Devanagari. A line height of 1.84 follows the main family’s metrics. Allow more space for tall stacks of Vedic accents.

```html
<link rel="stylesheet" href="sora.css">
<style>
  .passage { font-family: "Sora", sans-serif; line-height: 1.84; }
  .amount { font-variant-numeric: tabular-nums; }
</style>
<div class="passage">
  <p lang="hi">नीला आकाश</p>
  <p lang="mr">सूर्याची किरणे</p>
  <p lang="ne">नयाँ क्षितिज</p>
  <p class="amount" lang="hi">₹१,२३४.५०</p>
</div>
```

The complete Sora webfonts handle punctuation and isolated marks directly. With the on-demand kit, load `sora-marks.css` after `sora.css` to keep punctuation in the same font as the surrounding letters. For example, `<span class="sora-run" lang="hi">(मैं यहाँ हूँ)</span>` preserves the space between **हूँ** and the closing parenthesis at heavier weights.

For lessons that show an isolated mark, use `<span class="sora-mark" lang="hi">◌ि</span>` to keep the dotted circle and vowel together in Safari and Firefox. The same class on a Marathi example such as `<span class="sora-mark" lang="mr">र्‍य</span>` also avoids extra font downloads for a joiner shared with other scripts.

For a smaller standalone download, the optional [Sora Devanagari edition](../output/Sora-Devanagari/) combines the same Devanagari drawings with the Latin and Cyrillic core. Its [offline tester](../output/Sora-Devanagari/Sora-Devanagari.html) uses the compact family, which has its own name and line metrics.

## Drawing and layout

The danda **।** follows the stem of **l** at 32, 96 and 182 units in Thin, Regular and ExtraBold. The headline sits at 616 units on Sora’s 1,000-unit grid, above the 534-unit Latin x-height. The italic leans 9° and keeps the upright advances.

The bowls of **क**, **ब**, **व** and **द** pick up the broad shoulders and short straight sides of **o**. The dot of **i** supplies the outline for anusvara and nukta, fitted to their own clearances. The smaller **०** uses the inner and outer curves of **o** scaled independently to keep its counter open. The ten digits are proportional by default. With `tnum` each takes the same 676-unit advance as a Latin tabular figure.

The character set covers U+0900–097F, U+A8E0–A8FF and U+11B00–11B09, plus the Common Indic Number Forms at U+A830–A839 and 41 Vedic signs at U+1CD0–1CF6 and U+1CF8–1CF9. Both `deva` and `dev2` provide [OpenType shaping](https://learn.microsoft.com/en-us/typography/script-development/devanagari) for half forms, conjuncts, reph, rakar and vowel placement.

## Sources and checks

The [three drawing masters](../sources/extensions/devanagari.glyphs.gz) and [layout rules](../sources/extensions/devanagari.fea) adapt [Noto Sans Devanagari 2.007](https://github.com/notofonts/devanagari/tree/7810f785f3e530048852cd14c226e8b3d3b4654f/sources/NotoSansDevanagari.glyphspackage). Copyright 2022 The Noto Project Authors. Distributed under the [SIL Open Font License 1.1](../OFL.txt).

The compressed Glyphs source retains the three normal-width masters, component outlines, anchors and kerning, with shared characters named for Sora. The [extension](../sources/extensions/devanagari.py) reshapes the bowls, dots and Vedic combinations and fits the anchors and spacing. The [figure drawings](../sources/extensions/devanagari_figures.py) include Nepali forms. All inputs are local.

After [setting up Python](Building.md), verify the main Sora fonts directly with `python sources/check_devanagari.py --fonts fonts`. The check exercises shaping in all 52 files, including intermediate weights in the variable fonts.

To build and test the smaller edition, run these commands from the repository root.

```sh
sources/build.sh --devanagari --output .build/devanagari
python sources/check.py --fonts .build/devanagari --devanagari
python sources/check_devanagari.py --fonts .build/devanagari
python sources/package_devanagari.py --fonts .build/devanagari --publish
(cd output/Sora-Devanagari && shasum -a 256 -c SHA256SUMS)
```

The packager creates `dist/Sora-Devanagari.zip`. The `--publish` option also updates the compact edition in `output/Sora-Devanagari/`. The shared specimen always uses the main Sora webfonts. For a quick preview, add `--variable-only` to the build, checks and package commands and omit `--publish`.
