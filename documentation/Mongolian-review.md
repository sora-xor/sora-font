# Sora Mongolian 2.100 · Production review

**Technical checks passed.** A fluent reader’s review of traditional Mongolian in the intended layout is still recommended before broad release.

The [Mongolian edition](../output/Sora-Mongolian/) contains two variable TrueType fonts, two variable WOFF2 fonts, 16 hinted static TrueType fonts, four Sora Small Text faces, four Sora Micro faces, four Sora Mini faces and four Sora Tiny faces. Both styles cover weights 100 to 800. The results below apply to this edition. Other Sora packages have independent builds.

[Compare paragraphs](../output/Sora-Mongolian/Sora-Mongolian-Reading.html) · [Try your own text](../output/Sora-Mongolian/Sora-Mongolian.html) · [Build and test instructions](Mongolian.md#building-and-checking)

## Thin and ExtraBold at 3–4 px

[![Upright and italic at 3 and 4 px, enlarged six times to show individual pixels](Mongolian-tiny-detail.png)](Mongolian-tiny.png)

View the [actual-size comparison](Mongolian-tiny.png) at 100% zoom on a 1× display. Both columns use the same pixel size. The left column uses the previous minimum optical size of 5. The right uses the new drawings at 3 and 4. The [Sora Tiny faces](../output/Sora-Mongolian/tiny/) use a fixed optical size of 3.5.

Thin has firmer stem ends in **г**, **л**, **п** and **т**. ExtraBold has wider openings in **д** and **ө** and more room between Cyrillic letters. Both weights have clearer word breaks.

| Cyrillic on a 1× display | Upright | Italic |
| --- | ---: | ---: |
| Thin faint rows at 3 px | 22.9% → 15.4% | 22.1% → 14.3% |
| Thin faint rows at 4 px | 5.7% → 4.6% | 6.4% → 3.6% |
| ExtraBold pair contacts at 3 px | 0.75% → 0% | 0.35% → 0% |
| ExtraBold pair contacts at 4 px | 0.62% → 0% | 0.53% → 0% |

FreeType rendered each sample at eight positions within a pixel. A faint row has no pixel reaching 80/255 opacity in the lowercase body. The contact test used 9,461 adjacent letter occurrences and counted shared edges at half opacity. These measurements describe pixel coverage. They do not establish reading speed or accuracy.

The fixed Sora Tiny faces also had no ExtraBold pair contacts in this test. At 3 px, Thin had 20.7% faint rows upright and 19.6% italic. At 4 px it had 4.3% upright and 2.5% italic. For Thin at 3 px, the variable font retains more visible strokes.

In traditional Mongolian the joining stroke moves towards the centre of a pixel row, with the largest shift at 3 px. The dots of NA, GA and SHA have separate adjustments to keep them clear of the next letter. In **ᠠᠷᠭ᠎ᠠ** the GA dots rise with the letter to preserve the space around the detached vowel. The full stop and colon also have larger dots and more space between them.

Across both weights and styles, 485 of 1,536 traditional dot and punctuation samples still lacked a separate peak in ink coverage, down from 872. At 3 px the count fell from 619 to 341, and at 4 px from 253 to 144. Separate outlines can still share a pixel. Below 3 px the font uses the 3 px drawing. At 2 px, 40% of Thin lowercase samples in each style had no pixel reaching 80/255. At 1 px, this was true of all Thin samples and over 98% of ExtraBold samples. Use larger type for dependable reading.

Chromium’s automatic and explicit optical sizes produced the same widths in all 16 comparisons. All glyph bounds and advances matched the previous version in both styles at all eight named weights at 5, 5.5, 6, 7, 8, 9, 10, 11, 11.5, 12, 13 and 14 px. The packager checks all 4,506 glyph advances in each fixed optical cut against the corresponding variable instance.

The Cyrillic spacing correction also covers **і** and **ј** when an accent replaces the dot. The letters share their dotless outlines with Latin. The new positioning rule applies only to Cyrillic and leaves Latin spacing unchanged. Variable renderers can round the advance and the added spacing separately, so an accented letter can differ by one font unit, or 0.004 px at 4 px. Each fixed face uses its final rounded widths to keep the accented and unaccented letters equally wide.

## Thin and ExtraBold at 5–6 px

[![Upright and italic at 5 px, enlarged seven times to show pixel coverage before and after the change](Mongolian-mini-detail.png)](Mongolian-mini-detail.png)

View the [actual-size comparison](Mongolian-mini.png) at 100% zoom on a 1× screen. At 5 and 6 px, Thin strokes survive more often when they fall between pixels. In ExtraBold, a little less ink inside Cyrillic letters and wider spacing keep neighboring letters distinct. Both styles have more space between words. Regular and nonbreaking spaces have equal width.

The table compares the previous 7 px minimum with the new optical sizes. The FreeType test sampled eight starting positions per pixel. A faint row has no pixel reaching 80/255 opacity in the body of a lowercase letter. The contact test counted adjacent Cyrillic letters with touching pixels at half opacity, weighted by 9,461 pair occurrences in the reading samples.

| Test | Upright, previous → current | Italic, previous → current |
| --- | ---: | ---: |
| Thin faint rows at 5 px | 4.3% → 2.0% | 5.0% → 2.3% |
| Thin faint rows at 6 px | 3.4% → 2.1% | 2.7% → 1.8% |
| ExtraBold pair contacts at 5 px | 8.67% → 0% | 7.07% → 0.001% |
| ExtraBold pair contacts at 6 px | 1.81% → 0% | 1.73% → 0.001% |

In traditional Mongolian, NA, GA and SHA have larger, more widely separated dots. GA leaves more space before a detached vowel in **ᠠᠷᠭ᠎ᠠ**. The dots move along a curve as the weight changes. The outlines stayed separate from each other and the vowel across 1,296 combinations of weight, size and style. The smallest clearance at 5–6 px was about 39 design units.

At this resolution even separate outlines can share a pixel. Across 1,536 samples of traditional dots and punctuation, the number with no separate peak in ink coverage fell from 344 to 99. ExtraBold at 5 px accounted for 57 of the remaining cases. Use these sizes for short labels and check them on the intended screen. Choose larger type for continuous reading.

The [Sora Mini faces](../output/Sora-Mongolian/mini/) use a fixed optical size of 5.5. Chromium’s automatic and explicit optical sizes gave identical text widths in all 16 comparisons.

All glyph advances and bounds stayed unchanged at 7, 8, 9, 10, 11, 11.5, 12, 13 and 14 across all eight named weights in both styles.

## Thin and ExtraBold at 7–9 px

[![Thin and ExtraBold upright and italic at 7 px, enlarged seven times to show stroke and spacing changes](Mongolian-micro-detail.png)](Mongolian-micro-detail.png)

View the [actual-size comparison](Mongolian-micro.png) at 100% zoom on a 1× display. This comparison shows the 7–9 px correction against the earlier 10 px minimum. Thin gains stronger strokes and more distinct punctuation. ExtraBold has more room between Cyrillic letters and larger openings in **в**, **ь**, **ъ** and **ы**. Traditional NA, GA and SHA have more space around the dots. TSA and Todo CHA retain clearer loops in ExtraBold.

The table compares the previous and current drawings at 7 px using grayscale FreeType rendering. The tests used eight horizontal starting positions and the same 9,461 Cyrillic letter pairs as the 10 px review.

| Test | Upright, previous → current | Italic, previous → current |
| --- | ---: | ---: |
| Thin lowercase body rows with no pixel reaching 80/255 opacity | 7.0% → 1.2% | 6.4% → 1.4% |
| ExtraBold Cyrillic pairs with touching pixels at half opacity | 4.45% → 0.02% | 7.43% → 0.14% |
| Least visible opening in ExtraBold **в**, white level out of 255 | 79 → 129 | 78 → 130 |

Across 2,304 samples of traditional letter dots and punctuation at 7–9 px, 112 previously had no separate peak in ink coverage. All 2,304 had a separate peak after the changes. Some peaks are faint, especially in GA before a detached vowel. The test measures contrast on this grid. Actual readability depends on the display and renderer.

Chromium’s automatic optical sizing matched the explicit setting in 24 comparisons of text widths. The [Sora Micro faces](../output/Sora-Mongolian/micro/) use a fixed optical size of 8. Across 90 shaped glyphs per face, advances matched the variable fonts and the largest difference in outline bounds was 0.34 design units.

Below 10 px the adjustments taper through weights 200, 300, 600 and 700 to preserve the progression from Thin to ExtraBold. Regular and Medium retain their standard drawings. At 10, 11, 11.5, 12, 13 and 14, every glyph retained its previous advance and bounds at all eight named weights in both styles.

## Thin and ExtraBold at 10–13 px

[![Standard and optically sized Thin and ExtraBold specimens in both scripts at 10, 11, 12 and 13 px](Mongolian-optical-sizes.png)](Mongolian-optical-sizes.png)

The [reading proof](../output/Sora-Mongolian/Sora-Mongolian-Reading.html) can switch the small-size corrections on and off at the same pixel size. At 14 the optical axis returns to the standard outlines. The six interior named weights keep their original fit at 10–13 px. The four [Sora Small Text faces](../output/Sora-Mongolian/small-text/) pin the axis at 11.5. In 90 shaped glyphs per face the advance widths matched the variable version exactly. Outline bounds differed by at most half a design unit after rounding.

The table shows grayscale FreeType results at 10 px. Each glyph was sampled at eight horizontal positions, an eighth of a pixel apart. The counts measure ink coverage on the test grid. They do not measure reading speed.

| Test | Upright, standard → small | Italic, standard → small |
| --- | ---: | ---: |
| Thin lowercase body rows with no pixel reaching 80/255 opacity | 20.7% → 1.3% | 19.7% → 1.7% |
| ExtraBold Cyrillic pairs with touching pixels at half opacity | 4.61% → 0.53% | 5.32% → 0.36% |
| Least visible opening in ExtraBold **в**, white level out of 255 | 74 → 127 | 77 → 130 |

The pair test used 9,461 adjacent letter occurrences across 471 distinct pairs. ExtraBold now gives Cyrillic letters more room and opens the upper bowl of **в** and the bowl of **ь**. Traditional ExtraBold keeps its full joining stroke. Only the word space expands.

For **ᠠᠷᠭ᠎ᠠ** and **ᠱᠠᠭᠠᠷᠳᠠᠯᠭ᠎ᠠ**, the review measured the local contrast of each dot on initial SHA and GA before the detached vowel. Across 768 samples at 10–13 px, 34 dots originally merged with adjacent ink. Each dot had a distinct peak after the corrections. The browser proof uses the released WOFF2s. Chromium’s automatic sizing matched the explicit optical size in all 32 comparisons of text widths.

## Standard outlines at text sizes

![12 px browser renderings enlarged seven times. The Thin full stop is darker, initial GA has more space around its dots, and TSA and Cyrillic өвдөг have clearer openings.](Mongolian-small-text.png)

The review covered both scripts in upright and italic at all eight weights. Chromium rendered the reading samples at 11, 12, 13, 14, 16 and 18 px on a standard-density display and at 12 and 14 px at double density. FreeType checks sampled the variable and static TrueType fonts at 12 through 16 px and at 18 px, with eight horizontal starting positions.

- In Thin the joining stroke grew from 34 to 40 units. Each dot of the upright full stop grew from 48 × 54 to 84 × 94 units. At 12 px each now covers about one pixel. The ExtraBold colon has a 90-unit gap between dots, up from 36.
- The dots on initial GA and NA sit farther from the main strokes. In ExtraBold the opening in TSA grew from 79 to 123 units in height. The small Todo CHA loop also stays open.
- In the Cyrillic word **өвдөг**, the openings in **ө**, **в** and **д** stay clearer in the heavier weights. Automatic hinting still darkened one opening of **в** at 12 px and **ө** at 15 px. The Bold and ExtraBold static fonts leave these two glyphs unhinted in both styles. The other letters retain their usual hinting.

For continuous reading, Regular and Medium at 16 px gave the clearest results in this review. Use the small optical sizes for shorter labels in Thin and ExtraBold.

## Paragraph review

![ExtraBold before and after the changes to word breaks, the detached final vowel and Cyrillic pairs](Mongolian-spacing.svg)

The reading proof uses Article 1 of the Universal Declaration of Human Rights in [traditional Mongolian](https://github.com/unicode-org/udhr/blob/main/data/udhr/udhr_khk_mong.xml) and [Cyrillic](https://github.com/unicode-org/udhr/blob/main/data/udhr/udhr_khk.xml). The longer browser test included the 58 paragraphs of the Cyrillic translation and 22 traditional paragraphs, including 21 from eight articles in [News.MN](https://news.mn/mng/). The articles provided examples of [suffixes and detached vowels](https://news.mn/mng/819295/) and [parenthesized abbreviations](https://news.mn/mng/819351/). The news text was used for testing only.

The first proof showed why some suffixes looked like separate words. They had the same advance as a full space. The new widths below are in font units per 1,000-unit em. They apply to both styles and remain distinct with pair kerning disabled.

| Weight | Separated vowel | Suffix | Word | Previous suffix and word |
| --- | ---: | ---: | ---: | ---: |
| Thin | 54 | 128 | 252 | 244 |
| Regular | 57 | 140 | 268 | 228 |
| ExtraBold | 63 | 156 | 302 | 204 |

- In **ᠠᠷᠭ᠎ᠠ**, the dots of GA sit inside the arc of the last vowel. Moving the dots closer to GA increased their minimum clearance from about 11 to 50 units in ExtraBold. The vowel retains its position.
- Extended the exit before a rounded final in the light weights. Shortened a hook that touched a second LA above the joining stroke in bold. Separated the dots of GA from the diagonal of a following YA.
- Opened tight Cyrillic pairs in **АЯЛАЛ**, **Хяруу**, **АХ** and **Түүх** at weights 500–800. In a separate review of 70 Cyrillic paragraphs and 12 headings, the smallest horizontal clearance increased from 10.5 to 28.3 units. The changes leave Thin through Regular unchanged.
- Added the separator **∙** and the vertical presentation forms **︵︶**. A Mongolian language rule keeps both parentheses facing the acronym when a browser shapes the Latin or Cyrillic letters separately.

## Rare joins

![Before and after for BA and LHA at 100, GA and NA at 400, MA and LA at 625, and ZA and RA at 800](Mongolian-joins.svg)

In **ᠭ᠏ᠨ᠍ᠠ**, the two middle dots used to touch. The revised GA and NA positions keep all four dots distinct. For the other three examples, the font lengthens the connecting stroke just enough for the next hook to clear the previous letter. The same approach keeps consecutive MA and LA forms open. Word spacing and tracking are unchanged.

The tests include deliberately uncommon letter sequences. In a set of 924 such sequences, the previous build had 71 distinct joins with extra contact at weight 625 in each style. The updated build had none at any of the eight named weights or at 625 and 750. A separate sweep of 114 joins from the regression examples found no breaks or extra contacts at any integer weight from 100 to 800 in either style.

Core Text and HarfBuzz selected the same visible glyphs for all 74 test sequences in a separate comparison across the 18 desktop fonts. These examples include a run with six separate dots and a run of consecutive MA and LA forms.

## Drawing corrections

![Comparison of a repaired Thin join and the separated dots, detached ring and open curl in ExtraBold](Mongolian-review.svg)

- Extended the joining strokes before the alternate final forms of SA and NA in Thin.
- Kept paired dots and rings distinct in heavy weights, opened tight curls and removed small loops created by rounding.
- Corrected the shoulder of the traditional six ᠖ in proportional and tabular figures.
- Made the encoded vowel separator and four free variation selectors empty and zero-width. The selectors now have the correct mark classification. Contextual rules still handle separated endings, suffixes and invalid sequences.
- Removed unused intermediate outlines after compilation.

## Punctuation coverage

[View the horizontal and vertical proof](Mongolian-punctuation.svg). The font supplies 19 CJK and fullwidth marks with vertical alternates, plus U+3000 IDEOGRAPHIC SPACE. The nine mixed-script cases that previously required other fonts now use Sora throughout. They run on every reference comparison with `--extended`.

Core Text rendered those nine inputs without fallback in the 18 standard desktop fonts. Chromium used only Sora in 144 checks of the same inputs across two styles, two writing directions and four weights. A further 48 browser checks covered the full set of visible marks and mixed Mongolian text.

## Results

| Check | Result |
| --- | --- |
| Coverage and font structure | All 36 files passed OpenType Sanitizer, naming, style, metric and coverage checks. Each maps the same 785 code points, including 171 Mongolian characters, both cases of all 35 Mongolian Cyrillic letters and ₮. |
| Paragraphs | Chromium rendered all 80 paragraphs at 3 and 4 px in both styles at eight weights using only Sora. Core Text shaped the same 80 passages without fallback in all 34 desktop fonts. The offline proof passed 2,200 checks for overflow, split words and style selection at 3 through 14 px, 26 and 34 px across 11 viewport widths. |
| FontBakery Universal 1.1.0 | The desktop variable fonts are 1.97 and 2.05 MiB, above the stock 1 MiB advisory. The additional optical master increases the [Mongolian TTF limit](../sources/mongolian-variable.toml) from 1.8 to 2.1 MiB and the [webfont limit](../.github/workflows/mongolian.yml) from 448 to 528 KiB. The upright and italic webfonts are 490 and 512 KiB. The final variable TTFs passed 28 targeted checks for file size, axes, metadata and whitespace with no warnings. The 16 standard static fonts passed 153 targeted checks for family consistency, coverage, glyph names, whitespace and file size. |
| Reference shaping | All 36 files matched 3,931 core and extended Mongolian sequences plus all 336 mixed-script sequences. Comparisons allow Sora’s glyph names, Latin fi ligature and different advances. |
| Joining | Both variable TTFs passed 20,966 distinct contextual joins at every named weight and at 625. The checks include pairs with a variation selector on each letter and detect unintended contact away from the spine. Both styles also passed all 20,966 joins in Thin and ExtraBold at each integer size from 3 through 13 and at 3.5 and 4.5. The four fixed Sora Tiny faces also passed all 20,966 joins. All 36 files passed the two-letter tests in four positions. |
| Outline review | For 960 simple glyphs per style, including all 38 punctuation drawings, contour and counter counts stayed consistent at eight sampled weights. Checks at 100, 400 and 800 found no self-intersections in those drawings. |
| Latin and Cyrillic | All 52 English letters and ten digits retained their core outlines and advance widths at the eight named weights in both styles. The standard 20 files passed 149,400 Cyrillic accent and comma checks. The 16 fixed optical cuts passed another 7,968. |
| Spacing | Both variable TTFs passed 216 pair checks and 40 examples at 29 weights. Tabular Latin digits, Mongolian digits and ₮ each advance 676 units. |
| Desktop and web | All 34 TTFs loaded directly in macOS Core Text and shaped the sample strings without fallback. Both WOFF2 files match their desktop counterparts in outlines, advances, shaping and variations. |
| Specimen | Chromium tests covered the site and offline tester at 320, 375, 1280 and 1300 pixel viewport widths. They exercised vertical and horizontal writing, text editing, glyph selection, reset and downloads. |
| Packaging | Both ZIP archives passed integrity checks. All 36 archived fonts match the tested files byte for byte. All 24 webfont downloads from the site and offline specimens match the packaged webfonts. |

## Before broad release

Have a fluent traditional Mongolian reader review the proof at the intended text sizes. Check a page in the production app, particularly for print or Windows deployments. The local rendering tests covered macOS Core Text and Chromium.

Install one standard Sora edition and format at a time. Sora Tiny, Sora Mini, Sora Micro and Sora Small Text use separate family names. For traditional Mongolian, set the language to Mongolian, use vertical columns flowing left to right and leave letter spacing at its default.
