# Sora Multilingual under 1 MiB per font

Use the [main production release](Building.md#multilingual-release) for one desktop family with all 19 scripts, continuous weights or TrueType files. Choose `Sora-Multilingual-Lightweight.zip` when each file needs to fit within 1 MiB. It offers eight static weights from Thin to ExtraBold, all with matching italics.

## Desktop

Install matching styles from both folders under `fonts/otf/`. The two families together cover all 4,349 Unicode code points. They share Latin, Cyrillic, Armenian and common punctuation.

| Choose this family | For text in these scripts |
| --- | --- |
| Sora Text | Khmer, Thai, Myanmar, Bengali, Devanagari, Arabic, Hebrew, Thaana, Ethiopic, Georgian, cuneiform, Proto-Cuneiform, Ugaritic and Old Persian |
| Sora Inner Asia | Tibetan, including Dzongkha, and traditional Mongolian, including Manchu |

Apply the same family to a passage and its punctuation so the layout engine can position them together. Automatic fallback varies by application.

## Web

Each of the 16 WOFF2 files contains the complete character set. Copy `sora.css`, `fonts/woff2/` and `OFL.txt` together. Load one Sora stylesheet at a time.

```html
<link rel="stylesheet" href="sora.css">
<p lang="km" style="font-family: Sora, sans-serif">ភាសាខ្មែរ</p>
```

Open `Specimen.html` from the extracted archive to check all styles offline. The example page loads every style. An ordinary page downloads only those it uses.

## Build and check

Use the [project environment](Building.md) and the complete OTFs in `fonts/otf/`. The packager checks the retained desktop drawings, advances and shaping against those originals. It compares each decompressed webfont table with the corresponding complete OTF and runs the OpenType Sanitizer and FontBakery's standard size check on every font.

```sh
python sources/package_multilingual_lightweight.py --fonts fonts --output dist --jobs 2
(cd dist && shasum -a 256 -c Sora-Multilingual-Lightweight-SHA256SUMS)
kit=$(mktemp -d)
unzip -q dist/Sora-Multilingual-Lightweight.zip -d "$kit"
(cd "$kit" && shasum -a 256 -c SHA256SUMS)
for family in SoraText SoraInnerAsia; do
  fontbakery check-universal --skip-network --error-code-on WARN "$kit/fonts/otf/$family/"*.otf
done
```

With Playwright and Chromium installed as in the [multilingual browser checks](Building.md#multilingual-release), run the offline specimen test.

```sh
node sources/check_multilingual_browser.cjs dist/Sora-Multilingual-Lightweight.zip
```
