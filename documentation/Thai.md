# Thai · ภาษาไทย

[![Thai and English in Sora with a comparison of related letterforms](../docs/sora-thai.png)](../docs/index.html?lang=th)

Thai is built into **Sora**. Install the main [upright](../fonts/variable/Sora%5Bwght%5D.ttf) and [italic](../fonts/variable/Sora-Italic%5Bwght%5D.ttf) variable fonts, or choose individual weights from [TTF](../fonts/ttf/) or [OTF](../fonts/otf/). Select **Sora** for both Thai and English. No separate Thai font is needed.

The smaller [Thai edition](../output/Sora-Thai/) contains Thai, Latin and Cyrillic. Both editions use the same family name. Install only one edition and desktop format at a time.

Try the [offline specimen](../output/Sora-Thai/Sora-Thai.html) in a browser without installing anything. Type **ปู่ปลูกต้นไม้** or **น้ำค้างยามเช้า** and switch between Thin and ExtraBold. In **ปี** the upper vowel sits to the left of the tall stroke. In **น้ำ** the ring sits below the tone mark. In **ญี่ปุ่น** the first and second syllables use different levels above and below the line.

## Shared forms

Sora’s loopless Thai letters follow the height of the English lowercase letters at each drawing master. The flat tops of บ sit at 520 units in Thin, 534 in Regular and 552 in ExtraBold on a 1,000-unit grid. The italic shares the 9° angle of the Latin and uses the same advances as the upright Thai.

| Latin | Thai | What to compare |
| --- | --- | --- |
| U | บ ป | The same stems and curved base, with a taller right stem on ป |
| w | พ ฟ | Broad flat feet and an extended right diagonal on ฟ |
| n | ก ถ ภ | A deep turn into the right stem, with the Thai notch on the left |
| o | ๐ | The lower Thai zero has the same curved sides and a separate counter |
| B | ฿ | The baht sign uses the bowls of the capital with one vertical bar |

All 87 assigned characters in the [Thai block](https://www.unicode.org/charts/PDF/U0E00.pdf) are included. The font positions above and below vowels, stacks tones, and adjusts the tails of ญ ฐ ฎ ฏ ฤ ฦ before lower marks. It includes joined forms of ฤๅ and ฦๅ with a cursor position between the letters.

## On the web

From the [multilingual package](Building.md#multilingual-release), copy `sora.css`, the two variable fonts in `fonts/woff2/` and `OFL.txt` together. Keep normal letter spacing and allow room for stacked marks on adjacent lines.

```html
<link rel="stylesheet" href="sora.css">
<style>
  :lang(th) { font-family: Sora, sans-serif; line-height: 1.6; }
  .amount { font-variant-numeric: tabular-nums; }
</style>
<p lang="th">ท้องฟ้าสีครามเหนือแม่น้ำ</p>
<p lang="th" class="amount">฿๑๒,๕๐๐.๐๐<br>฿12,500.00</p>
```

Use ordinary Unicode Thai in an application with OpenType shaping. Enter **น้ำ** as น + ้ + ำ. The shaping engine and font handle the order and placement of the marks. Thai digits and ฿ are proportional by default. With `tnum` enabled they match Sora’s tabular Latin digits on a 676-unit advance.

The full Sora webfonts also position isolated marks on a dotted circle, as in **◌ิ** and **◌้**. If you use the smaller, on-demand web package for a Thai lesson, load `sora-marks.css` after `sora.css` and write `<span class="sora-mark" lang="th">◌ิ</span>`. This keeps the circle and its mark in the same font across browsers.

## Sources and verification

The [three drawing masters](../sources/extensions/thai.glyphs) and [layout rules](../sources/extensions/thai.fea) adapt [Noto Sans Thai 2.002](https://github.com/notofonts/thai/tree/9ef4bbfd97e2187b5e526d123c04a0a35b91333d/sources) by the Monotype Design Team. Copyright 2022 The Noto Project Authors, distributed under the [SIL Open Font License 1.1](../OFL.txt). The masters interpolate the original normal-width Light, Regular, SemiBold and Bold UFOs. The [extension](../sources/extensions/thai.py) fits their outlines and anchors to Sora, draws the shared forms from the Latin masters and creates the tabular figures. All required sources are local.

Follow [Building Sora](Building.md) for the Python setup. To verify Thai in the main family, run `python sources/check_thai.py --fonts fonts --extended`. To build and package just the Thai edition, run the following from the repository root.

```sh
sources/build.sh --thai --output .build/sora-th
python sources/check.py --thai --fonts .build/sora-th
python sources/check_thai.py --extended --fonts .build/sora-th
python sources/package_thai.py --fonts .build/sora-th
(cd dist && shasum -a 256 -c Sora-Thai-SHA256SUMS)
```

The [Thai checks](../sources/check_thai.py) measure the height and stem weights of บ against the Latin design, compare alternate spellings of sara am, and check shaped outlines for overlap. The extended run tests 2,576 combinations of letters, vowels and tones per weight. For a quick proof, add `--variable-only` to the first three commands and skip packaging.

## FontBakery and Thai appearance

Use `python sources/check_thai.py --fonts fonts --reference .build/sora-th` to compare the main family with the compact build above. You can also point `--reference` at a saved release. The comparison checks each curve, advance and shaped mark position across 52 files, including named weights and two intermediate weights in both variable styles. Overlap removal can split a straight vertical stroke where it crosses the baseline. The check compares those lines as a single segment when the two endpoints lie on opposite sides of the baseline and all three x coordinates match exactly.

### Stock Universal on the all-in-one family

Run FontBakery directly on the original desktop files. Each invocation returns a nonzero exit status if it finds warnings.

```sh
fontbakery check-universal --skip-network --full-lists --error-code-on WARN \
  'fonts/variable/Sora[wght].ttf' 'fonts/variable/Sora-Italic[wght].ttf'
fontbakery check-universal --skip-network --full-lists --error-code-on WARN fonts/ttf/Sora-*.ttf
fontbakery check-universal --skip-network --full-lists --error-code-on WARN fonts/otf/Sora-*.otf
```

In Sora 2.100 (archive SHA-256 prefix `b66072e6`), all 34 desktop files exceed Universal’s 1 MiB target. The two variable fonts pass `overlapping_path_segments` after the Georgian stroke correction. Each of the 16 static TrueType files also gets one `contour_count` warning covering six Devanagari glyphs and three Thai glyphs.

FontBakery 1.1.0 recommends 1 or 5 contours for ฐ, 4 for ๏ and 1 or 3 for ๕. A trial in Regular split the strokes into 5, 4 and 3 contours respectively. All unhinted images matched, but default FreeType rendering changed ฐ at 62 of 63 sizes tested (8–64, 72, 80, 96, 128, 192 and 256 pixels per em). The released files retain the original Thai contours and hints.

### Additional Sora checks

The [main release profile](../sources/fontbakery_sora_release.py) and [compact Thai profile](../sources/fontbakery_thai.py) use FontBakery Universal with a Sora contour reference. The following drawings have one exact expected count each in static TrueType. Both profiles also measure the filled regions and holes in CFF, TrueType and every integer variable weight.

| Character | Sora contours | What must stay visible |
| --- | ---: | --- |
| ฐ | 2 | A separate lower part that drops away before a lower vowel |
| ๏ | 3 | A ring and a solid central dot |
| ๕ | 2 | A single connected body with one enclosed opening |

The main profile also checks six [reviewed Devanagari forms](Building.md#multilingual-release). For other characters the profiles use FontBakery’s own reference data. The compact edition keeps Universal’s 1 MiB warning. The multilingual desktop profile warns above 6 MiB or when an individual file grows by more than 1% over its [release baseline](../sources/sora-desktop-baseline.json). Both retain the 9 MiB failure threshold.

Run each format separately. These commands test the main family. For the compact build, set `family=.build/sora-th` and `profile=sources/fontbakery_thai.py`.

```sh
family=fonts
profile=sources/fontbakery_sora_release.py
fontbakery check-profile "$profile" --skip-network --error-code-on WARN \
  "$family/variable/Sora[wght].ttf" "$family/variable/Sora-Italic[wght].ttf"
for format in ttf otf; do
  fontbakery check-profile "$profile" --skip-network --error-code-on WARN \
    "$family/$format"/Sora-*."$format"
done
```

The [multilingual audit](../.github/workflows/multilingual.yml) still runs unmodified `check-universal`. Its generic contour recommendations and 1 MiB desktop target remain visible in the stock reports. The [Thai workflow](../.github/workflows/thai.yml) runs the additional release checks and compares both editions.

## Desktop edition for stock Universal

The [desktop packager](../sources/package_sora_universal.py) builds a separate edition with English and all 87 Thai characters in **Sora**. Choose either the two variable TrueType files or the 16 fixed-weight OpenType files under `otf/Sora`. The smaller edition shares its name with the full release, so install only one edition at a time.

The primary family contains 1,789 characters. **Sora Highlands** adds Tibetan and Mongolian. **Sora Scripts** adds Devanagari, Bengali, Myanmar, cuneiform, proto-cuneiform, Ugaritic and Old Persian. Each companion has eight fixed weights in upright and italic. Select the corresponding family when setting those scripts. The three families together cover the original 4,349 characters. Keep the full multilingual edition if your app needs every script in one font.

The packager preserves the Thai drawings and compares their shaped positions against the full release. It uses static CFF OpenType for the fixed weights. FontBakery’s static TrueType contour heuristic does not apply to CFF or variable fonts. The following commands run the stock checks directly on each family and format.

```sh
set -e
out=.build/sora-universal
python sources/package_sora_universal.py --fonts fonts --output "$out"
for dir in variable otf/Sora otf/SoraHighlands otf/SoraScripts; do
  fontbakery check-universal --skip-network --full-lists --error-code-on WARN \
    --json "$out/${dir##*/}.json" "$out/$dir/"*tf
done
```

Choose `Sora-Universal-Primary.zip` for Sora alone or `Sora-Universal.zip` to include the companions. Both archives are created in `.build/sora-universal/`. The original files in `fonts/` stay in place.
