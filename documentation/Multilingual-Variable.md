# One variable Sora family

Use this kit when a document mixes writing systems and needs one family name.
The two desktop fonts each contain all 4,349 characters and the full weight
range from 100 to 800. Choose **Sora** for both styles. Install only one
edition at a time because the family and style names are unchanged.

For a website, copy the WOFF2 files in `fonts/`, `sora.css` and `OFL.txt`,
keeping the same folder structure. Use language tags to select localized
forms. The browser selects the required files by Unicode range.

```html
<link rel="stylesheet" href="sora.css">
<style>body { font-family: "Sora", sans-serif; }</style>
<p lang="ba">Башҡорт теле</p>
<p lang="dz">རྫོང་ཁ།</p>
<p lang="ur" dir="rtl">نیلا آسمان</p>
```

The optional `sora-marks.css` reuses the same downloads to keep punctuation
and isolated combining marks with their surrounding script. The archive's
README includes examples. For applications that cannot use CSS or supply
language tags, the two full WOFF2s in `Sora-Multilingual-Variable.zip` keep
all characters in one file per style.

## Build and verify

The [main build](Building.md#multilingual-release) packs the variable
TrueTypes automatically before creating the full WOFF2s. The optional
kit below combines those same desktop files with webfonts loaded by
Unicode range. Use the project's Python environment from the repository root.

```sh
python sources/package_sora_variable.py --reference dist/Sora-Multilingual-Variable.zip
```

The command writes `Sora-Single-Family-Variable.zip` and `delivery.json`
under `dist/Sora-Single-Family-Variable/`. It validates the input checksums
and repacks older inputs. Processing the optimized release again preserves
both desktop files byte for byte. It compares every positioning record, variation tuple
and interpolation mask. All other desktop tables must be byte-identical
apart from the font checksum. The web build verifies character coverage,
shaping, language records, CSS ranges and file sizes.

FontBakery Universal checks the size of **each file**. The standard 1 MiB
warning remains on each complete desktop font. Even the TrueType outlines
alone exceed the limit. Every individual web download must pass the stock
size check. The combined size of a page can exceed 1 MiB when it uses
several scripts or both styles.

To repeat the desktop audits, extract the kit to `kit/` and run these
commands from the repository root.

```sh
fontbakery check-universal --skip-network --full-lists --loglevel INFO \
  --error-code-on FAIL --json universal.json kit/fonts/variable/*.ttf
fontbakery check-profile sources/fontbakery_sora_release.py --skip-network \
  --full-lists --loglevel INFO --error-code-on WARN --json sora.json kit/fonts/variable/*.ttf
```

The project's [Sora desktop profile](../sources/fontbakery_sora_release.py)
uses a 6 MiB warning threshold, a per-file growth budget and checks of
the multilingual repertoire and letter shapes. Keep its results separate
from Universal. Neither profile changes the files.
