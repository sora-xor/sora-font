# Sora Tibetan · བོད་ཡིག

[![Tibetan and English in Sora](../docs/sora-tibetan.png)](../docs/index.html?lang=bo)

Open the [Tibetan specimen](../docs/index.html?lang=bo) to edit a line of Tibetan or compare it with English. The **Tibetan** glyph grid shows each combining sign on a letter. Select a cell to inspect its Unicode value or try the whole combination in the editor.

The Sora variable fonts and the Tibetan edition contain all 211 assigned characters in the [Tibetan block](https://www.unicode.org/charts/PDF/U0F00.pdf), including subjoined letters, vowels, punctuation, numerals and symbols. The separate Latin and Cyrillic review build uses a smaller character set.

For desktop use, install one set of 16 styles from `ttf/` or `otf/` in `Sora-Tibetan.zip`. For continuous weight control, install the two TrueType files from `Sora-Tibetan-Variable.zip` instead. The Tibetan and multilingual editions share the family name Sora. Install one edition and one format at a time.

## Standalone variable TrueType files

`dist/Sora-Tibetan-TTF/` contains the directly installable upright and italic files. Each has the full 100–800 weight range. Install this pair on its own to avoid conflicts with other editions of Sora.

| TrueType file | Size | Reduction from the original release |
| --- | ---: | ---: |
| `Sora[wght].ttf` | 1,861,696 bytes | 61,864 bytes |
| `Sora-Italic[wght].ttf` | 1,908,956 bytes | 64,784 bytes |

Both files remain above 1,000,000 bytes. The build reorders whole contours to shorten the distances encoded between them. It omits weight adjustments only when TrueType can recover them exactly without adding fractional interpolation. It also groups matching substitutions and kerning pairs, and shares mark positions while retaining the local Dzongkha exceptions. The build checks the original drawings, variable spacing, mark positions and line metrics, including the space for deep stacks.

### Shared component proof

The separate `dist/Sora-Tibetan-Component-Proof/` pair stores identical runs of contours once. The upright TTF is 1,613,408 bytes and the italic is 1,644,276 bytes. It preserves all 1,075 stacks and all original point coordinates and weight adjustments. Core Text rounds the positions of points inside components at intermediate weights, and Chromium renders some edges differently. Use the standalone pair above for a pixel match with the reference release.

To reproduce the comparison, run `python sources/ttf_tibetan.py --fonts .build/sora-tibetan --component-proof`. The proof and standalone fonts have the same family name. Install only one pair at a time.

## Compact variable fonts

The two variable fonts in `Sora-Tibetan-Compact.zip` each fit under 1,000,000 bytes. Both include the continuous 100–800 weight range, all 1,075 named Tibetan stacks and the localized Dzongkha forms.

| Style | WOFF2 for web and Mac activation | Desktop download | Extracted TrueType |
| --- | ---: | ---: | ---: |
| Upright | 737,000 bytes | 745,072 bytes | 1,905,708 bytes |
| Italic | 785,828 bytes | 809,156 bytes | 1,955,888 bytes |

**macOS** — Extract the compact ZIP and double-click `Sora Tibetan.command` with the two WOFF2 files beside it. The command uses Core Text to activate the fonts for the current login. Reopen your app and select Sora. Leave the folder in place while the fonts are active. Run the command again to deactivate them, or log out. Use only one edition of Sora at a time.

**Permanent desktop installation** — Extract `Sora-Tibetan-Upright.tar.xz` and `Sora-Tibetan-Italic.tar.xz` and install their TTF files. Each separate download is below 1 MB. The extracted fonts still exceed FontBakery’s 1 MiB recommendation.

**Web** — Use the two compact WOFF2 files directly. They can replace the files of the same name in the main package’s `woff2/` directory when using the supplied stylesheet.

The compact edition groups matching contextual substitution rules. Its decompressed outline, variation, spacing, positioning and line metric tables are byte-identical to the full release. The original desktop and web packages remain available.

## Reading and setting text

Use a text engine with OpenType shaping. Enter the base and subjoined consonants in order, followed by the vowel. For example, ས + ྒ + ྲ + ུ forms སྒྲུ. The font uses a dedicated drawing for this stack. It positions other combinations with anchors above or below the base.

On the web, keep `sora-tibetan.css` next to the `woff2/` directory. The stylesheet loads the two variable fonts, keeps letter spacing at its default and uses a line height of 3.1 for mixed tall and deep signs. Set the language to `bo` for Tibetan or `dz` for Dzongkha.

```html
<link rel="stylesheet" href="sora-tibetan.css">
<p lang="bo">ནམ་མཁའ་སྔོན་པོ།</p>
```

Use Regular as a starting point for small text. Thin is better suited to large headings. The Tibetan edition reserves space for long lower vowels, marks above vowels and lotus seats. Its desktop line metrics are 2,180 units above the baseline and 1,640 below, on a 1,000-unit grid. This also increases automatic line spacing in mixed English text. The more compact Dzongkha and multilingual editions have different line metrics.

For web controls using the supplied stylesheet, reserve 1.42 em above the first baseline and 1.68 em below the last one. Let the control grow with the text. Explicit heights, tight leading or clipping by the host app can still cut off ink. Test the first and last lines with ཚཻྂ, གྲྱཱུ, ཨོཾ࿆ and ཏྲྱཱུ࿆ྃ. OpenType positioning puts the lotus seat under the lowest consonant or lower vowel even when a nasal sign follows above.

## Design

The headline sits at 615 on Sora’s 1,000-unit grid, above the Latin x-height and below the capitals. Compare the flat cuts on ཀ and ག with the ends of a Latin H. The stroke weights of stems and crossbars change independently so the counters stay open in dense stacks. The italic leans 9° and keeps the upright advances.

The new decimal figures ༠༡༢༣༤༥༦༧༨༩ preserve the high, compact zero. Each figure occupies 676 units, the same width as a Latin tabular digit. The short tsheg ་ and longer shad ། use the same flat tops as the letters.

## Sources and checks

The letterforms, conjuncts, anchors and layout rules start from [Noto Serif Tibetan 2.103](https://github.com/notofonts/tibetan/blob/35b3d81c806d63ff2363b2f443d1cfb109f2055d/sources/NotoSerifTibetan.glyphs) by the Monotype Design Team. Copyright 2022 The Noto Project Authors, licensed under the [SIL Open Font License 1.1](../OFL.txt). The [compressed Glyphs source](../sources/extensions/tibetan.glyphs.gz) is included for offline builds. Its uncompressed SHA-256 is `7e30972f3ccb66a7f6a13ed14b73f6d054dd0be80b3df9c79d0215d2a66990eb`.

[The Tibetan extension](../sources/extensions/tibetan.py) adapts the source to Sora’s three masters, adjusts the terminals, draws punctuation and moves the anchors with the outlines. [The decimal figures](../sources/extensions/tibetan_figures.py) are original cubic drawings. The same script layout supports Dzongkha with separate language-specific forms.

## Building the Tibetan edition

Use the [build environment](Building.md) and run the following commands from the repository root.

```sh
sources/build.sh --tibetan --output .build/sora-tibetan
python sources/check.py --fonts .build/sora-tibetan --tibetan --dzongkha
python sources/check_tibetan.py --fonts .build/sora-tibetan --deep
python sources/package_tibetan.py --fonts .build/sora-tibetan --include-otf
python sources/compact_tibetan.py --fonts .build/sora-tibetan
python sources/ttf_tibetan.py --fonts .build/sora-tibetan
```

The packager checks all 52 files, writes the two ZIPs and saves the offline tester as `dist/Sora-Tibetan.html`. Extract each ZIP and run `shasum -a 256 -c SHA256SUMS` inside its folder. To build a variable proof only, use `--variable-only` on the build and check commands and replace `--include-otf` with `--variable-only` on the packaging command. Specify a separate output folder for proofs.

The [compact build](../sources/compact_tibetan.py) writes a separate folder, ZIP and two desktop downloads. It enforces a strict 1,000,000-byte ceiling on each WOFF2 and each desktop download. It verifies the full substitution inventory, compares glyph choices and positions against the original at ten weights and runs the deep-stack checks before publishing. The TrueType payload in each desktop download comes from the corresponding verified WOFF2.

The [standalone TrueType build](../sources/ttf_tibetan.py) reads the original variable pair directly. It writes both optimized TTF files, the license and a checksum manifest to `dist/Sora-Tibetan-TTF/`. Run `shasum -a 256 -c SHA256SUMS` in that folder to verify the three files.

The extended check shapes 1,075 named sequences and sets each before ་, ༌, ། and ༎ to check that the ink clears the punctuation. It also checks contextual forms and attaches ི, ེ, ོ and ུ to 556 letters and consonant stacks.

The `--deep` check includes those tests and measures 4,010 combinations per language against both typographic and Windows bounds after positioning. It tests the eight named weights and two intermediate weights on variable files. The [release workflow](../.github/workflows/tibetan.yml) compares the extracted fonts with the build and saves FontBakery reports.
