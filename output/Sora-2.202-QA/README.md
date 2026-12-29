# Sora 2.202 review

[Outlined text before and after](Outlines.png) · [Download](https://github.com/sora-xor/sora-font/releases/tag/v2.202) · [Install and build](../../documentation/Coverage-2.202.md) · [Archive checksums](../../documentation/Coverage-2.202-SHA256SUMS)

Sora 2.202 follows two internal builds, 2.200 and 2.201, which were not published. It merges the overlapping strokes of ten scripts in the static fonts. Characters, widths and layout are the same as in 2.201.

## What changed since 2.201

| Test | Result |
| --- | --- |
| [Every font against 2.201](Revision.json) | 158 fonts compared. 110 changed only their version. The 48 static fonts of the main family have new outlines in the adapted scripts. All character maps, widths, glyph order and layout tables are identical. |
| [Every static glyph against the variable font](Overlaps.json) | 48 static fonts passed. No glyph hides area under another stroke, and none differs visibly from the variable font at the same weight. The 2.201 fonts fail this test. |
| [Outlined text](Outlines.png) | Bold text in ten scripts, drawn with a stroke around each glyph. Lines that remain sit where two separate glyphs meet. |

## Repeated checks

All documented checks ran again on the 2.202 files. The reports match 2.201 except for version numbers, file hashes and file sizes.

[Character sets and fitted sources](../../documentation/Coverage-2.202.json) · [Shaping](Main.json) · [Layout](Layout.json) · [Widths](Advances.json) · [Nominal widths against 2.200](Preservation.json) · [Languages](LanguageChecks.json) · [Reader replay](Desktop.json) · [Mixed scripts](MixedSigns.json) · Small capitals in the [main](SmallCaps.json), [compact](SmallCaps-Cuneiform.json) and [web](SmallCaps-Web.json) editions · [Core Text](CoreText.txt) · [Chromium](Browser.txt) · [Hint bounds](HintBounds.tsv) · [Web coverage and sizes](../../documentation/Coverage-2.202-Web.json)

The older tests for Amharic, Arabic, Armenian, Bengali, Bashkir, Burmese, Cyrillic, Devanagari, Divehi, Dzongkha, Georgian, Hebrew, Khmer, Mongolian, Thai, Tibetan and Urdu also passed. Most of them were missing from the 2.201 record.

The font masters were rebuilt from the pinned sources in a separate folder. All of them matched the masters used for this release byte for byte.

## FontBakery

FontBakery 1.1.0 ran on all 34 main desktop files with its Universal profile and with the [Sora release profile](../../sources/fontbakery_sora_release.py). It had not been run on 2.200 or 2.201 before. **There were no failures or errors.** Checks that need a network connection were skipped.

| Files | Universal | Sora release profile |
| --- | --- | --- |
| 2 variable TTFs | 189 passed, 12 warnings | 193 passed, 14 warnings |
| 16 static TTFs | 1,186 passed, 96 warnings | 1,250 passed, 80 warnings |
| 16 static OTFs | 1,058 passed, 80 warnings | 1,106 passed, 80 warnings |

The [summary](FontBakery.json) lists each warning by check. The variable fonts raise the same warnings as in 2.201.

These warnings were reviewed and left alone.

| Warning | Reason |
| --- | --- |
| GDEF mark classes | The ten adapted scripts keep the classes of their Noto sources, which the shaping rules rely on. Reclassifying the marks changed the width of Kannada and Telugu syllables in a trial. [The mark check](../../sources/check_multilingual_marks.py) now compares these characters with the sources. |
| Unreachable glyphs | Leftover parts of composite glyphs, and Greek letters whose character now maps to an equivalent form. They are never displayed. Removing them would renumber glyphs. |
| Overlapping path segments in the variable fonts | Strokes in Malayalam ബ and five related glyphs share an edge. Overlaps are normal in variable fonts. |
| File size | Each variable TTF is about 9 MB because it holds 29 script tags. The [on-demand web kit](https://github.com/sora-xor/sora-font/releases/download/v2.202/Sora-2.202-Web.zip) loads only the scripts on a page. |
| Contour count in the static TTFs | Nine Devanagari and Thai glyphs whose [drawings were reviewed](../../sources/check_multilingual_contours.py) for the earlier release. The two Greek warnings from 2.201 are gone. |
| Desktop growth | The profile compares file sizes with 2.100, which has 19 scripts. |

## Windows

All 34 desktop files passed [DirectWrite on Windows ARM64 and x64](Windows/README.md). Each system shaped 18,270 runs, checked 54,810 rendered textures and compared 724,884 widths. Positions and widths match the 2.201 results byte for byte. The [delivery report](Delivery.json) ties the tested files to the four archives.

## Not covered

- **Word and PowerPoint.** The Office tests used the 2.201 static TrueTypes. They passed editing, saving, reopening and PDF export on Windows 11 ARM64, and have not been repeated. The layout tables and widths that Office reads are identical in 2.202.
- **Native readers.** Language reviews so far were done by AI. No native speaker has endorsed the samples.
- **Languages outside the 29 script tags.** 667 of the 960 living languages with character data in the Google Fonts language list have every base character in Sora. This counts characters and does not test shaping. Missing scripts include Tifinagh and Ol Chiki.
