# Sora JP ・ 日本語

[![Sora JP in upright and italic at four weights, with full-width and half-width Japanese](../docs/sora-jp.png)](https://sora-xor.github.io/sora-font/jp.html)

Install the [upright](../fonts/variable/SoraJP%5Bwght%5D.ttf) and [italic](../fonts/variable/SoraJP-Italic%5Bwght%5D.ttf) variable fonts and choose **Sora JP**. Both contain Sora’s Latin and Cyrillic, so you can set mixed text in one family. The weight range runs from Thin (100) to ExtraBold (800). Regular is 400.

The Japanese faces are separate from the smaller Sora fonts. The [kana chart](https://sora-xor.github.io/sora-font/kana.html) shows the same letters in both widths as you change the weight or switch to italic. The [specimen](https://sora-xor.github.io/sora-font/jp.html) loads the fonts on demand. Use the arrows to compare `Sora 空` and `そら・ソラ・ｿﾗ`, or enter Japanese text directly.

## インストールと使い方

Desktop フォルダー内の 2 つの TTF ファイルをインストールして、アプリで「Sora JP」を選択します。標準のウェイトは 400 です。半角カタカナは「ｿﾗ」のように直接入力できます。ひらがなや漢字を半角にする場合は、OpenType の半角字形（`hwid`）を有効にしてください。縦書きに対応したアプリでは、長音符やかぎ括弧の向きが自動で変わります。

## Character coverage

- **Kanji** — 30,290 encoded Han characters, including the 13,109 distinct kanji in the union of JIS X 0208, X 0212 and X 0213. This covers the Jōyō and Jinmeiyō lists, including uncommon forms such as 𠮟. Examples of name forms include 髙, 﨑 and 𠮷.
- **Kana** — All assigned characters in the Hiragana and Katakana blocks, all 16 Katakana Phonetic Extensions, and U+FF61–FF9F. The font includes spacing and combining dakuten and handakuten, and 24 additional JIS base-and-mark combinations.
- **Supplementary kana** — The nine small letters in the [Small Kana Extension](https://www.unicode.org/charts/PDF/U1B130.pdf) and 12 historical letters and digraphs at U+1B000–1B001 and U+1B11F–1B128. See the [Kana Supplement](https://www.unicode.org/charts/PDF/U1B000.pdf) and [Kana Extended-A](https://www.unicode.org/charts/PDF/U1B100.pdf) charts.
- **Variants** — 14,788 Unicode variation sequences, including 14,683 Adobe-Japan1 ideographic sequences. Applications must support variation selectors to show variants such as 葛󠄀 and 葛󠄁. The `jp78`, `jp83` and `jp90` features provide earlier JIS forms. Vertical forms use `vert` and `vrt2`.

The coverage target is modern Japanese. Hentaigana and some rare registry or manuscript variants may still need another font.

## Full and half widths

A full-width character advances one em. Each half-width katakana, punctuation character or voicing mark advances half an em. For example, `ｶﾞ` consists of two half-width characters. To change widths without editing the underlying text, enable one OpenType feature at a time.

| Input | Setting | Result |
| --- | --- | --- |
| そら 空 ソラ | `hwid` | Half-em hiragana, kanji and katakana |
| ﾃﾞｻﾞｲﾝ | `fwid` | デザイン, with the voiced pairs combined |
| Sora 123 | `fwid` | Full-width Sora letters and figures |

The vertical features also cover half-width punctuation, small kana and the long vowel mark. In vertical text, 〱 and 〲 each take two cells, including when entered as 〳〵 or 〴〵.

## Web deployment

Choose one web package and copy its entire `Web` directory to the site. Use the `sora-jp.css` file from that directory. It declares both styles and selects Sora JP for Japanese text.

| Package | How a browser loads each style |
| --- | --- |
| `SoraJP-2.100-Web.zip` | About 2 MiB for kana, Latin, Cyrillic, symbols and all 2,965 JIS level 1 kanji. Other kanji load on demand in up to 18 additional files. |
| `SoraJP-2.100.zip` | One complete file of about 12–13 MiB for sites that need the full repertoire available at once. This package also includes the desktop fonts. |

```html
<link rel="stylesheet" href="/Web/sora-jp.css">
<p lang="ja">青い空の下で、ソラと歩く。</p>
<p lang="ja" style="font-feature-settings: 'hwid' 1">そら・ソラ</p>
```

Keep the original filenames and serve WOFF2 files as `font/woff2`. Avoid preloading all the files. If the fonts live on another origin, configure that server to allow requests from the site. Deploy updates in a versioned directory if you use long cache lifetimes.

Both packages support the same characters, variation sequences and widths. The [kana chart](https://sora-xor.github.io/sora-font/kana.html) uses two smaller subsets under `docs/fonts/kana/` with only the characters needed for that specimen. The desktop ZIP embeds these subsets in `Kana.html` so the preview works offline.

## Design and source

![Sora JP hiragana and katakana drawings in full and half widths](../docs/sora-jp-kana.png)

Each of the 48 hiragana and 48 katakana bases has an original design. The round bowls of の and る echo Sora’s Latin o, the sweep of リ follows the turn of J and the middle dot uses Sora’s square period. The kana sit on the optical center of Sora’s capitals. Italic follows the same 9° angle as Latin.

The [drawing pen](../sources/extensions/kana_pen.py) fits the stroke paths to each width before adding weight. At Regular, a typical vertical stroke measures 91 units in a full em and 70 in a half em. This keeps narrow kana readable beside Sora. The hiragana drawings from [あ to と](../sources/extensions/hiragana_a.py) and [な to ん](../sources/extensions/hiragana_b.py), [katakana](../sources/extensions/katakana.py) and [historical forms](../sources/extensions/historic_kana.py) share three masters at 100, 400 and 800. The [kana builder](../sources/extensions/sora_kana.py) places voicing marks, adjusts small letters and positions vertical forms. Half-width kanji share the corresponding full-width outlines.

The [Japanese extension](../sources/extensions/japanese.py) adapts kanji and other symbols from [Noto Sans CJK JP 2.004](https://github.com/notofonts/noto-cjk/tree/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans). © 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'. Sora JP is distributed under the [SIL Open Font License 1.1](../OFL.txt).

## Build and verify

Install the Python 3.12 dependencies in [Building Sora](Building.md). From the repository root, the following commands rebuild both styles, validate them and refresh the local specimen.

```sh
sources/build.sh --japanese
python sources/package_japanese.py --update-site
python sources/package_japanese_web.py
(cd dist && shasum -a 256 -c SoraJP-*.zip.sha256)
```

The first build downloads the [pinned Japanese source](../sources/build_japanese.py) and checks its SHA-256 digest. For offline builds, place that file at `.build/jp/NotoSansCJKjp-VF.ttf` first. Use `--serial` for lower peak memory. The default build writes both formats to `fonts/` and copies the full webfonts to `docs/fonts/`. Packaging writes a versioned ZIP and a checksum file to `dist/`. The ZIP includes both TTFs and WOFF2s, a stylesheet, usage notes, the license, printable samples, an offline chart and a `SHA256SUMS` manifest.

The [web packager](../sources/package_japanese_web.py) builds the optional on-demand ZIP. It verifies that every character appears in one file per style, keeps variation sequences with their base characters and checks both widths against the original glyphs.

For an isolated build, pass `--output .build/check-jp` to the build and `--fonts .build/check-jp --output .build/jp-dist` to each packager. Omit `--update-site` to keep the site unchanged. The [Japanese workflow](../.github/workflows/japanese.yml) runs targeted FontBakery checks on both styles and verifies both archives.

To run just the font checks, use `python sources/check_japanese.py fonts/variable/SoraJP*.ttf fonts/woff2/SoraJP*.woff2`. The checks derive the JIS kanji sets from Python’s EUC-JP and Shift_JIS-2004 codecs. They run OpenType Sanitizer and use HarfBuzz to verify widths, voicing, vertical layout, selector forms and weight changes. They compare the compiled kana outlines and weight deltas with the original drawings. Packaging also compares each desktop and web pair and tests the preview fonts. Reference data is available from [Unicode Unihan](https://www.unicode.org/reports/tr38/) and the [Ideographic Variation Database](https://www.unicode.org/ivd/).
