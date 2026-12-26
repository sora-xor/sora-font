# Divehi in multilingual Sora 2.100

All 34 desktop fonts in the main 4,349-code-point build passed native Windows ARM64 DirectWrite and the Android 16 emulator checks. The [Windows results](#native-windows) cover system rendering and standard Win32 text fields. No font outlines, anchors or spacing needed changes.

The [release manifest](Windows/c4b5ffe8/all-fonts.sha256) identifies all 52 files from [Sora-Multilingual.zip](../../dist/Sora-Multilingual.zip). Each matched the corresponding file in `fonts/` byte for byte. The [desktop manifest](SHA256SUMS) lists the 34 Windows and Android files. The [original desktop checksums](Windows/ARM64/SHA256SUMS) identify the earlier `df2da299` build. The earlier 3,231-code-point build passed separately with the same counts and maximum differences. Its [hashes](3231/SHA256SUMS), [Android proof](3231/Android.png) and [Microsoft proof](3231/DirectWriteCore.png) are archived separately.

## Native Windows

The [Windows console](Windows/c4b5ffe8/ARM64/Console.png) and [boot log](Windows/c4b5ffe8/ARM64/boot.txt) show Microsoft Windows Validation OS 10.0.26100.10068 running in an offline ARM64 virtual machine with hardware virtualization. The ARM64 executable used `System32\DWrite.dll`. The [input hashes](Windows/c4b5ffe8/ARM64/inputs.sha256) came from reading back the Windows disk after shutdown. All 34 desktop fonts matched both the release ZIP and the main font directory.

**DirectWrite.** All 23,976 runs matched HarfBuzz exactly for 51,516 glyphs. The [Windows test](Windows/c4b5ffe8/ARM64/result.txt) rasterized 71,928 samples at 16, 32 and 64 px. A second process returned identical results. The [rendering proof](Windows/c4b5ffe8/ARM64/Windows.png) shows the actual Windows ClearType coverage averaged to grayscale.

**Vowel visibility.** A separate ARM64 pass checked 102,384 images at 12, 16, 24 and 46 px. For each of the 39 letters, all eleven marked versions were visually distinct from the bare letter and each other in every tested face and size. The [verification log](Windows/c4b5ffe8/ARM64/verification.txt) includes 92,664 such comparisons. The marks above and below the baseline appeared on the expected side.

### Windows x64

The [Windows console](Windows/26f70cc3/x64/Console.png) shows a second Microsoft Windows Validation OS guest using the x64 Windows system DirectWrite library. QEMU emulated the x64 processor on Apple silicon. All 34 [desktop font checksums](Windows/26f70cc3/x64/inputs.sha256) matched the earlier **26f70cc3** release.

The [pilot](Windows/26f70cc3/x64/verification.txt) passed all 1,239 runs and rasterized 3,717 samples. It covered 15 examples in each of 54 instances and 429 letter and mark combinations in Regular. All positions matched HarfBuzz and Windows ARM64.

The extended run was interrupted. The 23,517 complete position records recovered from the guest matched the reference. The remaining 459 of 23,976 runs and the final raster count are unverified. The current **c4b5ffe8** release still needs a Windows x64 run.

### Builds tested

Each of the six releases matched the reference positions twice on ARM64. All 102,384 ClearType images and all 12 Win32 text-field rows were byte-identical between builds. The [evidence archive](../../dist/Sora-Divehi-NativeWindows-Evidence.zip) contains logs, positions, checksums, sources and offline viewers for the [control heights](../../dist/Sora-Divehi-Windows-Compare.html) and [multiline samples](../../dist/Sora-Divehi-Windows-Paragraph.html).

| Multilingual ZIP SHA-256 | Windows records |
| --- | --- |
| `c4b5ffe8d28fdfcae10686cd0f65bbe885ea53c8b4585b4ae7ee7214867e01f2` | [Current release](Windows/c4b5ffe8/ARM64/boot.txt) · [Files](Windows/c4b5ffe8/ARM64/inputs.sha256) · [Text fields](Windows/c4b5ffe8/ARM64/edit.txt) |
| `b66072e6aefc4745e3675371ae7af84e537c2b4f291aecc85aeafe4a447da747` | [b66072e6](Windows/b66072e6/ARM64/boot.txt) · [Files](Windows/b66072e6/ARM64/inputs.sha256) · [Text fields](Windows/b66072e6/ARM64/edit.txt) |
| `26f70cc30494c48d04f9c7a63dcfbc30193c719eb4d62bcf9f26e03aa1e891d6` | [26f70cc3](Windows/26f70cc3/ARM64/boot.txt) · [Files](Windows/26f70cc3/ARM64/inputs.sha256) · [Text fields](Windows/26f70cc3/ARM64/edit.txt) |
| `8f3c9c67a5e5d862fcaeab387fcd55e7bed0101c6bf54b61baf2850fc1c8ef96` | [8f3c9c67](Windows/8f3c9c67/ARM64/boot.txt) · [Files](Windows/8f3c9c67/ARM64/inputs.sha256) · [Text fields](Windows/8f3c9c67/ARM64/edit.txt) |
| `df2da29905bd30bd69960d731a7291a82d48613743c619216b5eee4b5925401a` | [Earlier build](Windows/ARM64/boot.txt) · [Files](Windows/ARM64/inputs.sha256) · [Text fields](Windows/ARM64/EDIT/edit.txt) |
| `b2e61fcfd1b7a9450621e065d40ebc885fc92cb151ea428190046c6e953c2e64` | [Spacing build](Windows/Spacing/boot.txt) · [Files](Windows/Spacing/inputs.sha256) · [Text fields](Windows/Spacing/edit.txt) |

Compared with `26f70cc3`, build `b66072e6` changed 12 Georgian glyph records per variable font. All static fonts, the Divehi glyphs and positioning tables were unchanged. See the [glyph comparison](Windows/b66072e6/changed-glyphs.txt).

### Win32 text field

[Compare the original and corrected Windows text fields](Windows/Compare.html) at full width or zoom in on the lower vowels. Choose any of the four styles and three samples.

The first test used a fixed 88 px field for 42 px text. Windows limited its formatting rectangle to 80 px. The lower vowels on **ތި ތީ ހި** lost up to six rows of pixels. A check for blank margins missed this because the clipping happened inside the control. Comparing the [original capture](Windows/EDIT-88.png) with the [tall reference](Windows/EDIT.png) found 1,343 missing pixels across 12 lines.

The [revised test](../../sources/qa/thaana/windows/edit.cpp) gets the selected font's height from Windows and adds 8 px of padding. It checks each result against a taller field pixel for pixel. GDI selected the exact four requested TTFs. The three samples in each style cover mixed English and Divehi, all eleven marks on thaa, and marked letters with punctuation. The [Windows log](Windows/c4b5ffe8/ARM64/edit.txt) records the dimensions, ink bounds and pixel differences.

| Control height | Usable text height | Rows identical to 160 px reference |
| --- | ---: | ---: |
| 88 px, original fixed size | 80 px | 0 of 12 |
| 100 px, multilingual test size | 96 px | 12 of 12 |
| 122 px, measured line height plus padding | 114 px | 12 of 12 |

These measurements apply to this control at 42 px. A fixed-height field in another app can still clip text. Size the field from the font metrics at the target DPI.

### Save and reopen

[Switch between the four styles](Windows/Paragraph.html) or use the [offline paragraph viewer](../../dist/Sora-Divehi-Windows-Paragraph.html). The [multiline probe](../../sources/qa/thaana/windows/paragraph.cpp) saved three paragraphs of Divehi, English and numerals as UTF-16LE text, then reopened the file in a fresh Windows EDIT control. It reapplied each font because plain text carries no style information. Windows returned the exact font file for each of the eight tests.

| Styles | Size | Lines before and after | Changed pixels |
| --- | ---: | ---: | ---: |
| Regular, Italic, Bold, Bold Italic | 18 px | 3 | 0 |
| Regular, Italic, Bold, Bold Italic | 36 px | 4 | 0 |

The viewer uses build `8f3c9c67`. Its uncompressed paragraph bitmap matched the next three builds byte for byte. The [log](Windows/c4b5ffe8/ARM64/paragraph.txt) and [full capture](Windows/c4b5ffe8/ARM64/Paragraph.png) show all eight results. English names and digits remained readable in the right-to-left text. Vowels stayed visible above and below the letters, including after the first paragraph wrapped. Windows Validation OS did not include the RichEdit libraries, so the optional page-layout check was skipped.

## Coverage across platforms

All 52 main files, including the 18 WOFF2 files, passed the [Thaana reference check](../../sources/check_thaana.py) against the compact Divehi edition. The [extended run](Windows/c4b5ffe8/reference.txt) tested every integer weight from 100 through 800 in both variable TTFs. The checks compared outlines and advances, all 429 letter and mark positions, and the italic punctuation cases at weight 445. Both variable webfonts used by the specimen matched the main build. The platform tests below cover the 34 desktop files.

Both variable files were tested at 100 through 800 in steps of 100, plus 375, 445 and 625. The 54 instances include every static face. Each instance covered all 39 Thaana letters with all ten vowels and sukun. Extra cases included words, punctuation and the upper vowels on italic faafu, paviyani and qaafu.

| Per build | Android 16, API 36 | Microsoft DirectWriteCore, Windows App SDK 2.7.2 |
| --- | ---: | ---: |
| Letter and mark pairs | 23,166 | 23,166 |
| Additional text runs | 1,188 | 810 |
| Total right-to-left runs | 24,354 | 23,976 |
| Glyphs compared with HarfBuzz | 54,324 | 51,516 |
| Maximum position difference in 1,000 units per em | 0.05075 | 0 |
| Maximum advance difference in design units | 0.047 | 0 |
| Raster checks | 69,498 marked bitmaps | 71,928 runs |

**Android.** The [current run](Android/c4b5ffe8/results.txt) used all [34 release files](Android/c4b5ffe8/SHA256SUMS). The [b66072e6](Android/b66072e6/results.txt), [26f70cc3](Android/26f70cc3/results.txt) and [8f3c9c67](Android/8f3c9c67/results.txt) Android runs returned the same positions and proof image. The ARM64 emulator used build `BE2A.250530.026.F3`. TextRunShaper returned glyphs from the expected font buffers without synthetic styles. Canvas rendered a distinct bitmap for each mark and its bare base at 12, 16 and 24 px. No tile touched the edge. All 162 two-line StaticLayout samples preserved the direction of the Divehi text, embedded English and digits, with room between the lines.

**DirectWriteCore.** The earlier Windows App SDK comparison on the `df2da299` build used Wine 10 on ARM64 Linux. The test opened the files directly, shaped the text with the Divehi locale and rasterized each run at 16, 32 and 64 px. Its proof was pixel-identical to the later native ARM64 system DirectWrite proof. The comparison rejected an intentionally shifted vowel.

## Isolated marks in teaching examples

On native ARM64 Windows, DirectWrite automatically inserted a dotted circle for each isolated mark in the main build. All 594 positions matched a single circle with the mark attached. Typing U+25CC as well produced two circles. The earlier DirectWriteCore test with the 3,231-code-point build and a control with Noto Sans Thaana reproduced this behavior. Android placed all eleven marks correctly on an explicit circle in the earlier build, with 1,782 distinct-mark checks at three sizes. The [specimen](../../docs/index.html?lang=dv) uses haa as a base, which avoids this ambiguity across engines.

In the 4,349-code-point web preview, the default stylesheet assigned the circle and vowel to separate files. Chromium 151 differed from the full webfont in all 88 dotted examples. The revised CSS includes U+25CC in the Arabic and Thaana range. All 128 comparisons then matched the full font in width and pixels, including 40 ordinary text samples. See [mark examples on the web](../../documentation/Divehi.md#reading-and-typing) for the optional language-specific stylesheet.

## Reading the proofs

Open the [Android proof](Android/c4b5ffe8/proof.png) and [native Windows proof](Windows/c4b5ffe8/ARM64/Windows.png) at actual size. The columns show 12, 16, 24 and 46 px. VF denotes a variable font and the suffix i denotes italic. Both images show the main 4,349-code-point build.

Thin is faint at 12 px on both proofs. Start with Regular for small body text. Check the final size and line spacing on the intended display.

## Release checks

The [Android steps](../../documentation/Divehi.md#platform-checks) and [Windows steps](../../sources/qa/thaana/windows/README.md) reproduce the tests. These checks leave application-specific font selection, document reopening and print preview for the [desktop review](../../TODO.md). Physical Android displays and sustained reading by a Divehi reader remain separate review steps.

The [Windows job](../../.github/workflows/multilingual.yml) checks the ZIP digest and runs DirectWrite and both text-control tests on the packaged fonts. The [local Windows command](../../sources/qa/thaana/windows/README.md#check-a-multilingual-release-zip) tests a single release in a fresh directory.

To repeat just the DirectWrite check, extract the kit for the desired build and run `Run-Divehi.cmd`. Each kit includes 34 fonts, the HarfBuzz reference and unsigned x64 and ARM64 executables with C++ source. Keep `result.txt` and `positions.txt` with the included checksums.

| Windows test kit | Kit SHA-256 |
| --- | --- |
| [Current release](../../dist/Sora-Divehi-Windows-Test.zip) | `6097ffb0f34428aa5a9cc59c028ae974654e352da9a0c78862e214037fd6c11e` |
| [b66072e6](../../dist/Sora-Divehi-Windows-Test-b66072e6.zip) | `355df76beee3c8387ee192a515b91df0a2e9137a503d8f0204f8690944a8fcbd` |
| [26f70cc3](../../dist/Sora-Divehi-Windows-Test-26f70cc3.zip) | `3e3ecdcaf2582811af291d93e037d0fd43d4f0313902037fb9587f78dc7b2a9c` |
| [8f3c9c67](../../dist/Sora-Divehi-Windows-Test-8f3c9c67.zip) | `6058046f26ab3152109b814c6bea23808b076fa37bcc32147589061ec622b511` |
| [Earlier build](../../dist/Sora-Divehi-Windows-Test-df2da299.zip) | `e8465f9121ebcae6712d0c90c5a75db50f3da759123eba1a14284799be435151` |
| [Spacing build](../../dist/Sora-Divehi-Windows-Test-b2e61fcf.zip) | `0df7355371d499911231a03b34abf95c17c5acac2d46b094b22162dcc56c35a3` |
