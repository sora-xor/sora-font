# Sora TC 2.101 · 繁體中文

[![Sora TC in four weights with regional forms and Zhuyin](../docs/sora-tc.png)](../docs/sora-tc.html)

[Try Sora TC offline](../docs/sora-tc.html) or open `Web/index.html` after extracting the ZIP. Edit the sample and adjust its weight, size, style and region.

Choose **Sora TC** for everyday Traditional Chinese and English. Both styles have eight named weights from Thin (100) to ExtraBold (800), with Regular at 400. The fonts include the original Sora Latin and Cyrillic letters, kerning, Pinyin accents and tabular figures.

| Family | Upright | Italic | Han characters |
| --- | --- | --- | ---: |
| Sora TC | [Install TTF](../fonts/variable/SoraTC%5Bwght%5D.ttf) · [Web](../fonts/woff2/SoraTC%5Bwght%5D.woff2) | [Install TTF](../fonts/variable/SoraTC-Italic%5Bwght%5D.ttf) · [Web](../fonts/woff2/SoraTC-Italic%5Bwght%5D.woff2) | 34,859 |
| Sora TC Ext | [Install TTF](../fonts/variable/SoraTCExt%5Bwght%5D.ttf) · [Web](../fonts/woff2/SoraTCExt%5Bwght%5D.woff2) | [Install TTF](../fonts/variable/SoraTCExt-Italic%5Bwght%5D.ttf) · [Web](../fonts/woff2/SoraTCExt-Italic%5Bwght%5D.woff2) | 31,046 |

Install both families for all **65,905 distinct Han characters**. This exceeds the 65,535 glyphs available in a single TrueType font. Set **Sora TC Ext** as the next fallback after **Sora TC**. In apps without configurable fallback, select just the rare characters, such as 𠀀 or 𪚥, and apply Sora TC Ext to them.

## Windows installation

For Word and other programs with **Bold** and **Italic** buttons, use **SoraTC-2.101-Windows.zip**. It gives each family four linked faces with genuine Regular (400), Bold (700), Italic and Bold Italic drawings. This follows [Microsoft’s four-style naming guidance](https://learn.microsoft.com/en-us/typography/opentype/spec/name#name-ids). The main family advertises Windows Traditional Chinese code page 950 and includes both Windows Unicode mapping formats.

1. Close the applications that use the fonts. If a 2.100 preview or a variable edition is installed, remove just **Sora TC** and **Sora TC Ext** in Windows Settings under **Personalization → Fonts**. Leave other Sora families in place.
2. Extract the ZIP and select all eight TTFs in `Desktop`. Right-click and choose **Install**. If needed, open **Show more options**.
3. Reopen the application, select Sora TC and try 臺灣 and 香港 with both style buttons. Set Sora TC Ext for 𠀀 and 𪚥 if the application cannot configure fallback. Use a language setting of Hong Kong or Macao for the regional shapes.

If your application has a continuous weight control, **SoraTC-2.101.zip** offers four variable fonts with weights from 100 to 800. Choose one complete edition per computer. The static and variable files share family names, so installing both can make style selection ambiguous.

For an application with a 9 MB per-file limit, **SoraTC-2.101-Compact.zip** has four separate faces named **Sora TC Compact**. It retains 17,673 Han characters, including the Big5, CP950 and Big5-HKSCS inventories. Choose the complete edition when rare names or historical text matter. For small text start with Regular or Medium and proof at the intended size.

安裝前請先移除舊版的 Sora TC 和 Sora TC Ext。一般 Windows 排版可用 Windows 版，解壓縮後安裝 `Desktop` 內的八個字型檔。請勿同時安裝同名字族的可變字型。如需完整的 65,905 個漢字，請選用完整版。

See the [production review](TraditionalChineseQA.md) for test results, known limitations and deployment checks.

## Try the forms

- The [Taiwan specimen](../docs/index.html?lang=zh-Hant) uses the default forms. Compare 香骨直返邊茶 in the [Hong Kong specimen](../docs/index.html?lang=zh-HK). Set the text language to Hong Kong or Macao in applications that support localized forms (`locl`). This selects regional glyphs while preserving the underlying text.
- Under **Glyphs**, try **Taiwan Han**, **Hong Kong Han**, **Bopomofo** or **Rare Taiwan Han**. The last selection exercises Sora TC Ext. Try 臺灣 and ㄊㄞˊ ㄨㄢ side by side.
- Use `fwid` for full-width ASCII, including Ｓｏｒａ１２３. Use `hwid` on those full-width characters to restore Sora’s proportional letters and figures. Vertical text uses `vert` and `vrt2` to turn brackets and other punctuation.
- Enable `chws` in horizontal text or `vchw` in vertical text to tighten adjacent brackets such as 「『臺灣』」. Centered dots and the ideographic space keep their full cell.
- Try `office` with `fwid`. The six letters occupy six cells. In vertical text, the acute tone in ㄊㄞˊ sits beside the vowel when the application supports vertical positioning. Use zero tracking for a continuous two-cell dash in 山——海.

## What is covered

Sora TC covers both the CJK Unified Ideographs block and Extension A, all 75 Bopomofo and Bopomofo Extended letters, tone marks, radicals, full-width forms and 26 Unicode variation sequences. Its repertoire includes the characters from Python’s Big5, CP950 and Big5-HKSCS mappings, [Taiwan’s 4,808 common characters](https://language.moe.gov.tw/material/info?m=9fe3ff5a-5a8c-4817-9e60-6337dd55a509) and [Hong Kong’s 5,033-entry supplementary character dataset](https://www.digitalpolicy.gov.hk/open_data/ccli/HKSCS2016.json).

The two families together cover the Taiwan, Hong Kong and Macao source references in [Unicode 18.0 Unihan](https://www.unicode.org/Public/18.0.0/ucd/Unihan.zip). Sora TC includes all 7,291 distinct targets of `kTraditionalVariant`, all of `kIRG_HSource`, `kIRG_MSource`, `kTaiwanTelegraph` and the T1–T4 references of `kIRG_TSource`. Sora TC Ext supplies the remaining Taiwan references. These are overlapping sets. Historical forms outside these inventories, private-use codes and unencoded name variants may require other fonts.

## Web use

For a website, use **SoraTC-2.101-Web.zip**. Copy its entire `Web` folder and link its `sora-tc.css`. The browser picks from 40 WOFF2 files according to the characters and styles on the page. The common upright file is about 3.75 MB and includes 5,502 Han characters, Sora Latin, Zhuyin and punctuation. A single extra character can trigger another download. Keep the filenames and stylesheet together, and serve the files with the `font/woff2` media type.

**SoraTC-2.101.zip** includes the four desktop fonts, an offline specimen and four complete WOFF2 files with their own [stylesheet](../docs/fonts/sora-tc.css). Use one package's stylesheet at a time. The complete files are large. Avoid preloading the rare or italic files for ordinary upright text. When replacing a preview on a cached site, change the asset URL or invalidate the cached files.

Use `zh-Hant` or `zh-TW` for Taiwan, `zh-HK` for Hong Kong and `zh-MO` for Macao. This example assumes the HTML file is beside the chosen stylesheet.

```html
<link rel="stylesheet" href="sora-tc.css">
<p lang="zh-Hant">臺北  Taipei　「雨停了，天晴了。」</p>
<p lang="zh-HK">香港  Hong Kong　搭小輪去尖沙咀</p>
```

## Drawings and sources

Sora’s **H** informed the flat terminals and slightly lighter crossbars in [the new drawings](../sources/extensions/tc_forms.py) for 日, 目, 田 and 中. Compare **O** with 〇 and the centered full stop 。. Each contour of the small ring is fitted separately to keep the opening clear. Full-width Latin letters and digits use Sora’s own outlines. Dense characters receive less extra weight to keep small internal spaces open. The italic follows Sora’s 9° slant.

The [Traditional Chinese extension](../sources/extensions/traditional_chinese.py) adapts [Source Han Sans TC 2.005](https://github.com/adobe-fonts/source-han-sans/releases/tag/2.005R), © 2014–2025 Adobe, with Reserved Font Name 'Source'. Additional ideographs come from [Plangothic 2.9.5795](https://github.com/Fitzgerald-Porthmouth-Koenigsegg/Plangothic_Project/releases/tag/V2.9.5795), copyright 2024 Fitzgerald P. Köeingsegg. The [rare character builder](../sources/extensions/rare_hanzi.py) derives compatible light and heavy outlines from the single-weight drawings. The fonts use the [SIL Open Font License 1.1](../OFL.txt).

## Build and check

Use the Python 3.12 environment described in [Building Sora](Building.md). From the repository root, run

```sh
sources/build.sh --traditional-chinese
python sources/package_traditional_chinese.py --unihan .build/tc/Unihan.zip
python sources/package_tc_web.py
python sources/package_tc_windows.py --compact --unihan .build/tc/Unihan.zip
(cd dist && shasum -a 256 -c SoraTC-2.101*.zip.sha256)
```

The [source loader](../sources/build_traditional_chinese.py) verifies SHA-256 digests. For offline builds, cache `SourceHanSansTC-VF.ttf`, `Unihan.zip`, `PlangothicP1-Regular.ttf` and `PlangothicP2-Regular.ttf` in `.build/tc/`. Pass `--serial` to limit peak memory or `--output DIR` to build outside the release directories. Use `--fonts DIR` when packaging a separate build.

Packaging runs OpenType Sanitizer and HarfBuzz on all eight files, checks the style names and metrics, compares the desktop and web outlines and variation data, and verifies the ZIP before replacing it. The adjacent `.zip.sha256` file contains the archive checksum. To check an individual file without packaging, run `python sources/check_traditional_chinese.py 'fonts/variable/SoraTC[wght].ttf'`.
