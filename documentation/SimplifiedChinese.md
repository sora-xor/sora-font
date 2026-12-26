# Sora SC · 简体中文

![Sora SC in four weights, including Pinyin, Simplified Chinese and English](../docs/sora-sc.png)

Install the [upright](../fonts/variable/SoraSC%5Bwght%5D.ttf) and [italic](../fonts/variable/SoraSC-Italic%5Bwght%5D.ttf) variable fonts, then select **Sora SC**. Both contain Sora’s Latin and Cyrillic, so you can type `早上好，Sora！` in one family. Choose any weight from 100 to 800. Regular is 400. If you installed an earlier build of the same version, replace both files together and restart open design applications.

Open the [Simplified Chinese specimen](../docs/index.html?lang=zh-CN) to try your own text. The **Glyphs** menu includes Hanzi, Pinyin and full-width punctuation. The smaller Sora family and Sora JP remain available separately for their respective writing systems.

## Coverage

- **34,184 encoded Han characters** including the entire CJK Unified Ideographs and Extension A blocks. This count includes shared and compatibility forms.
- **All 8,105 characters** in the 2013 [通用规范汉字表](https://www.unicode.org/reports/tr38/#kTGH), including all three tiers and 196 supplementary-plane characters.
- **All 6,840 distinct targets** of [Unicode 18.0 simplified variant mappings](https://www.unicode.org/reports/tr38/#kSimplifiedVariant). The family also retains 𫔕 and 𫍾 from the Unicode 17 list. These sets overlap.
- **GB 2312 and GBK** coverage includes the 7,445 and 21,791 distinct double-byte characters in Python’s respective Unicode maps. Some historical ideographs and characters from the higher CJK extensions still require other fonts.
- **Hanyu Pinyin** includes tone-marked vowels in both cases, stacked accents in `nǚ` and `lǜ`, and syllabic m and n. Both precomposed characters and combining sequences work.

The family displays the characters you type. Use a Simplified Chinese input method to enter text such as `汉字`. Typing `漢字` retains the traditional character.

## Design and typesetting

The characters in [山中日出 and 24 other drawings](../sources/extensions/hanzi.py) use Sora’s square terminals and the stem-to-bar contrast of the Latin **H**. Stacked bars in 目 and 回 get extra clearance. Other [Chinese outlines](../sources/extensions/simplified_chinese.py) are centered on the capital midline, with a little more space inside complex forms at heavy weights. The italic follows Sora’s 9° slope.

[Pinyin](../sources/extensions/pinyin.py), full-width letters and digits, and the square dots in ！ and ： come directly from Sora. The comma and full stop sit low on the left, and quotation marks, middle dots, dashes and ellipses use Chinese spacing in Han runs. Each Han character advances one em. Use OpenType `fwid` to expand `Sora 123` to full width, or `hwid` to restore the proportional forms of `Ｓｏｒａ１２３`. Vertical composition uses `vert` and `vrt2`.

### Web

The release ZIP includes a ready-to-use `Web/sora-sc.css`. Keep both WOFF2 files beside it. Each carries the entire repertoire, so avoid preloading them on pages without Chinese text. Use `lang="zh-CN"` or `lang="zh-Hans"` on Chinese passages to apply the family selectively. If you use the [webfonts](../fonts/woff2/) directly, add these rules to your stylesheet.

```css
@font-face {
  font-family: "Sora SC";
  src: url("SoraSC[wght].woff2") format("woff2");
  font-weight: 100 800;
  font-display: swap;
}
@font-face {
  font-family: "Sora SC";
  src: url("SoraSC-Italic[wght].woff2") format("woff2");
  font-weight: 100 800;
  font-style: italic;
  font-display: swap;
}
:lang(zh-CN), :lang(zh-Hans) { font-family: "Sora SC", sans-serif; }
```

## Build and verify

Install the Python 3.12 dependencies in [Building Sora](Building.md). From the repository root, run the following.

```sh
sources/build.sh --simplified-chinese
python sources/package_chinese.py
```

The first build downloads four inputs and checks their SHA-256 digests. For an offline build, put the pinned files in `.build/sc/` beforehand. Use `--serial` to reduce peak memory, or `--output DIR` to build outside the distribution folders. The optional UFO export includes the Latin, Cyrillic and Pinyin masters. The build adds the Hanzi to the compiled variable fonts.

The [packager](../sources/package_chinese.py) runs the [font checks](../sources/check_chinese.py), compares the specimen and web files, and writes `dist/SoraSC-2.100.zip` after verifying its contents. The ZIP includes both desktop fonts, both webfonts, CSS, a specimen, installation notes, license and SHA-256 checksums. When building in another folder, pass the same folder to the packager with `--fonts DIR`.

To run only the checks, use `python sources/check_chinese.py fonts/variable/SoraSC*.ttf fonts/woff2/SoraSC*.woff2`. OpenType Sanitizer validates both formats. HarfBuzz checks the Unicode and codec repertoires, glyph bounds, advances and increasing ink area at 100, 400 and 800. Additional tests cover all eight named weights and intermediate settings, accent placement, Latin kerning, full-width ligatures, vertical forms and punctuation variants. The checks compare desktop and web outlines and variation data for each style.

### Printing and copying

If an earlier PDF loses tone marks or changes the ellipsis when copied, replace both fonts, reopen the original document and export the PDF again. For web pages, refresh cached webfonts first. The new fonts preserve the encoded combining tones on `M̄ M̌ M̀ N̄`. The Chinese ellipsis `……` (U+2026 twice) stays distinct from `⋯⋯` (U+22EF twice). Unified ideographs and their lookalike radicals also have separate glyph IDs.

Use the [PDF test](../sources/check_sc_pdf.py) to print both TTF and WOFF2 samples with Chromium. It checks the fonts used for each line and compares the original text to both pypdf and PDFium output at all eight named weights and 550 in both styles.

```sh
python -m pip install playwright==1.66.0 pypdf==6.21.4 pypdfium2==5.13.0
python -m playwright install --only-shell chromium
python sources/check_sc_pdf.py --fonts fonts
```

If the original document is unavailable, the [repair tool](../sources/repair_sc_pdf.py) can recover `M̄ M̌ M̀ N̄` and `…` from an older tagged Chromium PDF. From the repository root, run `python sources/repair_sc_pdf.py original.pdf repaired.pdf` with the pypdf version above. The destination must be a new file. The tool uses the original text stored in simple Sora SC Type 3 spans and only corrects the two known mapping errors. It skips unsupported spans and rejects encrypted or signed PDFs. Check the result before distributing it. Re-exporting remains the best way to correct spacing in older PDFs, including extra spaces after lowercase tone marks.

### Platform tests

The [Word for Mac report](../output/SoraSC-2.100-Word/README.md) covers viewing and printing both DOCX formats without signing in. All four styles rendered correctly. PDFium can omit spaces around some Pinyin marks in the original Word print. The report includes a [copyable sample](../output/SoraSC-2.100-Word/SoraSC-Word-copy.pdf) and a checked, non-destructive [utility for supported Word prints](../sources/qa/sc/word/prepare_copy.py).

The [PowerPoint for Mac report](../output/SoraSC-2.100-PowerPoint/README.md) confirms face selection in all four styles and covers printing Chinese, Latin, Pinyin and rare Han characters. The [copyable slide proof](../output/SoraSC-2.100-PowerPoint/SoraSC-PowerPoint-copy.pdf) preserves spaces omitted by one or both readers in the original print. Both Office tests used read-only mode.

The [native Windows ARM64 report](../output/SoraSC-2.100-Windows-ARM64/README.md) covers Sora SC 2.100 on Microsoft Validation OS 24H2. System DirectWrite 10.0.26100.10068 rendered all 34,184 Han characters at Regular in each style and passed all 16 named faces. Four runs across two boots produced identical probe output.

The [Windows x64 report](../output/SoraSC-2.100-Windows-x64/README.md) covers the same Windows build, fonts and checks on an x86-64 CPU emulated by QEMU on this Mac. Both x64 runs produced the same output as ARM64. Both guests used system DirectWrite and ran without a network adapter.

For a free offline test on a Windows PC, extract the Windows test kit `SoraSC-2.100-windows-test.zip` from the local release folder, then double-click **Test Sora SC.cmd**. It uses system DirectWrite and opens both styles privately. The [Windows instructions](../sources/qa/sc/windows/README.md) explain how to check the results. The prebuilt executables are unsigned.

To build from source on Windows, compile the [DirectWrite test](../sources/test_sc_windows.cpp) in a Visual Studio developer command prompt with the Windows SDK. It opens a private font collection, checks the 16 named faces and rasterizes every mapped Han character at Regular in both styles.

```bat
cl /nologo /std:c++17 /O2 /MT /Fe:sc-check.exe sources\test_sc_windows.cpp
sc-check.exe fonts\variable
```

On an Android 16 test emulator, use the [Android probe](../sources/test_sc_android.py). Put JDK 17 on your path and set `ANDROID_HOME` to an SDK with platform-tools, Android 36 and build-tools 36.0.0. Run `python sources/test_sc_android.py --serial emulator-5554` with the serial from `adb devices`. Android checks font identity, Han and GBK coverage, tone placement, widths and increasing ink coverage. The test saves the two font hashes, a log and a rendered specimen.

## Sources and credits

- [Source Han Sans SC 2.005](https://github.com/adobe-fonts/source-han-sans/tree/6c709ca72d3d7c46ab42ebecc1a26e7d69595a37/Variable/TTF) supplies the main variable outlines. The [build module](../sources/build_chinese.py) pins `SourceHanSansSC-VF.ttf`. Copyright 2014–2025 Adobe, with Reserved Font Name “Source”.
- [Plangothic V2.9.5795](https://github.com/Fitzgerald-Porthmouth-Koenigsegg/Plangothic_Project/releases/tag/V2.9.5795) supplies 3,865 additional rare characters. The [supplementary drawings](../sources/extensions/rare_hanzi.py) derive Thin and ExtraBold from `PlangothicP1-Regular.ttf` and `PlangothicP2-Regular.ttf` by adjusting stroke edges with limits for narrow counters. At small sizes, Regular gives especially dense characters more room than ExtraBold. Copyright (c) 2024 by Fitzgerald P. Köeingsegg. All rights reserved.
- [Unicode 18.0 Unihan.zip](https://www.unicode.org/Public/18.0.0/ucd/Unihan.zip) supplies the character lists for selecting and checking outlines.

Sora SC is distributed under the [SIL Open Font License 1.1](../OFL.txt).
