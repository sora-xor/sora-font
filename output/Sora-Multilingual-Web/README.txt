Sora Multilingual for the web

Keep sora.css, fonts/ and OFL.txt together. In your page head use

    <link rel="stylesheet" href="sora.css">
    <style>body { font-family: "Sora", sans-serif; }</style>

The browser loads the writing systems used on each page. The stylesheet
covers all 4,349 characters in the full family, upright and italic,
at weights 100 through 800. Use the correct lang attribute for localized
letters, dir="rtl" for right-to-left text and writing-mode: vertical-lr
for traditional Mongolian and Manchu.

Open Specimen.html after extracting the archive to see the full collection.
Use one main Sora stylesheet at a time. For offline apps or pages that use
most scripts together, the Multilingual Variable ZIP also includes two
complete WOFF2 files.

Punctuation, combining marks and joiners

Use sora.css alone for ordinary mixed-script text. Put a lang attribute on
each passage that needs script-specific punctuation spacing. Keep the
punctuation inside the same element. For example

    <span lang="am">፳–፴</span>
    <span lang="bo">དུ/རུ</span>

The zero-specificity language rules in sora.css reuse the same files.
If your own CSS overrides the language rules, or a passage inherits its
language, load this optional companion after sora.css.

    <link rel="stylesheet" href="sora-marks.css">

Use sora-run on a passage in one language. Include the punctuation in
the same element as the letters. This keeps punctuation and neighbouring
marks in one webfont so that the browser applies their spacing together.

    <span class="sora-run" lang="hi">(मैं यहाँ हूँ)</span>
    <span class="sora-run" lang="my">(ပေါ်)</span>
    <span class="sora-run" lang="he" dir="rtl">(וַ֚)</span>

Use sora-mark for a dotted circle, explicit joiner or variation selector.

    <span class="sora-mark" lang="he" dir="rtl">◌ַ</span>
    <span class="sora-mark" lang="hi">◌ि</span>
    <span class="sora-mark" lang="mr">र्‍य</span>
    <span class="sora-mark" lang="my">က‌ျ</span>

The language can also be inherited. Use mn-Mong for traditional Mongolian
and mnc for Manchu. The selectors in sora-marks.css list the language tags.
For mixed-script examples with no language tags, use the complete variable
WOFF2 files from the Multilingual Variable ZIP.

Bengali and English together

For punctuation, load sora-bilingual.css after sora.css and
sora-marks.css. Mark each language change and include trailing spaces
in the preceding span so the correct font handles punctuation and word
spacing.

    <p class="sora-bilingual" lang="en">Read <span lang="bn">বাংলা </span>today.</p>

Weight balancing is built into the fonts. Set font-weight once for the
paragraph. If you used an earlier version of sora-bilingual.css, replace
it with this copy to avoid making the Bengali text lighter twice.
