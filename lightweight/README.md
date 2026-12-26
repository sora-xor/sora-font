# Sora 2.102 lightweight edition

The desktop edition pairs two families at each of eight weights, upright and italic. Together they contain all 4,349 Unicode characters and all 11,099 glyphs of the corresponding [full OTF](../fonts/otf/). The largest desktop file is 1,021,712 bytes. The largest webfont is 979,892 bytes.

## Windows

For a private rendering test without installing fonts, open Windows PowerShell at the repository root and run

```powershell
powershell.exe -NoProfile -STA -File .\sources\check_multilingual_windows.ps1 -Lightweight
```

The [Windows checklist](../TODO.md#windows-testing-for-the-lightweight-edition) describes the 16 paired proofs. To use the fonts in an editor, install both families and select the appropriate family for each passage, including punctuation and combining marks. Automatic fallback varies by app.

| Family | Choose it for | Characters |
| --- | --- | ---: |
| [Sora Text](otf/SoraText/) | Hebrew, Arabic, Urdu, Thaana, Devanagari, Bengali, Burmese, Thai, Khmer, Georgian, Ethiopic, cuneiform, proto-cuneiform, Ugaritic and Old Persian | 3,967 |
| [Sora Inner Asia](otf/SoraInnerAsia/) | Tibetan, Dzongkha, Mongolian and Manchu | 1,102 |

Both families include Latin, Cyrillic and Armenian. For one family that handles every script automatically, continuous weights, or hinted static TrueTypes, use the [full edition](../fonts/).

## Web

Open [Specimen.html](Specimen.html) locally to see the fonts. Deploy [sora.css](sora.css), [woff2/](woff2/) and [OFL.txt](OFL.txt) together. Use the family name `Sora`. Each of the 16 static WOFF2 files carries all 4,349 characters and the full layout tables of its source OTF. Keep language and direction attributes on the text.

## Verification

FontBakery 1.1.0 ran Universal offline with warnings treated as errors. All 32 desktop fonts passed the 1 MiB file size check. All 16 webfonts passed that check separately.

| Desktop family | Pass | Info | Skip | Warn | Fail | Error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sora Text | 1,122 | 48 | 682 | 0 | 0 | 0 |
| Sora Inner Asia | 1,106 | 48 | 698 | 0 | 0 | 0 |

All 191,936 outline comparisons and 35,472 shaping comparisons passed. Both families match the full font for the 25 shared vertical punctuation alternates. The Windows rendering checks remain open.

The [manifest](SHA256SUMS) covers all 48 binaries. The [checker](../sources/check_multilingual_lightweight.py) compares the two desktop families to each source OTF, including unencoded alternates, outlines, advances, line metrics and shaping. It also checks every decompressed webfont table against the source, accounting for the WOFF2 checksum and compression flag.

FontBakery Universal checks the two OTF families separately with its default size limit. Its contour-count heuristic applies only to static TrueType. The full desktop files still have 34 size and 16 contour-count warnings. See the [full edition review](../documentation/Building.md#multilingual-release) for the drawings and coverage those files preserve.

With the [build environment](../documentation/Building.md) active, run these checks from the repository root.

```sh
python sources/check_multilingual_lightweight.py
for family in SoraText SoraInnerAsia; do
  fontbakery check-universal --skip-network --error-code-on WARN "lightweight/otf/$family/"*.otf
done
```

To reproduce the edition in a separate directory, run `python sources/package_multilingual_lightweight.py --output .build/lightweight`. To test the checked-in specimen with Playwright and Chromium, run `node sources/check_multilingual_browser.cjs lightweight` after the [browser setup](../documentation/Building.md).
