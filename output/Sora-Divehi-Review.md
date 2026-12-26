# Sora Divehi 2.100 · Production review

The [compact edition](Sora-Divehi/) passed the technical checks below. It covers Thaana, Latin, Cyrillic, Arabic-Indic digits and punctuation. This report covers the 52 font files in the compact release. The multilingual Sora family has its own release cycle.

## What changed

- Smoothed the joins in thaa, vaavu, naa and their related forms. The [enlarged comparison](../docs/sora-divehi-details.png) shows the original and revised curves at the same scale.
- Moved upper vowel anchors on italic faafu, paviyani and qaafu to clear high punctuation. Checked the spacing grave against long u and e at every integer weight.
- Included the Latin spacing correction for **Tï** in Thin. The spacing tests passed for 216 pairs and 40 examples at 29 weights in both styles.
- Made the [offline tester](Sora-Divehi/Sora-Divehi.html) open and reset in Divehi. The license and both webfonts are available offline.

## Verification

| Check | Result |
| --- | --- |
| Clean source build | Every font in the ZIP matched the rebuild byte for byte. All 58 entries passed archive integrity checks. |
| OpenType Sanitizer and project checks | 52 files passed. Each has the same 658 code points, including all 50 Thaana characters. |
| HarfBuzz | All 429 letter and mark combinations passed in both variable TTFs at every integer weight from 100 through 800. The static files and variable webfonts also passed. |
| Outline intersections | Compared neighboring syllables and punctuation at 71 weights per variable font and in all fixed styles. No ink collisions in those tests. |
| macOS Core Text | 34 desktop files, 22,308 letter and mark combinations and 260 text samples. No fallback, misplaced marks or changed base widths. |
| FreeType | 16,800 glyph renderings from 12 to 96 px. No blank glyphs or nonzero mark advances. |
| Chromium | Tested the offline and shared specimens at 320 and 1280 px. Verified RTL editing, reset, navigation, figures, mark previews and downloads. Both faces loaded through the included CSS. |

### FontBakery Universal 1.1.0

The offline profile ran separately for each desktop format. Counts refer to individual check results. Skipped checks are excluded from the pass count.

| Format | Pass | Info | Skip | Warn | Fail | Error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Variable TTF | 197 | 6 | 39 | 0 | 0 | 0 |
| Static TTF | 1250 | 48 | 554 | 0 | 0 | 0 |
| Static OTF | 1106 | 48 | 698 | 0 | 0 | 0 |

## Divehi in multilingual Sora

I compared the 3,231-character multilingual build with this compact release in all 52 corresponding files. The Thaana outlines, advances and all 429 letter–mark positions matched, including the italic qaafu correction at weight 445. The comparison covered all 701 integer weights in each variable TTF, 72 weights in each variable WOFF2 and all static styles. The two editions intentionally have different line heights.

Core Text rendered 22,308 pairs and 260 text samples in the multilingual desktop files without fallback or errors. In Chromium, all 90 sample renderings of the two editions matched pixel for pixel. These checks cover Divehi and a Latin spacing regression. The [Divehi guide](../documentation/Divehi.md#build-and-check) explains how to compare later builds.

See the [multilingual platform report](Sora-Divehi-Platforms/README.md) for Android 16 and native Windows DirectWrite results, rendering proofs and the scope of application testing.

## Deployment

Choose one desktop edition and format because the compact and multilingual releases share the Sora family name. Use [sora-divehi.css](Sora-Divehi/sora-divehi.css) beside the [webfonts](Sora-Divehi/woff2/) for the web. Keep normal tracking, use `lang="dv"` and `dir="rtl"`, and start with 1.5 line spacing to give heavy vowels room between lines.

For the compact edition, native-reader sign-off on sustained reading and native testing on Windows and Android remain open. The [guide](../documentation/Divehi.md) includes the build and regression checks.

The SHA-256 digest for `Sora-Divehi.zip` is `c6b4d506d6e52b08727e22786edc88e80f154ea0f0cbf35312389f01070765a2`.
