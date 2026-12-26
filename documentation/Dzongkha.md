# Sora Dzongkha · རྫོང་ཁ

[![Dzongkha and English in Sora](../docs/sora-dzongkha.png)](../docs/index.html?lang=dz)

Select **Dzongkha** as the text language to use the local drawings. In the [bilingual specimen](../docs/dzongkha.html), type a line and switch between Dzongkha and Tibetan to see the same text in both designs. The [compact specimen](../output/Sora-Dzongkha-Compact/Try%20Sora.html) also works offline.

To explore individual letters, open [རྫོང་ཁ in the glyph browser](../docs/index.html?lang=dz) and choose **Dzongkha** under **Glyphs**. The grid shows vowels and subjoined letters on a base so you can try a complete combination.

## Using the font

The standard Sora build includes Dzongkha. For a smaller installation, choose a variable edition below. All three cover Thin through ExtraBold and matching italics. They share the Sora family name, so install only one edition at a time.

- [Dzongkha Compact](../output/Sora-Dzongkha-Compact) keeps all 798 encoded characters and all 266 localized drawings. It includes common stacks, names and loanwords. Less common stacks may be assembled from individual marks.
- [Dzongkha and Tibetan](../output/Sora-Tibetan) includes the full set of precomposed stacks. Choose it for mixed Tibetan and Dzongkha publications, extended Sanskrit sequences and liturgical text. The fixed-weight edition has this same coverage.
- [Optimized extended TTFs](../output/Sora-Dzongkha-Extended/variable) keep every original glyph and share identical contours. They occupy about 15% less disk space than the original TTFs. Both still exceed 1 MiB. See the [production report](../output/Sora-Dzongkha-Extended/QA.md) for exact sizes and test results.

For a smaller download of the extended edition, choose `Sora-Dzongkha-Tibetan-Upright.zip` or `Sora-Dzongkha-Tibetan-Italic.zip`. Each ZIP is under 1 MiB. Extract it and install the TTF inside. The files match the corresponding TTFs in the combined package byte for byte. For websites, serve the two WOFF2 files in the combined package.

For web use, keep `sora.css` next to the `woff2/` folder from the variable package. Use Unicode text in normal reading order. Set the language on the text itself and leave letter spacing at its default. This example uses the same font for Dzongkha and English.

```html
<link rel="stylesheet" href="sora.css">
<p style="font-family: Sora, sans-serif; line-height: 1.8">
  <span lang="dz">འབྲུག</span> · <span lang="en">Bhutan</span>
</p>
```

An app that omits the language tag uses Sora’s shared Tibetan forms. The default baseline distance is 1.8 em in the Dzongkha edition. This allows room for a lower vowel such as ཉུ above a high upper mark such as ཛོ. Extended Sanskrit stacks can reach beyond this range. Inspect the tallest lines and check the final setting with a Dzongkha reader.

## Design

Compare the round counters of ཆ with Sora’s lowercase o, or the long vertical of ཀ with the straight stem of H. The headline is 620 units above the baseline on a 1,000-unit em. The main verticals are slightly heavier than the horizontal bars. The shorter body leaves space for upper marks, and the lower forms of ྱ and ྲ have their own curves. The ten figures ༠༡༢༣༤༥༦༧༨༩ each take the same 676 units as a tabular Latin digit.

The [letter drawings](../sources/extensions/dzongkha_letters.py) and [figures and punctuation](../sources/extensions/dzongkha_figures.py) use a [cubic drawing pen](../sources/extensions/dzongkha_pen.py) at 100, 400 and 800. The italic applies Sora’s 9° slope to the entire column, keeping the same advances.

## Shaping and coverage

The [Dzongkha extension](../sources/extensions/dzongkha.py) adds 266 original local forms to the [shared Tibetan layout](Tibetan.md), including common stacks and combinations with the lower vowel ུ. The underlying layout, anchors, other marks and extended forms are adapted from [Noto Serif Tibetan 2.103](https://github.com/notofonts/tibetan/releases/tag/NotoSerifTibetan-v2.103) under the [SIL Open Font License](../OFL.txt).

The OpenType `tibt` script uses the [DZN language system](https://learn.microsoft.com/en-us/typography/opentype/spec/languagetags) for Dzongkha. The last `blws` lookup selects the local drawings after the shared shaping rules have formed each stack. This keeps the text searchable and leaves other Tibetan-script languages on their original forms.

## Build and test

With the [build dependencies](Building.md) installed, run the following from the repository root. Use `--dzongkha` for these editions. The separate `--tibetan` build has its own line metrics for deeper stacks.

```sh
sources/build.sh --dzongkha --variable-only --output .build/dz-proof
python sources/check.py --fonts .build/dz-proof --variable-only --dzongkha --tibetan
python sources/check_dzongkha.py --fonts .build/dz-proof --variable-only --extended
python sources/check_tibetan.py --fonts .build/dz-proof --variable-only --extended
python sources/check_spacing.py --fonts .build/dz-proof
python sources/package_dzongkha.py --fonts .build/dz-proof --variable-only
python sources/optimize_dzongkha.py --fonts .build/dz-proof --output .build/dz-extended
python sources/compact_dzongkha.py --fonts .build/dz-proof --output .build/dz-compact
python sources/package_dzongkha.py --fonts .build/dz-compact --compact
```

Remove every occurrence of `--variable-only` to include all 48 fixed-weight files. The [packager](../sources/package_dzongkha.py) writes `Sora-Dzongkha-Compact.zip`, `Sora-Dzongkha-Tibetan.zip` and, for full builds, `Sora-Dzongkha-Tibetan-Static.zip` to `dist/`. Each archive contains an OFL notice and a SHA256SUMS file. Run `shasum -a 256 --check SHA256SUMS` inside the extracted folder to verify the files.

The [desktop optimizer](../sources/optimize_dzongkha.py) writes a separate pair of native TTFs in `.build/dz-extended/variable/`. It requires matching point order, on-curve flags, absolute coordinates and variation deltas before sharing a contour. All original glyph IDs stay in the same order. New internal components follow them. The optimizer checks the saved outlines, metrics, variation data and positioning rules against the input.

A second pass compares shared and separate point lists for the light and heavy weight extremes. It omits a value only when the font engine can recover it exactly from zero or an endpoint, preserving the existing interpolation intervals. The build reopens each TTF and verifies the decoded variations and unchanged outline bytes before releasing either file. The combined package and per-style ZIP downloads retain the original TTFs.

The [compact build](../sources/compact_dzongkha.py) compares glyph selection, advances and mark positioning against the complete edition. The [release workflow](../.github/workflows/dzongkha.yml) treats FontBakery warnings as errors for compact and fixed-weight desktop fonts. The extended variable TTFs exceed FontBakery’s 1 MiB advisory even though the WOFF2 files and individual downloads fit. FontBakery measures the uncompressed desktop file. The packager checks each individual ZIP against the same size limit and verifies every decompressed byte. CI independently extracts the ZIPs and compares the TTFs to the combined release.

Use `python sources/check_dzongkha.py --extended --fonts path/to/font.ttf` for a single file. The [checks](../sources/check_dzongkha.py) cover the 112 Tibetan characters in [Unicode CLDR’s Dzongkha locale data](https://github.com/unicode-org/cldr/blob/main/common/main/dz.xml), all 266 language substitutions, interpolation and the lower ra join. Extended testing checks three upper vowels and the detached halanta on all 123 local letters and stacks.
