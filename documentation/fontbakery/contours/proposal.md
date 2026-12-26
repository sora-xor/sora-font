# Accept nine additional contour counts for Devanagari and Thai

The static TrueType `contour_count` check flags nine constructions present in published Noto fonts. This change adds one observed value per code point to `Lib/fontbakery/glyphdata.py`. It preserves the current values and keeps the check, its severity and its scope unchanged.

The references are the hinted Regular TTFs from [Noto Sans Devanagari 2.007](https://github.com/notofonts/devanagari/releases/tag/NotoSansDevanagari-v2.007) and [Noto Sans Thai 2.002](https://github.com/notofonts/thai/releases/tag/NotoSansThai-v2.002). Each proposed count equals the total number of separate ink regions and enclosed counters after removing overlaps.

| Character | Accepted now | Additional count | Ink regions | Counters |
| --- | --- | ---: | ---: | ---: |
| U+0903 ः | 2 | 3 | 3 | 0 |
| U+0916 ख | 1, 3 | 2 | 1 | 1 |
| U+091B छ | 2 | 1 | 1 | 0 |
| U+0959 ख़ | 2, 4 | 3 | 2 | 1 |
| U+0967 १ | 1 | 2 | 1 | 1 |
| U+097F ॿ | 3 | 2 | 1 | 1 |
| U+0E10 ฐ | 1, 5 | 2 | 2 | 0 |
| U+0E4F ๏ | 4 | 3 | 2 | 1 |
| U+0E55 ๕ | 1, 3 | 2 | 1 | 1 |

For example, the Devanagari visarga has a headline and two separate dots in this design. Representing those three parts with only two contours by retracing a line between the dots introduces an overlapping segment. In a Sora Regular test at 24 ppem, FreeType 2.12.0 rendered that join as three black pixels in monochrome.

## Reproduction and results

Run the following command on the two fully extracted release archives, first with the current data and then with the additions.

```sh
fontbakery check-universal --full-lists -c contour_count \
  NotoSansDevanagari/hinted/ttf/NotoSansDevanagari-Regular.ttf \
  NotoSansThai/hinted/ttf/NotoSansThai-Regular.ttf
```

Using FontBakery 1.1.0, the number of distinct flagged glyphs in Devanagari drops from 25 to 19. All 19 unrelated findings remain. The Thai font goes from three flagged glyphs to a pass. The same check on 16 multilingual Sora static TTFs goes from 16 warnings to 16 passes.

As a negative control, synthetic glyphs with six contours still trigger warnings at each of the nine code points and U+0023. Empty outlines at the same positions still fail.

Similar reference expansions were merged for the [Thai baht sign](https://github.com/fonttools/fontbakery/pull/3949) and [percentage symbols](https://github.com/fonttools/fontbakery/pull/4371).
