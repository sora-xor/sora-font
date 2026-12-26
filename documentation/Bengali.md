# Sora Bengali · বাংলা

[![Bengali and English set in four weights of Sora, with aligned figures](../docs/sora-bengali.png)](../docs/bengali.html)

Open the [main Sora tester](../docs/index.html?lang=bn) to type in Bengali and English. Try **চাঁদের আলো** to see the chandrabindu, **শিক্ষা** for a conjunct and **গৌরব** for a vowel that wraps around its consonant.

## Reading at different sizes

Read [কাগজের নৌকা · Paper boats](../docs/bengali.html) in the main Sora family at 12, 14, 16, 18, 20, 24, 36 and 48 px. Choose **Same sentence** to hold the text constant while you change the weight or switch to italic. Both compact ZIPs include the same story set in Sora Bengali as `Reading.html`.

For paragraphs, start with Regular at 16–18 px and a line height of 1.7. Keep letter spacing normal so the headline stays connected.

[![Five Bengali sentences showing the original and revised word and punctuation spacing](../docs/sora-bengali-spacing.png)](../docs/bengali.html)

The [Bengali positioning rules](../sources/extensions/bengali_spacing.py) give words a little more room as the strokes get heavier. They move the question mark away from the headline in **কি?** and the closing parenthesis away from the vowel in **(মেনু)**. The rules apply to Bengali text in both upright and italic. English keeps its original spacing.

## Bengali and English together

[Read the bilingual story](../docs/bengali.html?mixed=1) at a single weight. **Sora Regular (400)** now combines the original English Regular with Bengali drawn to match the previous 360 setting. This balances the continuous Bengali headline against the English strokes. The adjustment tapers to zero at Thin and ExtraBold. It applies to Bengali in all main Sora fonts, including Bengali-only paragraphs and desktop documents.

[![Bengali and English before and after the weight adjustment in Sora, both set at the same weight](../docs/sora-bilingual.png)](../docs/bengali.html?mixed=1)

In **English/দৈনিক** the slash often belongs to the English part of the line. The initial vowel sign now leaves room for it without breaking the join to দ. This extra clearance applies to words beginning with the same vowel sign, including **তৈরি** and **বৈঠক**, in the main and compact fonts.

Use the same `font-weight` throughout the line. If you used the earlier `sora-bilingual.css`, replace it with the [current stylesheet](../docs/sora-bilingual.css) or remove manual Bengali weight overrides. Otherwise the weight adjustment will be applied twice.

The optional stylesheet keeps script-specific punctuation spacing on the web. Load it after `sora.css`. With the split web kit, load `sora-marks.css` between the two. Keep punctuation and trailing spaces with the language they belong to.

```html
<p class="sora-bilingual" lang="en" style="font-weight: 400">
  Take the train from <span lang="bn">ঢাকা </span>to <span lang="bn">চট্টগ্রাম</span>.
</p>
<p class="sora-bilingual" lang="bn">
  শুক্রবার <span lang="en">Book Fair </span>শুরু হবে সকাল ১০টায়।
</p>
```

## Install and use

Install the [upright](../fonts/variable/Sora%5Bwght%5D.ttf) and [italic](../fonts/variable/Sora-Italic%5Bwght%5D.ttf) variable fonts and choose **Sora**. The main family applies Bengali word and punctuation spacing by default. Applications with static font menus can use the [TTF](../fonts/ttf/) or [OTF](../fonts/otf/) set. Bengali is available in all eight weights from Thin to ExtraBold. The [main tester](../docs/index.html?lang=bn) opens with Bengali selected.

For a smaller font covering Bengali, Latin and Cyrillic, install the [compact variable pair](../output/Sora-Bengali/variable/) and choose **Sora Bengali**. This separate compact edition still uses the weight pairing in its own stylesheet.

Use Unicode Bengali in an application that supports Indic shaping. Set the text language to Bengali.

## Web use

For the compact edition, keep [sora-bengali.css](../output/Sora-Bengali/sora-bengali.css), the two variable [webfonts](../output/Sora-Bengali/woff2/) in their folder and [OFL.txt](../output/Sora-Bengali/OFL.txt) together. The following example aligns amounts across scripts.

```html
<link rel="stylesheet" href="sora-bengali.css">
<style>
  .amount {
    font-family: "Sora Bengali", sans-serif;
    font-variant-numeric: tabular-nums;
    line-height: 1.7;
    letter-spacing: normal;
  }
</style>
<div class="amount" lang="bn">৳১২,৫০০.০০</div>
<div class="amount" lang="en">৳12,500.00</div>
```

When using the multilingual web kit, load `sora.css` and set the family to `Sora`. For a Bengali passage, load `sora-marks.css` after `sora.css` and use `sora-run` to keep spaces and punctuation in the same webfont as the letters. Use `sora-mark` for teaching examples with a dotted circle.

```html
<p class="sora-run" lang="bn">শিক্ষক বললেন, “প্রকৃতি আমাদের কী শেখায়?”</p>
<span class="sora-mark" lang="bn">◌ি</span>
```

## Drawing and shaping

The broad shoulders of Sora’s **o** carry into the zero **০** and the rings of **ং** and **ঃ**. The end of the right arm of **ক** turns back to a flat cut. The dot under **র** follows Sora’s **i**. The headline is slightly lighter than the vertical stems, leaving room inside dense conjuncts. The italic moves the anchors with the outlines at 9°.

The main build interpolates the fitted Bengali outlines, kerning, anchors and positioning rules at the Regular master. The English masters and the shared weight axis stay in place. To measure the stems and the conjunct **ক্ষ** directly in the finished fonts, run `python sources/check_bengali.py --fonts fonts --sentences --paired-weight`.

The ten digits and **৳** are proportional by default. The OpenType `tnum` feature centers them in Sora’s 676-unit Latin tabular width.

The font covers all 96 assigned characters in U+0980–U+09FF and the shared danda and double danda (U+0964–U+0965). The shaping tests focus on Bengali. The dedicated tester groups letters, dependent marks, example conjuncts and symbols separately.

## Sources and verification

The [three upright masters](../sources/extensions/bengali.glyphs) and [substitution rules](../sources/extensions/bengali.fea) adapt [Noto Sans Bengali 3.011](https://github.com/notofonts/bengali/tree/77700fdcbc4914c41040e61ba294218a6c762451/sources) by Joana Ranito and Jelle Bosma. Copyright 2022, 2025 The Noto Project Authors. Distributed under the [SIL Open Font License 1.1](../OFL.txt). The source retains the normal-width Bengali drawings, their components and contextual positioning. The [build extension](../sources/extensions/bengali.py) fits the outlines, draws the shared details and applies weight-dependent spacing. The default multilingual build shares its danda signs with Devanagari.

After installing the [build requirements](Building.md), run the following from the repository root to rebuild the compact edition.

```sh
sources/build.sh --bengali --output .build/bengali
python sources/check.py --fonts .build/bengali --bengali
python sources/check_bengali.py --fonts .build/bengali --sentences
python sources/package_bengali.py --fonts .build/bengali --publish
python sources/package_bengali.py --fonts .build/bengali --variable-only
```

For a quick proof, add `--variable-only` to the build and check commands. The [Bengali checks](../sources/check_bengali.py) cover mark placement, reph, conjuncts, split vowels, normalization and tabular widths. The full package includes an offline tester, CSS and the license. The two archives are written to `dist/Sora-Bengali.zip` and `dist/Sora-Bengali-Variable.zip`.
