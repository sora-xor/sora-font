# Urdu in Sora · اردو

Try [نیلا آسمان](../docs/index.html?lang=ur) in the interactive specimen. Choose **Glyphs → Urdu** to inspect individual forms. The tester uses right-to-left text and keeps letter spacing at its natural value so adjacent strokes meet.

[![English and Urdu in four Sora weights alongside Urdu digits and letters](../docs/sora-urdu.png)](../docs/index.html?lang=ur)

## Reading and typing

The [compact edition](../output/Sora-Urdu/) appears as **Sora Urdu** in font menus. It includes all eight weights with matching italics, two variable fonts and WOFF2 files for the web. The [offline tester](../output/Sora-Urdu/Sora-Urdu.html) works without installing the fonts.

Sora Urdu can be installed alongside full Sora. For adjustable weights, install both TTFs from `variable/`. For static menus, install the styles you need from either `ttf/` or `otf/`. Use one desktop format at a time. Earlier compact builds were named Sora. If you installed one, remove that older compact copy before upgrading.

Set the text language to **Urdu** in the main Sora family. If your app doesn't offer a language setting, install the compact Urdu edition to get the descending forms by default. Both editions keep level joins for text explicitly tagged as Arabic. Use an app that supports OpenType Arabic shaping and cursive positioning.

Enter ordinary Unicode letters in reading order. Keep letter spacing at its natural value. For web or print layouts with room for overhangs, start at **1.65** line spacing for ordinary text or **2.0** for text with vowel marks. For very tall stacks check adjacent lines and increase the spacing if needed. Avoid fixed-height boxes that clip marks above a rising join or below the last letter.

On the web, keep the supplied `Sora-Urdu.css` beside the `woff2/` folder. Set the language and direction on each passage. The stylesheet loads the variable upright and italic faces and uses natural spacing.

```html
<link rel="stylesheet" href="Sora-Urdu.css">
<p class="sora-urdu" lang="ur" dir="rtl">ٹھنڈی ہوا چل رہی ہے۔</p>
<p class="sora-urdu vocalized" lang="ur" dir="rtl">اُردُو کی کِتاب</p>
```

The two forms of heh in **ٹھنڈی ہوا** have different roles. The double loop in **ھ** marks aspiration. **ہ** has its own initial, medial, final and isolated forms. Small tah signs identify **ٹ ڈ ڑ**. The long return of **ے** distinguishes it from the bowl of **ی**. Try **چائے**, **پھول**, **گھڑی**, **پہاڑ** and **کہاں** at text size.

Type **۰۱۲۳۴۵۶۷۸۹** for the Urdu figures. The forms of **۴ ۵ ۶ ۷** are built into the extended Arabic-Indic digits. Enabling tabular figures (`tnum`) gives each digit the same 676-unit advance as Sora’s tabular Latin figures.

### Fitting marked words on mobile

**Android 8.0 and later** · Use the [Sora Urdu 2.102 variable TTFs](../output/Sora-Urdu/variable/) directly in a standard `TextView`. Both styles passed [native emulator tests from Android 8.0 through 16](Urdu-QA.md#android-9-through-16) at ten weights from 100 to 800. [Compare Android renderings](urdu-platforms/index.html#android-variable) or see the [Android 8.0 fix](urdu-platforms/android8-variable.png).

Copy `Sora[wght].ttf` into `app/src/main/assets/`. Copy `Sora-Italic[wght].ttf` there too if you use italic. Replace the older files and remove any calls to `SoraUrduText.applyTo` and spacing added for that workaround. Set the typeface once for each weight you use. This example uses the same Android API as the native tests.

```kotlin
import android.graphics.Typeface

val face = Typeface.Builder(textView.context.assets, "Sora[wght].ttf")
    .setFontVariationSettings("'wght' 625")
    .build()
textView.typeface = face
```

For italic, use the italic filename in the same call. Keep the default line height and let Android measure the view.

```xml
<TextView
    android:layout_width="match_parent"
    android:layout_height="wrap_content"
    android:text="خُشکی اور اُردُو"
    android:textSize="24sp" />
```

The [static XML family](../output/Sora-Urdu-Android/) remains available for apps using fixed weights. You can omit it entirely when using the variable files. Keep the OFL licence with the fonts.

The compact fonts reserve 1.82 em above the baseline and 0.68 em below. This gives tall stacks and lower marks room at both ends of a passage. The **2.5 em** default is unchanged from 2.101. A fixed height or custom line height can still cut off text. Test any such constraint with the largest supported text size, especially on **خُشکی**, **اللّٰہِ** and **پٍ**.

In an iOS web editor, check the visible result inside the input itself. Canvas can underestimate the height of positioned marks.

## Design and sources

Sora borrows the descending rhythm of Nastaliq. Follow the three joins in **ٹھنڈی** from the high **ٹ** through the paired eyes of **ھ** to the low **ڈ**. The **ی** starts a separate shape. A short ascending blade on **ک** and **گ**, tapered tails on **ر** and **و**, and the long curved return of **ے** give the line its sweep. Round dots echo Sora’s Latin **i**. The even stems, open counters and flat cuts keep both scripts close in weight and texture.

[![Earlier horizontal Urdu and the revised descending forms at three weights](../docs/sora-urdu-before-after.png)](../docs/sora-urdu-before-after.png)

The [Nastaliq drawings and layout rules](../sources/extensions/nastaliq.py) use OpenType `rlig` to select the Urdu outlines after contextual joining and lam-alef substitution. Cursive attachment (`curs`) holds the final letter on the baseline and raises preceding letters. In a long chain, only the two medial letters nearest the final letter add height. Earlier letters have level connections to limit the total rise to 335 units on Sora’s 1,000-unit grid. Vowels follow their bases. The italic retains Sora’s 9° angle.

The [Urdu outlines](../sources/extensions/urdu.py) and [figures](../sources/extensions/urdu_numbers.py) are original drawings at Thin, Regular and ExtraBold. They use the [shared Arabic letterforms](../sources/extensions/arabic.py) and [mark anchors](../sources/extensions/arabic_marks.py). The repertoire follows the [Unicode CLDR Urdu exemplars](https://github.com/unicode-org/cldr/blob/main/common/main/ur.xml). The joining rules follow the [Unicode Arabic shaping data](https://www.unicode.org/Public/UCD/latest/ucd/ArabicShaping.txt).

## Build and check

The default build includes Urdu in all eight weights, upright and italic. For a smaller build with Latin, Cyrillic, Arabic and Urdu, install the [build dependencies](Building.md) and run these commands from the repository root.

```sh
sources/build.sh --urdu --output .build/urdu-fonts
python sources/check.py --fonts .build/urdu-fonts --urdu --arabic
```

Add `--variable-only` to both commands to check just the variable TTF and WOFF2 files. The [Urdu checks](../sources/check_urdu.py) exercise the cascade, language selection, joining forms and controls, hamza composition, vowel positioning, tabular figures and weight changes. Use `--arabic` in place of `--urdu` in the build command for a compact edition that defaults to level joins. The Google Fonts review build (`--core`) is separate.

For the full compact distribution, run the [join audit](../sources/check_urdu_joins.py), outline and spacing checks, then [package the fonts](../sources/package_urdu.py). The packager checks every file and verifies its family and instance names before writing the ZIP, offline HTML and checksums.

```sh
python sources/check_urdu_joins.py --fonts .build/urdu-fonts
python sources/check_outlines.py --fonts .build/urdu-fonts
python sources/check_spacing.py --fonts .build/urdu-fonts
for format in variable ttf otf; do
  fontbakery check-universal --skip-network --error-code-on WARN -x caps_vertically_centered -x mandatory_avar_table .build/urdu-fonts/"$format"/*
  fontbakery check-universal --skip-network --error-code-on FAIL -c caps_vertically_centered -c mandatory_avar_table .build/urdu-fonts/"$format"/*
done
python sources/package_urdu.py --fonts .build/urdu-fonts --preview-dir docs/fonts
(cd dist && shasum -a 256 -c Sora-Urdu-SHA256SUMS)
```

The packager also creates an optional `dist/Sora-Urdu-Android.zip` for static XML resources. The workflow reports two FontBakery recommendations separately. The tall Urdu line box places Latin capitals below its centre. The linear weight axis needs no `avar` table, and omitting it preserves correct spacing on Android 8. Other warnings still fail the build.

The offline tester embeds two additional WOFF2 copies for the editing field. These have extra vertical space for raised and lowered vowels in iOS WebKit. The optional `--preview-dir` also refreshes those two files for the shared website. Use the files in the package’s `woff2/` directory for reading text.

See the [release review](Urdu-QA.md) for coverage, spacing and platform checks. Run the [DirectWrite](../sources/qa/urdu/windows/README.md), [iOS](../sources/qa/urdu/ios/README.md) and [Android](../sources/qa/urdu/android/README.md) tests against the same unpacked ZIP.

For feedback on a join or mark, include the original text, the weight and style, the app and a screenshot. A native-reader review would be especially useful at small interface sizes.
