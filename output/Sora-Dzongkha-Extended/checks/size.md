# Size analysis for the optimized extended TTFs

The limit is 1,048,576 bytes per standalone file. This calculation asks how far repacking could go with the current simple glyphs, the same contour points and two weight tuples per glyph. A different way of constructing glyphs would need a new calculation.

## Optimistic byte counts

| Simple glyph data | Upright | Italic |
| --- | ---: | ---: |
| Nonempty simple glyphs | 2,800 | 2,783 |
| Contours | 11,599 | 11,524 |
| Points | 163,630 | 162,485 |
| Weight tuples | 5,600 | 5,566 |
| Minimum estimated outline payload, bytes | 399,855 | 421,264 |
| Minimum estimated variation payload, bytes | 608,025 | 625,425 |
| Fixed record headers, bytes | 67,200 | 66,792 |
| **Optimistic total, bytes** | **1,075,080** | **1,113,481** |
| **Bytes above 1 MiB** | **26,504** | **64,905** |

The estimate excludes composite records, the glyph and variation offset arrays, metrics, shaping rules and all other font tables. It also gives several encoding costs away for free.

- **Outlines.** For each contour the calculation considered all starting points and both directions. It minimized coordinate widths and repeated flag costs, allowing the first point and first flag run for free. It included two bytes per contour endpoint. See the [OpenType glyph format](https://learn.microsoft.com/en-us/typography/opentype/spec/glyf).
- **Variations.** The calculation decoded both sets of deltas and searched the closed contour for sequences of reference points that reconstruct the intervening values. It used the cheaper of full, shared or separate point lists, even allowing different decisions for each contour. Zero deltas, run control bytes and phantom points cost nothing in this estimate. See the [OpenType variation table](https://learn.microsoft.com/en-us/typography/opentype/spec/gvar).
- **Headers.** Each nonempty simple glyph has 10 header bytes and two instruction-length bytes. Its two weight records use a four-byte variation header and two four-byte tuple headers. The raw font records confirm this 24-byte total per glyph. See the [OpenType variation record formats](https://learn.microsoft.com/en-us/typography/opentype/spec/otvarcommonformats).

## Alternatives tested

- Repacking the outline flags alone saved zero file bytes. In the italic font a one-byte improvement was absorbed by alignment padding.
- Reordering contours or shifting their starts saved about 12 KiB per font, but FreeType 2.15.0 produced different results for 2,466 upright and 2,574 italic glyph IDs across the rendering tests. The final files keep the original point order.
- Splitting repeated sections into smaller pieces changed monochrome pixels in 86 of 629 trial glyphs at weight 400 and 14 ppem. Those changes were discarded.
- Repacking weight deltas passed the structural and rendering comparisons. Only this additional compression is included in the [current pair](../variable).
