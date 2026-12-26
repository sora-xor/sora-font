# Proposed FontBakery contour references for Devanagari and Thai

[The patch](reference-counts.patch) adds one observed count to each of nine entries in
[FontBakery’s reference data](https://github.com/fonttools/fontbakery/blob/9a85e003d36ebfbbfe68c6d362e5db5a6434332c/Lib/fontbakery/glyphdata.py).
It preserves every existing count and leaves the
[check](https://github.com/fonttools/fontbakery/blob/9a85e003d36ebfbbfe68c6d362e5db5a6434332c/Lib/fontbakery/checks/contour_count.py)
unchanged. This is an unsubmitted upstream proposal. Stock FontBakery 1.1.0 still
reports one contour warning per Sora static TTF.

## Evidence

The hinted Regular TTFs from [Noto Sans Devanagari 2.007](https://github.com/notofonts/devanagari/releases/tag/NotoSansDevanagari-v2.007)
and [Noto Sans Thai 2.002](https://github.com/notofonts/thai/releases/tag/NotoSansThai-v2.002)
show the same constructions as all 16 Sora 2.100 multilingual static TTFs. Sora
adapts Noto designs for these scripts. The published Noto fonts provide test
inputs independent of Sora’s build.

| Unicode | Stock counts | Add | Visible construction |
| --- | --- | --- | --- |
| U+0903 ः | 2 | 3 | Headline above two separate dots |
| U+0916 ख | 1, 3 | 2 | One enclosed counter |
| U+091B छ | 2 | 1 | Open terminal |
| U+0959 ख़ | 2, 4 | 3 | A counter and a separate nukta |
| U+0967 १ | 1 | 2 | Closed eye |
| U+097F ॿ | 3 | 2 | One counter and a joined foot |
| U+0E10 ฐ | 1, 5 | 2 | Separate lower stroke |
| U+0E4F ๏ | 4 | 3 | Ring with a solid centre |
| U+0E55 ๕ | 1, 3 | 2 | Enclosed upper loop |

## Reproduce

Run from the Sora repository root with Git and the Python dependencies in
[requirements.txt](../../../requirements.txt).

```sh
python -B documentation/fontbakery/contours/verify.py
```

The test downloads the two official release ZIPs and verifies their SHA-256
digests. For offline use, pass `--archives DIR` with
`NotoSansDevanagari-v2.007.zip` and `NotoSansThai-v2.002.zip` in that directory.
Use `--fonts DIR` to test another copy of the 16 Sora static TTFs.

The test runs `contour_count` on complete fonts before and after applying the
patch to a temporary copy of FontBakery. It checks raw counts and separately
measures filled regions and counters after merging overlaps. The trial leaves
installed tools, fonts, release reports and CI untouched.

| Test | Stock | Isolated trial |
| --- | --- | --- |
| 16 Sora TTFs | 16 WARN | 16 PASS |
| Noto Sans Devanagari Regular | 25 flagged glyphs | 19 unrelated flags retained |
| Noto Sans Thai Regular | 3 flagged glyphs | PASS |
| Six contours at each revised code point and U+0023 | WARN | WARN |
| Empty glyphs at the same ten positions | FAIL | FAIL |

These results cover the contour check only. Count ranges alone cannot detect
a missing feature when another design uses that count. Sora’s separate
[ink topology check](../../../sources/fontbakery_sora.py) guards the intended
filled regions and holes.
