# Burmese in Sora · မြန်မာစာ

[![Burmese and English text set in Sora](../docs/sora-burmese.png)](../docs/index.html?lang=my)

Open the [offline Burmese specimen](../output/Sora-Burmese/Sora-Burmese.html) or install the [upright](../output/Sora-Burmese/variable/Sora%5Bwght%5D.ttf) and [italic](../output/Sora-Burmese/variable/Sora-Italic%5Bwght%5D.ttf) variable fonts. Choose **Sora Burmese** in your application. The [compact edition](../output/Sora-Burmese/) pairs Burmese with the Latin and Cyrillic core. For the multilingual edition, install the [Sora upright](../fonts/variable/Sora%5Bwght%5D.ttf) and [Sora italic](../fonts/variable/Sora-Italic%5Bwght%5D.ttf) and choose **Sora**. Each edition has its own desktop name. Install only one desktop format per edition.

Type Unicode Burmese in an application with Myanmar shaping support. Legacy Zawgyi text needs conversion before use.

Try **မင်္ဂလာပါ** for the small kinzi above the consonant, **ကမ္ဘာ** for a stack below the line, and **ကျောင်း** for a vowel to the left of the consonant. The glyph grid shows dependent signs on a base letter and labels each with its own code point.

## Setting type

Leave letter spacing at its normal value. The compact edition uses 1.7 em between baselines. The full edition with Indic scripts uses 1.84 em. This accommodates upper marks and consonant stacks on consecutive lines. It also increases the default line height for English in these fonts. The Latin and Cyrillic core edition retains its original 1.26 em setting.

For the compact edition, copy [sora-burmese.css](../output/Sora-Burmese/sora-burmese.css), the two variable files from [woff2](../output/Sora-Burmese/woff2/) and [OFL.txt](../output/Sora-Burmese/OFL.txt) together, keeping the same folder structure. Link the stylesheet in your page head. Set the language on the text so the browser can apply Burmese layout and line breaking.

```html
<p lang="my">မင်္ဂလာပါ။ မြန်မာစာကို ဖတ်ကြည့်ပါ။</p>
```

```css
:lang(my) {
  font-family: "Sora Burmese", "Sora", sans-serif;
  line-height: 1.7;
  letter-spacing: normal;
}
.amount { font-variant-numeric: tabular-nums; }
```

For an interface that clips text inside a button or label, allow space for overhanging marks and italic strokes. The following padding kept the tested labels inside their bounds on Android at sizes from 12 to 100 px.

```css
.label:lang(my) { padding-inline: calc(0.125em + 1px); }
```

The digits ၀၁၂၃၄၅၆၇၈၉ have proportional widths by default. The tabular option (`tnum`) sets them on the same 676-unit width as 0123456789, so amounts line up across scripts.

## Multilingual websites

The full and variable-only archives include `sora.css` and two variable webfonts covering all scripts. For smaller downloads, `Sora-Multilingual-Web.zip` splits the fonts by script. Keep its `fonts/` folder next to the stylesheets. The browser selects the needed files from the page text.

When showing an isolated sign on a dotted circle or a sequence with an explicit Unicode joiner, a browser can split the sequence across font files. In the split web edition, add `sora-marks.css` after `sora.css` and give the complete sequence the `sora-mark` class. The language selects the Myanmar font for the whole example.

```html
<link rel="stylesheet" href="sora.css">
<link rel="stylesheet" href="sora-marks.css">
<p lang="my" style="font-family: Sora, sans-serif">
  ကိ <span class="sora-mark">◌ိ</span>
</p>
```

## Drawings and layout

The letter ဝ and the digit ၀ use the heights, horizontal strokes and vertical strokes of Sora’s lowercase **o**, with a narrower outline for the digit. Related letters such as စ, တ and ဓ share its broad shoulders and short vertical sides. Smaller rings retain more space inside. The italic leans 9° and moves the attachment points with the outlines, keeping the upright advances.

The font includes 223 characters in Myanmar (U+1000–109F), Myanmar Extended-A (U+AA60–AA7F) and Myanmar Extended-B (U+A9E0–A9FE). The specimen focuses on 75 Burmese characters. Testing focuses on Burmese, and coverage of the additional characters does not imply language review for every writing system that uses them.

- [burmese.glyphs](../sources/extensions/burmese.glyphs) contains the three normal-width source masters, with names scoped to the Myanmar extension.
- [burmese.py](../sources/extensions/burmese.py) fits these drawings to the Thin, Regular and ExtraBold masters, constructs the shared curves and tabular digits, and transforms the anchors.
- [burmese_marks.py](../sources/extensions/burmese_marks.py) positions the dot inside the tail of ည and makes room inside medial ra for marks such as the ring in ကြံ.
- [burmese_position.py](../sources/extensions/burmese_position.py) preserves the attachment points for lower signs after ရ when the shaper uses the first glyph of an expanded sequence. It also moves the dot after န inward so it clears the next letter in အမိန့်ညွှန်ကြားချက် and the digit in စက္ကန့်၂.
- [burmese.fea](../sources/extensions/burmese.fea) supplies kinzi, stacks and different widths of medial ra. Contextual rules in `blws` reserve space for tall AA with asat in **ပေါ်ရှိ** and **ခေါ်ခြင်း**. They work with optional kerning disabled. The build generates mark positioning from the anchors. The shaping engine handles character reordering.

The outlines and layout adapt [Noto Sans Myanmar 2.107](https://github.com/notofonts/myanmar/tree/db312d12c118cdc438806105ee7815ba73320352/sources). Copyright 2022 The Noto Project Authors. The sources and fonts are distributed under the [SIL Open Font License 1.1](../OFL.txt).

## Build and test

The default Sora build includes Burmese. Run `python sources/check.py --burmese` to require it in the compiled fonts. To build just Burmese alongside the Latin and Cyrillic core, install the [build dependencies](Building.md) and run the following from the repository root.

```sh
sources/build.sh --burmese --output .build/burmese
python sources/check.py --fonts .build/burmese --burmese
python sources/check_spacing.py --fonts .build/burmese
python sources/package_burmese.py --fonts .build/burmese --publish --site-fonts docs/fonts
python sources/package_burmese.py --fonts .build/burmese --variable-only
```

The first packaging command writes `dist/Sora-Burmese.zip`, the offline HTML specimen and the unpacked edition under `output/Sora-Burmese/`. The `--site-fonts` option refreshes both Sora Burmese webfonts in the shared specimen. The last command creates the smaller variable archive. For a quick proof, pass `--variable-only` to both the build and the check and skip the full packaging command.

The [shaping checks](../sources/check_burmese.py) test the actual outlines at named and intermediate weights. They check digit widths, visual order, marks, stacked consonants, spacing with kerning disabled and separation between lines. See the [Android comparison](../output/Sora-Burmese-review/android-native.png).

The [release workflow](../.github/workflows/burmese.yml) includes macOS and Windows checks. On macOS with Swift installed, run `python sources/check_burmese_macos.py --fonts output/Sora-Burmese` or use `--fonts fonts` for multilingual Sora.

- The [Windows checks](../sources/qa/burmese/windows/README.md) cover WPF, classic Notepad, the native multiline EDIT control, DirectWrite and DirectWriteCore. All 68 desktop files passed in the tested builds. Choose one desktop format at a time. When switching between static and variable files with matching family names, remove the old files and restart the application. In a mixed-format test, Windows displayed scrambled Burmese on the multilingual variable faces.
- The [Android check](../sources/qa/burmese/android/README.md) runs TextRunShaper and StaticLayout on a local emulator. It matches the selected font data against the supplied files and checks positions, clearance and clipping.

Include fluent-reader review of paragraphs and controls at the intended sizes in release testing.
