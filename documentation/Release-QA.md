# Sora 2.100 with cuneiform

## Release scope

Use [the variable archive](https://github.com/sora-xor/sora-font/releases/download/cuneiform-v2.100/Sora-Cuneiform-Variable.zip) for desktop applications with variable font support. The [full archive](https://github.com/sora-xor/sora-font/releases/download/cuneiform-v2.100/Sora-Cuneiform.zip) adds static TrueType and OpenType fonts, WOFF2 files and an offline tester. Install one edition and format at a time. The dedicated family shares the Sora name with the multilingual and core distributions.

The release maps **2,225 characters in each of 52 files**. All 1,638 cuneiform signs are present in both styles and all eight weights. The updated Latin and Cyrillic base adds 60 letters used by the tester and supports positioning of combining accents.

## Sign review

The [review](https://github.com/sora-xor/sora-font/blob/cuneiform-v2.100/documentation/CuneiformReview.md) records 268 revised drawings across six character sets. The [comparison sheet](https://github.com/sora-xor/sora-font/blob/cuneiform-v2.100/documentation/Sora-Cuneiform-Changes.png) shows eight examples. The [sign index](https://github.com/sora-xor/sora-font/blob/cuneiform-v2.100/documentation/CuneiformIndex.tsv) identifies each revision and links every character to its Unicode chart. Copies of all three are included in each ZIP.

Sora uses normalized forms. The historical review included selected comparisons with hand copies. Regional and period variants remain outside this edition. There has been no independent specialist sign-off.

## Release checks

| Check | Result |
| --- | --- |
| Fonts | OpenType Sanitizer, metadata, coverage and HarfBuzz shaping passed on all 52 files. The variable tests covered the eight weights from 100 through 800 plus 375 and 625. Each sign has a distinct glyph ID, visible ink and a positive advance. |
| [FontBakery](https://github.com/sora-xor/sora-font/releases/download/cuneiform-v2.100/Sora-Cuneiform-FontBakery.md) | The universal profile on the two variable desktop fonts reported 197 passes, 37 skipped checks, six informational results and two size warnings. No failures or errors. |
| Geometry | Compared 88,452 sign instances against the reviewed drawings across all 32 static desktop fonts and 11 weights in each variable style. Four empty CFF contours were removed. All other cuneiform contours and advances matched. |
| Accent handling | Checked 32,234 decomposed spellings and 568 soft-dotted bases across both variable styles, including intermediate weights. |
| Native rendering | Core Text on macOS 27.3 rendered all 1,638 signs in each of the 34 desktop fonts without fallback. No system font was installed. |
| Offline tester | Chromium 151, Firefox 162 and WebKit 27.2 checked the standalone and unpacked testers. All six sign grids, keyboard navigation, both WOFF2 downloads and the license passed. Chromium also confirmed that Sora rendered the characters in every menu. |
| Reading proof | The [bilingual reader](https://github.com/sora-xor/sora-font/releases/download/cuneiform-v2.100/Gilgamesh-Sora.html) passed layout checks at 320, 390, 768, 881 and 1100 pixels. The tagged, single-page PDF embeds three Sora styles. All 97 Akkadian signs and the eight English lines survived text extraction. Word spacing and restorations are editorial. |
| Packaging | Both ZIPs passed integrity and contents checks. The extracted fonts match the validated files. Packaging the variable-only and full builds produced identical desktop ZIPs. |

## Deployment notes

The two variable desktop TTFs are about 1.2 MiB each. FontBakery flags their size above its 1 MB recommendation. For websites, use the compressed variable WOFF2 files in the full archive. They are 494 KiB upright and 513 KiB italic.

The results apply to the dedicated cuneiform archives identified below. The larger multilingual build follows a separate release process. Native Windows Office and Safari application testing remain outside this pass. WebKit was tested through Playwright.

## SHA-256

Download the [checksum file](https://github.com/sora-xor/sora-font/releases/download/cuneiform-v2.100/Sora-Cuneiform-SHA256SUMS) alongside the release assets. Run the command below in that folder to verify all nine files. The hashes of the fonts and specimens are also listed here.

```sh
shasum -a 256 -c Sora-Cuneiform-SHA256SUMS
```

```text
792f180bafbf916cc579796c5189b49ff0223f2a27315589209c72c371c757e5  Gilgamesh-Sora.html
5b3b556df018773df49ef4a43800349191ba90892f8b2f007aa582d1cca99e2d  Sora-Cuneiform-Variable.zip
b9c355daf8b0b96272eab32a7cff68f989988719bd342852bc2254817c56b1ec  Sora-Cuneiform.html
f760e7b8c570ce923eb2c26121d857486ec64fa4026be053bf20d4ab054efd04  Sora-Cuneiform.zip
31b0f54daa763e46ca650b8b9928f9f871c2d6b7b0130acb0e8c06afca21a717  Gilgamesh-Sora.pdf
b66cd01fb1011476e67bde9cf07ed37de6b3b96bdbf44973a8f9412a08c19383  Gilgamesh-Sora.png
```
