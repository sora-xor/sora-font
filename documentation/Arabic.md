# Arabic in Sora · العربية

The main Sora family includes Arabic in all eight weights and their italics. Install the [upright](../fonts/variable/Sora%5Bwght%5D.ttf) and [italic](../fonts/variable/Sora-Italic%5Bwght%5D.ttf) variable fonts, or choose individual weights from the [static TTFs](../fonts/ttf/) or [OTFs](../fonts/otf/). The [webfonts](../fonts/woff2/) include both variable and static versions.

For a smaller download, choose [Arabic](../output/Sora-Arabic/) or [Arabic and Thaana](../output/Sora-Arabic-Thaana/). Both include Latin, Cyrillic and Urdu. The second adds all 50 Thaana characters for Divehi. All editions share the Sora family name, so install one edition at a time. Try the [combined offline tester](../output/Sora-Arabic-Thaana/Sora-Arabic-Thaana.html) without installing the fonts.

In the [Arabic specimen](../docs/index.html?lang=ar), edit **سماء صافية** or advance to **أَهْلًا وَسَهْلًا** to see the marks. Choose **Glyphs → Arabic** for individual letters, marks, punctuation and figures.

[![Sora in Arabic and English at text and display sizes](../docs/sora-arabic.png)](../docs/index.html?lang=ar)

## Reading and typing

Type Arabic in normal reading order. The font supplies the initial, medial and final forms, including the different shapes of **ه** in **هو**, **نهر** and **وجه**. Leave letter spacing at its default so the joining strokes meet. For the web, set the language and direction on the passage.

```html
<p lang="ar" dir="rtl">السَّلَامُ عَلَيْكُمْ</p>
<p lang="ar" dir="rtl">السعر ١٬٢٣٤٫٥٠</p>
```

For vocalized text, start with a line height of 1.9 and keep the text box flexible. In ExtraBold, the mark under **يٍ** reaches 0.599 em below the baseline. For unusually dense stacks, such as **أُّ** above **يٍ** on consecutive lines, allow 2.2 and check your text at its final size.

The [compact web stylesheet](../output/Sora-Arabic/sora-arabic.css) loads both variable styles. Keep the `woff2/` directory beside it and include `OFL.txt` when you redistribute the fonts.

```html
<link rel="stylesheet" href="sora-arabic.css">
<p class="sora-arabic" lang="ar" dir="rtl">صَبَاحُ الْخَيْرِ</p>
```

- **Letters.** The modern Arabic alphabet includes hamza forms, ta marbuta, alef maqsura and alef wasla. Tatweel (ـ) extends a join. The required lam–alef forms **لا لأ لإ لآ** work with intervening vowel marks even when standard ligatures are off.
- **Marks.** Harakat, tanwin, shadda, sukun, madda, hamza above and below, and superscript alef use anchors on letters, ligatures and other marks. Coverage focuses on everyday Arabic. It does not include the full set of Qur’anic annotation signs.
- **Figures.** Type **٠١٢٣٤٥٦٧٨٩** for Arabic-Indic figures. For aligned amounts, enable tabular figures (`tnum` or `font-variant-numeric: tabular-nums`). Each digit then advances by 676 units, just like Sora’s tabular Latin figures. The [Urdu guide](Urdu.md) describes the extended digits **۰۱۲۳۴۵۶۷۸۹**.

## Design and sources

The flat ends of the Latin stems, round dots and low stroke contrast carry into the Arabic drawings. The tall strokes of alef and lam reach the 730-unit cap height. Wider curves and extra room inside the loops at heavier weights keep small openings visible. The bowls of noon and lam descend below the line of connected letters. The italic uses Sora’s 9° slant, with the same advances and join heights as the upright.

Edit the [letters and joining rules](../sources/extensions/arabic.py), [vowel marks](../sources/extensions/arabic_marks.py) or [figures and punctuation](../sources/extensions/arabic_figures.py). The three masters are Thin, Regular and ExtraBold. The [Urdu extension](../sources/extensions/urdu.py) uses the same drawing tools and connections.

## Build and check

After the [environment setup](Building.md), rebuild the main family from the repository root. The check covers all 48 static files and the four variable files, including the shared Arabic-Indic figures used in Divehi.

```sh
sources/build.sh
python sources/check.py --arabic --thaana
```

For the smaller edition with Arabic, Urdu, Latin and Cyrillic, use a separate directory.

```sh
sources/build.sh --arabic --output .build/arabic-fonts
python sources/check.py --fonts .build/arabic-fonts --arabic --urdu
python sources/package_arabic.py --fonts .build/arabic-fonts
```

To include Divehi in the compact edition, build and package it separately.

```sh
sources/build.sh --arabic-thaana --output .build/arabic-thaana
python sources/check_thaana.py --fonts .build/arabic-thaana --extended
python sources/package_arabic.py --fonts .build/arabic-thaana --thaana
```

Both editions have a 1 MiB per-file limit. The [release workflow](../.github/workflows/arabic.yml) checks every desktop format with FontBakery Universal and treats any warning as a failure. The [platform tests](../sources/qa/arabic/README.md) exercise the same desktop files on Android and Windows.

For a quick proof, add `--variable-only` to the build and check commands and skip packaging. The full package includes a tester with embedded fonts, the stylesheet, the font license and checksums. After extracting `dist/Sora-Arabic.zip`, run `shasum -a 256 -c SHA256SUMS` in the extracted folder.

The [Arabic tests](../sources/check_arabic.py) inspect the shaped outlines in both styles at 29 positions on the weight axis. They check the opening inside **ـلا**, the dots on **ة**, and the space between marks and letters in **لِإِعَادَةِ**, **لِآثَارِ** and **جَزِيرَةٌ**. The Latin/Cyrillic Google Fonts review build (`--core`) remains separate.
