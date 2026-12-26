# Sora Urdu 2.102 release review

This review covers the compact **Sora Urdu** distribution built with `--urdu`. The main multilingual family has its own metrics. [Compare platform samples](urdu-platforms/index.html), [try the offline tester](../output/Sora-Urdu/Sora-Urdu.html) or see the [installation guide](Urdu.md).

## Android 9 through 16

[Compare native samples side by side](urdu-platforms/index.html#android-variable) or select a release below to open its full-size specimen. All ARM64 emulators ran the same [test APK](../sources/qa/urdu/android/README.md#test-only-the-variable-pair-on-android-8-through-16). Its only fonts were the upright and italic variable TTFs, byte-for-byte identical to the files in `dist/Sora-Urdu.zip`. The app used standard Android text views without a layout helper, XML family or custom line height.

**All 30,240 views matched their unclipped references pixel for pixel.** Ink stayed inside the text box in all 1,440 two-line scans. All 7,380 shaping runs passed the spacing check against HarfBuzz. The tests covered ten weights per style, including 375 and 625. Each setting ran at 16, 24, 40 and 100 px with Android’s default font padding and with padding disabled.

| Android | Views passed | Two-line scans passed | Runs passed | Largest difference at 1,000 px |
| --- | ---: | ---: | ---: | ---: |
| [9 · API 28](urdu-platforms/android-api28.png) | 3,360 | 160 | 820 | 0 px |
| [10 · API 29](urdu-platforms/android-api29.png) | 3,360 | 160 | 820 | 0 px |
| [11 · API 30](urdu-platforms/android-api30.png) | 3,360 | 160 | 820 | 0.113 px |
| [12 · API 31](urdu-platforms/android-api31.png) | 3,360 | 160 | 820 | 0.113 px |
| [12L · API 32](urdu-platforms/android-api32.png) | 3,360 | 160 | 820 | 0.113 px |
| [13 · API 33](urdu-platforms/android-api33.png) | 3,360 | 160 | 820 | 0.113 px |
| [14 · API 34](urdu-platforms/android-api34.png) | 3,360 | 160 | 820 | 0.113 px |
| [15 · API 35](urdu-platforms/android-api35.png) | 3,360 | 160 | 820 | 0.113 px |
| [16 · API 36](urdu-platforms/android-api36.png) | 3,360 | 160 | 820 | 0.113 px |

The Android 9–11 test measures whole runs. Android 9 and 10 rounded individual advances to whole pixels and Android 11 retained fractional advances. On Android 12–16 the comparison also includes individual glyph positions. All 36,720 glyphs on those releases matched their expected IDs and source fonts, with no fallback. The spacing tolerance was 2 px at 1,000 px throughout. All 7,380 runs also matched the corresponding native measurements from 2.101 exactly.

The Android 12L image reports Android 12 and API 32. The totals count each API level once. The [Google APIs check](#android-16-google-apis) independently confirmed the Android 16 row.

The test host was under heavy load. We extended the system process timeout on the temporary Android 14–16 emulators. On Android 14 we also limited repeated system restarts after network service failures and used airplane mode with Wi-Fi off. We discarded all interrupted runs. The fonts, layout settings and acceptance thresholds stayed the same. Physical handsets and manufacturer-specific builds remain untested.

### Android 16 Google APIs

**Passed on API 36, Google APIs ARM64 revision 7**, build `BE2A.250530.026.F3` (`13894323`). After the earlier startup timeouts, we used a fresh emulator with four virtual CPUs, 4 GB of RAM and a 600-second system process timeout. We waited for Android to finish booting, confirmed Google Play services was installed and verified the installed APK against the one used on the Android Open Source Project (AOSP) image.

All 3,360 views, 160 two-line scans and 820 shaping runs passed. All 6,120 glyphs matched their expected IDs and source fonts. The largest position difference from HarfBuzz was 0.113 px at 1,000 px. The complete measurement report and [rendered sample](urdu-platforms/android-api36.png) were byte-for-byte identical to their AOSP counterparts. The 2.102 variable fonts needed no changes.

## Android 8.0 and 8.1

Use the [standard variable files](../output/Sora-Urdu/variable/) in a normal Android `TextView`. Version 2.102 keeps both slants and the continuous 100–800 weight range. The [Kotlin example](Urdu.md#fitting-marked-words-on-mobile) uses the same font loader as the tests.

The [native test](../sources/qa/urdu/android/README.md#test-only-the-variable-pair-on-android-8-through-16) loaded only the upright and italic variable TTFs as assets on two ARM64 Android emulators. The APK contained no static fonts or XML font family. The same tests ran on 2.101 and 2.102. Each row describes one emulator and one version.

| Android | Sora Urdu | Clipped views out of 3,360 | Incorrect run widths out of 820 | Two-line layouts passing |
| --- | --- | ---: | ---: | ---: |
| 8.0 · API 26 | 2.101 | 22 | 405 | 160 / 160 |
| [8.0 · API 26](urdu-platforms/android8-variable-sample.png) | **2.102** | **0** | **0** | **160 / 160** |
| 8.1 · API 27 | 2.101 | 22 | 405 | 160 / 160 |
| [8.1 · API 27](urdu-platforms/android81-variable-sample.png) | **2.102** | **0** | **0** | **160 / 160** |

Each style ran at weights 100, 200, 300, 375, 400, 500, 600, 625, 700 and 800. The pixel comparisons covered 16, 24, 40 and 100 px with Android's default padding and with padding disabled. In 2.101, Thin lost pixels in 18 cases. ExtraLight lost pixels in four more at 16 px. In 2.102, every view matched its unclipped reference pixel for pixel. Both releases of Android returned an exact match to the reference width in every 2.102 run at 1,000 px. The verifier retains the original two-pixel tolerance.

[![Android 8.0 comparing the 2.101 and 2.102 variable fonts at matching weights](urdu-platforms/android8-variable.png)](urdu-platforms/android8-variable.png)

### What changed inside the fonts

* **Connected letters.** Removing the redundant `avar` table keeps the weight axis linear on Android 8. This alone corrected all 405 width errors, while the original Thin clipping remained. The upright Medium sample **مسلسل** now measures 2,943 px at 1,000 px, down from 3,135 px.
* **Word edges.** Explicit `gvar` point adjustments keep the hinted renderer from applying width changes twice. The upright Thin sample **پٍ** at 100 px went from losing one pixel to having six pixels clear on the right in the Android 8.0 diagnostic.
* **Spaces.** The fonts retain `HVAR` for variable advances, including glyphs without outlines. An intermediate test build without it lost one unit per space at weight 625. The final files reproduced the full width of **ٹھنڈی ہوا چل رہی ہے۔** and the spaced vowel tests in both styles.

On the reference HarfBuzz engine, all 38,850 glyph advances and all 73,080 shaped samples matched 2.101 across both styles and 15 weights. Android 8 exposes run widths through `Paint.getRunAdvance`. Those widths alone cannot verify the individual glyph IDs or exclude fallback. The pixel comparisons test clipping independently.

## Vertical metrics retained from 2.101

In 2.100 the first vowel in **خُشکی** could extend 24 pixels above a two-line Android layout at 100 px. In the stress pair **فُّببب** and **پٍ**, the losses reached 56 pixels at the top and 13 at the bottom. Increasing the distance between baselines left the first and last edges unchanged. A slanted stroke could also cross the right edge of a heavy italic text view.

Version 2.101 puts the fix in the fonts. Each file has the same vertical limits for the outline bounds, horizontal header, typographic metrics and Windows metrics. Contextual forms of damma and kasratan extend the outline bounds. Their attachment anchors move with the marks so they keep their position on the letter. Extra side bearings protect exposed strokes and vowels while cursive joins remain connected inside a word. Urdu tabular figures still occupy 676 units.

[![Android text views before and after the font correction](urdu-platforms/android-clipping.png)](urdu-platforms/android-clipping.png)

Use the [standard TextView example](Urdu.md#fitting-marked-words-on-mobile). The archive no longer includes Java code. Remove any previous calls to the helper and extra spacing added specifically for clipping.

## Reading and spacing

![Urdu samples using the packaged web styles, from 18 to 36 pixels](../docs/sora-urdu-reading.png)

The 1,000-unit em allows 1,820 units above and 680 below the baseline. The tallest tested marks reached 1,741 above and 605 below. The default 2.5 em line height leaves more space between unmarked lines than 2.100. In web or print layouts that allow overhangs, try 1.65 for plain Urdu and 2.0 for vocalized text. Check the first and last lines if a component imposes its own height.

## Verification of 2.102

| Area | Results |
| --- | --- |
| Distribution | 18 TTFs, 16 OTFs and 18 WOFF2s. All 52 files passed OpenType Sanitizer, metadata, coverage and shaping checks. Each covers 698 Unicode code points. All 18 WOFF2s matched their TrueType sources. |
| Joined strokes | All 655,101 checks passed across the 32 static desktop files and 11 weights of each variable TTF. The variable pair accounted for 266,893 checks. |
| Word edges | No horizontal overhang in 29,940 checks across ten weights of both variable fonts. The samples included isolated, initial and final letters, single vowels and stacked marks, punctuation, digits and complete words. |
| Variable outlines | Checked 99 outlines at 71 weights in each style, 33,228 decomposed spellings and 568 soft-dotted bases. |
| Latin | The spacing audit covered 216 pairs and 40 examples at 29 weights in both variable fonts. |
| FontBakery Universal | Across 34 desktop files, 2,517 checks passed, 102 were informational and 1,291 were skipped. There were 34 Latin capital centring warnings, two warnings about the omitted `avar` table and no failures or errors. |
| iOS 27.2 Simulator | All 840 Core Text samples passed across 40 settings on an iPhone Air simulator. WKWebView loaded all 18 WOFF2s. In the offline tester all four screenshot-based checks passed, including the high vowel in **گُھٹْنے** and the mark below **پِ**. |
| Chromium | The offline tester passed at 320, 390, 768 and 1,440 px. All 78 Urdu grid buttons used the embedded font. The 43 measured samples passed the overflow tests. Both font downloads and the license matched the package. |
| Archive | All 60 payload checksums in the desktop ZIP and all 20 in the Android ZIP passed. Every Android TTF matched its desktop source byte for byte. |

The [Android test](../sources/qa/urdu/android/README.md) draws each text view at its measured size and compares the pixels with the same layout on a larger canvas. It uses no custom line spacing, paragraph margin, extra inset or text modification. Default font padding and disabled font padding are separate test cases. The [join audit](../sources/check_urdu_joins.py) measures intersections of the actual positioned letter bodies and excludes loose dots and empty counters.

The [build workflow](../.github/workflows/urdu.yml) reports two FontBakery recommendations separately. The tall line box fits stacked Urdu vowels and places Latin capitals below the centre. Both variable files deliberately omit the optional `avar` table on their linear axis. Other warnings and all failures remain blocking.

## Earlier platform evidence and limits

Historical checks on **2.101** used the desktop family and a separate [static XML family](../output/Sora-Urdu-Android/). The XML family is optional. The newer variable-only tests above cover every weight at all four sizes, so the number of pixel comparisons differs.

| Earlier build | Results |
| --- | --- |
| Android 8.0 and 8.1, 2.101 | The mixed desktop test found 18 clipped views out of 1,696 on each version. That test used the smaller sizes at only three variable weights. It also found 405 incorrect run widths per emulator. |
| Android 9–15, 2.101 | All 1,696 mixed desktop pixel comparisons passed on each of API 28–35. |
| Optional static resources, 2.101 | All 33,600 pixel comparisons, 1,600 two-line layout scans and 8,200 shaping tests passed across API 26–35. See the [older static comparison](urdu-platforms/android8-resources.png). |
| Android 16 emulator, 2.101 | All 1,696 native TextView pixel comparisons passed on API 36. Tested 52 settings at 100 px and eight settings at 16, 24, 40 and 100 px. All 64 two-line StaticLayout scans also stayed inside the text box. |
| Android 16 native shaping, 2.101 | Android TextRunShaper matched HarfBuzz on 15,912 glyphs across 2,132 runs in 52 settings. No missing glyphs or fallback. Maximum position difference of 0.113 px at 1,000 px. |

In 2.100, Android WebView 133 rendered the [upper](urdu-platforms/android-tall.png) and [lower](urdu-platforms/android-low.png) vowels in the offline tester. The earlier [Microsoft DirectWriteCore proofs](urdu-platforms/directwrite-variable.png) used a Windows ARM64 executable under Wine 10 on Linux. Glyph selection and advances matched HarfBuzz in all 672 runs. One horizontal vowel offset in **رِشتہ** at 500 italic differed by one unit. These captures belong to the previous release.

The [Windows test](../sources/qa/urdu/windows/README.md) is also configured for native Windows CI. Native Windows applications, physical handsets, Android releases before 8.0 and app-specific line-height overrides remain unverified. The [iOS](../sources/qa/urdu/ios/README.md) and Android tests use virtual devices. Long passages still merit review by a native reader.
