Sora Bengali 2.100 · বাংলা

Open Sora-Bengali.html to try Bengali, Latin and Cyrillic offline.
Read the short story in Reading.html to compare text from 12 to 48 px.
Choose Mixed text for Bengali and English together. Turn on Same sentence
to compare a single line at all eight sizes.
Compare the conjuncts in শিক্ষা and বন্ধু, or try কো and কৌ to see
vowels on both sides of a consonant.

Install both files in variable/ and select Sora Bengali in your app.
For apps that need static weights, install styles from ttf/ or otf/
instead. Choose one desktop format at a time.

For the web, keep sora-bengali.css, woff2/ and OFL.txt together.

    <link rel="stylesheet" href="sora-bengali.css">
    <p lang="bn" style="font-family: 'Sora Bengali', sans-serif">নীল আকাশ</p>

For mixed paragraphs, load sora-bilingual.css after sora-bengali.css.
This optional style pairs English 400 with Bengali 360 by default.

    <p class="sora-bilingual" lang="en">Read <span lang="bn">বাংলা </span>today.</p>

Use Unicode text and normal letter spacing. Try a line height of 1.7
for paragraphs. Tabular figures (tnum) align ০১২৩৪৫৬৭৮৯ and ৳ with
English digits in columns of amounts.

The Bengali outlines and shaping rules adapt Noto Sans Bengali by the
Noto Project Authors. See OFL.txt for credits and the SIL Open Font
License 1.1.
https://github.com/notofonts/bengali
