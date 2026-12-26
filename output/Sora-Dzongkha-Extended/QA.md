# Sora 2.100 · Extended Dzongkha and Tibetan variable TTFs

**Both desktop files still exceed 1 MiB.** This pass saved another 3,468 bytes upright and 2,460 bytes italic. Both files retain every glyph, the full 100–800 weight range and all 798 Unicode mappings.

| Standalone TTF | Original bytes | Previous optimized bytes | Current bytes | Bytes over 1 MiB |
| --- | ---: | ---: | ---: | ---: |
| [Upright](variable/Sora%5Bwght%5D.ttf) | 1,925,864 | 1,648,820 | 1,645,352 | 596,776 |
| [Italic](variable/Sora-Italic%5Bwght%5D.ttf) | 1,974,436 | 1,679,944 | 1,677,484 | 628,908 |

Install both files from [variable](variable) together, using one edition of Sora at a time. The [original extended build](../Sora-Tibetan) is unchanged. The current files are 14.6% and 15.0% smaller than those originals.

## What changed

The [first pass](../../sources/optimize_dzongkha.py) shares identical contours at their original positions. It retains all 2,886 original glyph IDs and adds unencoded components after them. The optimized files have 4,221 glyph records upright and 4,222 italic, including 266 Dzongkha forms per style.

The [second pass](../../sources/extensions/dzongkha_packing.py) compares separate and shared point lists for the two weight extremes. It removes only values that a renderer recovers as zero or copies from a reference point. It introduces no new fractional interpolation. Compared with the previous optimized pair, all table bytes match except the variation data and the font checksum. The build verifies 720,960 point delta pairs across 15,096 variation records.

| Measured table size | Upright bytes | Italic bytes |
| --- | ---: | ---: |
| Outlines and components (`glyf`) | 532,822 | 552,083 |
| Weight variations (`gvar`) | 748,969 | 751,827 |
| Combined | 1,281,791 | 1,303,910 |

Moving contour starts and splitting contours into smaller reusable segments both changed rendered pixels in testing. Neither change is in these files. A [size analysis](checks/size.md) explains why repacking the current point and weight records alone falls short of 1,048,576 bytes.

## Production checks

[FontBakery Universal 1.1.0](checks/fontbakery.json) ran on both TTFs with network checks disabled. The only warnings were `file_size`, one per font, using the standard threshold. The JSON records the skipped checks and reasons.

| Pass | Warn | Fail | Error | Fatal | Skip | Info |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 195 | 2 | 0 | 0 | 0 | 39 | 6 |

- [Build and coverage checks](checks/production.txt) passed OpenType Sanitizer, metadata, extended Dzongkha and Tibetan tests. The optimizer checked all original glyph names, advances and positioning rules and 220,373 points in 2,152 glyphs converted to composites.
- [Rendering tests](checks/rendering.txt) compared every glyph against the previous optimized pair with FreeType 2.15.0. All 709,212 comparisons matched across grayscale and monochrome, with hinting enabled and disabled, at 14, 32 and 96 ppem and weights 100, 266, 375, 400, 555, 625 and 800. A separate 242,424 grayscale comparisons matched the original extended TTFs.
- For the 2,157 glyphs with repacked variations, FreeType 2.12.0 matched unhinted outlines and advances at every integer weight from 100 through 800, covering 1,512,057 comparisons.
- [HarfBuzz shaping](checks/shaping.txt) matched glyph IDs, clusters, offsets and advances against the original files in all 292,660 comparisons at ten weights, including 1,075 Tibetan stacks and all localized forms. Core Text matched HarfBuzz glyph selection in 16,680 comparisons.
- Additional checks covered 99 outlines at 71 weights, 33,086 decomposed spellings, 568 soft-dotted bases, 216 spacing pairs and 40 spacing examples at 29 weights.
- An independent rebuild matched both tested files byte for byte. [SHA256SUMS](SHA256SUMS) covers the TTFs, reports and license. Tests ran on macOS. Native Windows and Android rendering remain untested.

## Reproduce from the repository root

Use the versions in `requirements.txt` and the original extended inputs.

```sh
python sources/optimize_dzongkha.py --fonts output/Sora-Tibetan --output .build/dz-extended
fontbakery check-universal --skip-network --json .build/dz-extended.json .build/dz-extended/variable/*.ttf
python sources/check_outlines.py --fonts .build/dz-extended
python sources/check_spacing.py --fonts .build/dz-extended
for font in .build/dz-extended/variable/*.ttf; do
  python sources/check_dzongkha.py --extended --fonts "$font"
  python sources/check_tibetan.py --extended --fonts "$font"
done
```
