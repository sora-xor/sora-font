Sora Urdu 2.102    اردو

Open Sora-Urdu.html offline to try the fonts. This edition includes Latin,
Cyrillic, Arabic and Urdu. The family appears as Sora Urdu in font menus
and can coexist with the main Sora family.

Desktop
Install the two TTF files in variable/ for adjustable weights from 100 to
800. In apps without variable font support, choose individual styles from
ttf/ or otf/. Install only one of these three formats at a time. If upgrading
an older compact build listed as Sora, remove that old compact build first.

Typing
Use a right-to-left paragraph and natural letter spacing. The compact edition
defaults to descending Urdu joins. Tag Arabic text as Arabic for level joins.
The full Sora family uses the descending joins when the language is Urdu.
Use an app with OpenType Arabic shaping and cursive positioning.
The default line height allows for high vowels and deep marks. In web or
print layouts with room for overhangs, try 1.65 em baseline spacing for
ordinary text and 2 em for vocalized text. Use 2.5 em for dense stacks.
Enable tabular figures (tnum) to align Urdu and English numbers.

Web
Keep Sora-Urdu.css next to the woff2/ folder. Include the stylesheet and
use the class below. Add the vocalized class for lines with many marks.

<link rel="stylesheet" href="Sora-Urdu.css">
<p class="sora-urdu" lang="ur" dir="rtl">ٹھنڈی ہوا چل رہی ہے۔</p>
<p class="sora-urdu vocalized" lang="ur" dir="rtl">اُردُو کی کِتاب</p>

Android
Use the same variable TTFs on Android 8.0, 8.1 and later. Copy the files
you need from variable/ into app/src/main/assets/. For example, in Kotlin
on API 26 or later, set a TextView's weight between 100 and 800 with

textView.typeface = Typeface.Builder(textView.context.assets, "Sora[wght].ttf")
    .setFontVariationSettings("'wght' 625").build()

For italic, use Sora-Italic[wght].ttf. Replace older copies with 2.102.
No extra package, layout helper or added padding is needed. Use the default
line height and wrap_content for height. A shorter fixed height can crop
text. Include OFL.txt when distributing the fonts.

Licensed under the SIL Open Font License 1.1. See OFL.txt and AUTHORS.txt.
SHA256SUMS lists the checksums of the files in this archive.
