# SORA typeface

[Sora JP 2.100 ・ 日本語の見本とダウンロード](#sora-jp-2100) · [Sora Cuneiform 2.100 ・ Specimen and downloads](#sora-cuneiform-2100)

![Sample](https://raw.githubusercontent.com/sora-xor/sora-font/master/docs/sample.png)
![Sample](https://raw.githubusercontent.com/sora-xor/sora-font/master/docs/sample-italic-2.png)

SORA is a typeface family commissioned for the [SORA](https://sora.org/) decentralized autonomous economy as a custom solution for branding and interface design. SORA, meaning sky in Japanese, is focused on empowering projects that benefit society by delivering new goods and services. The SORA typeface was designed to capture the spirit and heritage of SORA and is highly optimized for user interfaces. The outcome is a type family with cues of low-resolution aesthetics and early screen typography but without nostalgia, as every decision was considered towards the crisp digital environment of today. The particularly big x-height combined with evidently generous counters turns the family into a convenient tool for app and web interfaces, where clarity and effectiveness at any size is an imperative. Therefore giving us a neutral, yet distinctive, sans serif typeface with excellent legibility across various mediums.

The SORA typeface is an open-source project and available for download and use following the Open Font License (OFL).

## Sora 2.100 multilingual Windows review

The [lightweight edition](lightweight/README.md) offers eight static weights and matching italics below 1 MiB per file. Install both desktop families for all 4,349 characters. Each lightweight webfont covers the full repertoire. Use the original `fonts/` edition for continuous weights or a single desktop family.

Start with the [Windows TODO](TODO.md). This checkout includes all 34 desktop fonts, 18 webfonts and the [checksums](documentation/Multilingual.sha256) of the tested build. Each file covers 4,349 code points. To check WPF and Win32 Edit, open Windows PowerShell in the repository root and run

```powershell
powershell.exe -NoProfile -STA -File .\sources\check_multilingual_windows.ps1
```

The [Hebrew guide](documentation/Hebrew.md) covers pointed text and cantillation. The [build and QA instructions](documentation/Building.md) cover the multilingual package, Cyrillic stress marks and browser checks. Keep locally rebuilt fonts separate from the Windows test set.

## Sora JP 2.100

[**Interactive specimen ・ 試し書き**](https://sora-xor.github.io/sora-font/jp.html) · [**Kana chart ・ かな一覧**](https://sora-xor.github.io/sora-font/kana.html)

[![Sora JP specimen showing English, kanji, hiragana and katakana at different weights and in both widths](docs/sora-jp-social.png)](https://sora-xor.github.io/sora-font/jp.html)

Sora JP pairs Sora’s Latin and Cyrillic with original full-width and half-width kana and 30,290 Han characters. Both upright and italic support weights from 100 to 800.

| Download ・ ダウンロード | What’s included |
| --- | --- |
| **[Desktop and complete webfonts](https://github.com/sora-xor/sora-font/releases/download/jp-v2.100/SoraJP-2.100.zip)** · 60 MiB | Two variable TTFs, full WOFF2s, printable specimens and an offline kana chart |
| **[Optimized web package](https://github.com/sora-xor/sora-font/releases/download/jp-v2.100/SoraJP-2.100-Web.zip)** · 32 MiB | CSS and WOFF2s that load kana and 2,965 common kanji in about 2 MiB per style, with additional kanji on demand |

デスクトップ版は、`Desktop` フォルダー内のフォントを両方インストールしてください。`Kana.html` を開くと、全角と半角の字形を比較できます。

[Japanese guide](documentation/Japanese.md) · [Printable kana chart](docs/sora-jp-kana.png) · [Release notes and checksums](https://github.com/sora-xor/sora-font/releases/tag/jp-v2.100)

## Sora Cuneiform 2.100

Sora Cuneiform includes 1,638 cuneiform characters in every weight from Thin to ExtraBold, in upright and italic. The family also supports Latin and Cyrillic.

[**Download variable fonts**](https://github.com/sora-xor/sora-font/releases/download/cuneiform-v2.100/Sora-Cuneiform-Variable.zip) · [**Download all formats**](https://github.com/sora-xor/sora-font/releases/download/cuneiform-v2.100/Sora-Cuneiform.zip) · [Release notes](https://github.com/sora-xor/sora-font/releases/tag/cuneiform-v2.100)

Choose the two variable TTFs for most desktop apps. The full package also includes static TTF and OTF files, WOFF2 webfonts and an offline tester. These fonts use the Sora family name. Remove older Sora installations first and install one format at a time.

![Sora’s cuneiform specimen](docs/sora-cuneiform.png)

- [Read the opening eight lines of Gilgamesh in Akkadian and English](output/pdf/Gilgamesh-Sora.pdf) or [download the standalone reader](https://github.com/sora-xor/sora-font/releases/download/cuneiform-v2.100/Gilgamesh-Sora.html).
- [Download the offline tester](https://github.com/sora-xor/sora-font/releases/download/cuneiform-v2.100/Sora-Cuneiform.html) and open it in a browser to browse the signs or try your own text.
- [Explore the sign index](documentation/CuneiformIndex.tsv) and [review the 268 revised drawings](documentation/CuneiformReview.md).
- [Build and test this edition](documentation/Cuneiform.md#build-and-test) or [read the release checks](documentation/Release-QA.md).

The [SIL Open Font License 1.1](OFL.txt) covers the fonts. The [design notes](documentation/Cuneiform.md#design-and-sources) credit the source drawings. The older beta files under `fonts/ttf/v2.1beta/` are archival and excluded from the downloads.

## Currently available styles

| Name                 | Weight class
| -------------------- | ----------------
| Thin                 | 100
| Thin Italic          | 100
| ExtraLight           | 200
| ExtraLight Italic    | 200
| Light                | 300
| Light Italic         | 300
| Regular              | 400
| Italic               | 400
| Medium               | 500
| Medium Italic        | 500
| SemiBold             | 600
| SemiBold Italic      | 600
| Bold                 | 700
| Bold Italic          | 700
| ExtraBold            | 800
| ExtraBold Italic     | 800

SORA is also available as a variable font.
