# Divehi · ދިވެހިބަސް

[![Divehi and English in Sora, with all eleven marks on thaa](../docs/sora-divehi.png)](../docs/index.html?lang=dv)

Open the [Divehi specimen](../docs/index.html?lang=dv) to type, switch to italic or compare weights. Choose **Thaana (Divehi)** under **Glyphs** to see the letters and marks. Each mark appears on haa so you can see where it attaches.

## Installation

The [main multilingual Sora family](Building.md#multilingual-release) includes the same Thaana drawings, widths and vowel positions as the compact edition. Use the main family to set Divehi alongside other scripts. The [online specimen](../docs/index.html?lang=dv) uses its variable webfonts.

The [compact edition](../output/Sora-Divehi/) contains Thaana, Latin, Cyrillic, figures and punctuation. Open the [offline tester](../output/Sora-Divehi/Sora-Divehi.html) to try it before installing. Both this edition and the multilingual family appear as **Sora** in desktop menus. Choose one edition and one desktop format to avoid duplicate styles.

For variable weight support, install the two files in `variable/`. For fixed styles, install your preferred weights from either `ttf/` or `otf/`.

## Reading and typing

Enter the consonant first, then its vowel or sukun. Sora positions the mark above or below the letter without changing the word’s width. Compare **ތަ ތާ** with **ތި ތީ** and **ތް**. On the web, set the direction on the passage and give embedded English its own direction.

For the web, keep [sora-divehi.css](../output/Sora-Divehi/sora-divehi.css) next to the `woff2/` directory. The stylesheet uses normal tracking and a line height of 1.5. This leaves space for the lowest vowel on one line and the highest on the next, especially in ExtraBold. Use the class on the paragraph so that line spacing applies to the whole line.

```html
<link rel="stylesheet" href="sora-divehi.css">
<p class="sora-divehi" lang="dv" dir="rtl">
  މާލެ · <bdi lang="en" dir="ltr">Malé</bdi>
</p>
```

The [Unicode Thaana chart](https://www.unicode.org/charts/PDF/U0780.pdf) and [Divehi exemplars](https://github.com/unicode-org/cldr/blob/main/common/main/dv.xml) cover the 39 letters, including the dotted extensions and historical naa, ten vowel signs and sukun. Sora includes all 50 characters from U+0780 through U+07B1. The figures and punctuation follow [Unicode’s description of Thaana](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-13/).

For teaching examples that will travel between apps, put the mark on haa, as in **ހަ ހި ހް**. In the Windows DirectWrite test, the engine supplied a dotted circle for an isolated vowel. Typing a circle before it produced two circles.

For a dotted example on the web, load `sora-marks.css` after `sora.css` if your multilingual kit includes it. Use `<span class="sora-mark" lang="dv" dir="rtl">◌ި</span>` to keep the circle and vowel in the same font file when the browser loads separate scripts on demand. The full Sora webfont already contains both.

## Drawing the letters

Compare the two open spaces inside **ބ** with the bowl of **o**, the clipped point on **ކ** with **v**, and the dot of **ޚ** with the dot of **i**. The rising strokes keep their natural angle. The heavier masters give the loops extra width. The italic adds Sora’s 9° slant to both the letters and their mark anchors.

The [original Thaana drawings](../sources/extensions/thaana.py) use the Thin, Regular and ExtraBold masters. The build interpolates the outlines, spacing and OpenType mark positions. It shares [Arabic-Indic figures and punctuation](../sources/extensions/arabic_figures.py) with the Arabic extension.

The [enlarged proof](../docs/sora-divehi-details.png) shows how the strokes taper into the loops of thaa, vaavu and naa. The taper keeps the join smooth on both sides of the stroke at display sizes.

## Platform checks

The [multilingual test report](../output/Sora-Divehi-Platforms/README.md) includes Android and native Windows proofs. At 12 px, Thin is faint even when each vowel is present. Start with Regular for small body text.

For Windows, follow the [DirectWrite and Win32 EDIT instructions](../sources/qa/thaana/windows/README.md). Check that the lower vowels on **ތި ތީ ހި** are complete. In a Win32 text field, measure the selected font with `GetTextMetricsW` and allow its full `tmHeight` plus padding. At 42 px, a fixed 88 px control cut off the bottoms of these vowels. The [measured control](../output/Sora-Divehi-Platforms/Windows/EDIT.png) preserved them in Regular, Italic, Bold and Bold Italic. Recheck after a font or DPI change.

For Android, use the project Python environment, JDK 17 and a running Android 16 emulator. Set `ANDROID_HOME` to an SDK with platform-tools, platform 36 and build-tools 36.0.0. Replace the example serial with the one shown by `adb devices`.

```sh
python sources/check_thaana_android.py --serial emulator-5554 --fonts fonts --output .build/divehi-android
```

The [Android probe](../sources/test_divehi_android/DivehiProbe.java) uses a temporary directory on the emulator. It checks the font behind each glyph, compares all eleven marks with each other and with the unmarked base at 12, 16 and 24 px, and saves a proof. It also checks reading order and line spacing in two-line paragraphs with English and digits. The [driver](../sources/check_thaana_android.py) compares positions and widths with HarfBuzz. Keep `SHA256SUMS`, `positions.tsv` and `proof.png` together. Add `--variable-only` to check just the two variable TTFs.

## Build and check

The [production review](../output/Sora-Divehi-Review.md) lists the fixes, test results and remaining platform checks for the compact 2.100 release.

The default Sora build includes Divehi. For a smaller family with the Latin and Cyrillic core, Thaana, figures and punctuation, install the [build dependencies](Building.md) and run these commands from the repository root.

```sh
sources/build.sh --thaana --output dist/Sora-Divehi
python sources/check.py --fonts dist/Sora-Divehi --thaana
python sources/check_thaana.py --fonts dist/Sora-Divehi --extended
python sources/check_spacing.py --fonts dist/Sora-Divehi
python sources/package_divehi.py
```

The last command validates the files and creates `dist/Sora-Divehi.zip`, `dist/Sora-Divehi.html` and `dist/Sora-Divehi-SHA256SUMS`. For a quick proof, run the first three commands with `--variable-only` added to each.

The [Thaana checks](../sources/check_thaana.py) verify right-to-left order, open counters, detached dots, tabular figures and all 429 combinations of letters with marks. The extended check covers all 701 integer weights in each variable TTF. It tests adjacent syllables for collisions at every tenth weight, at weight 445 and in every fixed style. The [release workflow](../.github/workflows/divehi.yml) also compares the archived binaries with the build and runs FontBakery on the desktop fonts.

The [multilingual workflow](../.github/workflows/multilingual.yml) compares the two editions across all 52 files. To repeat that comparison locally after building both editions, run

```sh
python sources/check_thaana.py --fonts fonts --reference dist/Sora-Divehi --extended
```

The comparison uses Unicode characters because the two editions assign different glyph IDs. It checks the outlines and advances of the alphabet, dotted circle, Arabic-Indic digits and punctuation. It also compares shaped offsets for each letter and mark, including the raised vowels on italic faafu, paviyani and qaafu. The multilingual family retains its own line spacing to accommodate taller scripts.
