# Divehi in multilingual Sora 2.100

**All 34 desktop fonts in multilingual Sora `318da3ee` passed on Windows x64.** DirectWrite matched all 23,976 reference runs with zero positioning error. [Inspect the captured letters and vowels](Windows/Windows-x64.html) or jump to the [Windows x64 results](#windows-x64).

The [release manifest](Windows/318da3ee/all-fonts.sha256) identifies the 52 files in the tested ZIP. The [desktop manifest](SHA256SUMS) lists its 34 TTF and OTF files. The main `Sora-Multilingual.zip` is rebuilt independently. Compare its checksum with the [build table](#builds-tested) before applying these results to a later package.

The Windows ARM64 and Android 16 tests used build `c4b5ffe8` and the other releases listed below. Their [52-file manifest](Windows/c4b5ffe8/all-fonts.sha256) and [desktop hashes](Android/c4b5ffe8/SHA256SUMS) identify the earlier inputs. The 3,231-code-point build has separate [hashes](3231/SHA256SUMS), [Android proof](3231/Android.png) and [Microsoft proof](3231/DirectWriteCore.png).

## Native Windows

### Windows x64

The [console](Windows/318da3ee/x64/Console.png) and [boot log](Windows/318da3ee/x64/boot.txt) show Microsoft Windows Validation OS 10.0.26100.10068 running offline under QEMU on Apple silicon. QEMU emulated the x64 processor. The AMD64 executable used Windows’ own `System32\DWrite.dll`. After shutdown, we [verified the files on the guest disk](Windows/318da3ee/x64/inputs.sha256) against the release ZIP and test kit. The test loaded the fonts privately.

| Check on 318da3ee | Result |
| --- | --- |
| [System DirectWrite](Windows/318da3ee/x64/result.txt) | 54 instances across 34 files. All 23,166 pairs and 810 phrases or punctuation cases matched. |
| [Glyph comparison](Windows/318da3ee/x64/verification.txt) | 51,516 glyphs matched HarfBuzz. Maximum error in position or advance was zero design units. |
| [Rendering](Windows/318da3ee/x64/Final.png) | 71,928 samples at 16, 32 and 64 px. No blank runs or ink beyond the line metrics. |
| [Small vowels](Windows/Windows-x64.html) | All 15,444 marked images differed from their bare letter and each other. Above and below marks appeared on the expected side of the baseline. |
| [Text fields](Windows/318da3ee/x64/edit.txt) | Four exact TTF matches. All 12 rows matched a taller field when sized from Windows font metrics. [View the capture](Windows/318da3ee/x64/Edit.png). |
| [Save and reopen](Windows/318da3ee/x64/paragraph.txt) | All eight cases retained their line breaks and pixels after the font was reapplied. [View the paragraphs](Windows/318da3ee/x64/Paragraph.png). |

The additional ClearType check used both variable fonts at 100, 445 and 800, Regular and Light Italic TTFs, and Bold Italic OTF. Across these nine instances, the [17,388 captures](Windows/318da3ee/x64/all.err) cover 39 bare letters, all 429 combinations and 15 samples at 12, 16, 24 and 46 px. The viewer averages the three coverage channels. All 16,920 images with matching text, style, weight and size in the earlier ARM64 run had identical raw ClearType data. The two Win32 bitmaps and the main positioning results matched that run byte for byte.

The [earlier x64 pilot](Windows/26f70cc3/x64/verification.txt) on `26f70cc3` passed 1,239 cases. Its interrupted follow-up is preserved separately. The completed tests in the table below ran from the beginning on each release.

### Windows ARM64

The [ARM64 console](Windows/c4b5ffe8/ARM64/Console.png) and [boot log](Windows/c4b5ffe8/ARM64/boot.txt) show Microsoft Windows Validation OS 10.0.26100.10068 running in an offline ARM64 virtual machine with hardware virtualization. The ARM64 executable used `System32\DWrite.dll`. The [input hashes](Windows/c4b5ffe8/ARM64/inputs.sha256) came from reading back the Windows disk after shutdown. All 34 desktop fonts matched both the release ZIP and the main font directory.

**DirectWrite.** All 23,976 runs matched HarfBuzz exactly for 51,516 glyphs. The [Windows test](Windows/c4b5ffe8/ARM64/result.txt) rasterized 71,928 samples at 16, 32 and 64 px. A second process returned identical results. The [rendering proof](Windows/c4b5ffe8/ARM64/Windows.png) shows the actual Windows ClearType coverage averaged to grayscale.

**Vowel visibility.** A separate ARM64 pass checked 102,384 images at 12, 16, 24 and 46 px. For each of the 39 letters, all eleven marked versions were visually distinct from the bare letter and each other in every tested face and size. The [verification log](Windows/c4b5ffe8/ARM64/verification.txt) includes 92,664 such comparisons. The marks above and below the baseline appeared on the expected side.

### Builds tested

Each of the six ARM64 releases matched the reference positions twice. All 102,384 ClearType images and all 12 Win32 text-field rows were byte-identical between the ARM64 builds. See the [x64 glyph positions](Windows/318da3ee/x64/positions.txt), [control heights](Windows/Compare.html) and [multiline samples](Windows/Paragraph.html).

| Multilingual ZIP SHA-256 | Windows records |
| --- | --- |
| `318da3ee2977414f8b2334b8343430f82a7df3091f41e3bbbf977a8b9c66bb81` | [318da3ee x64](Windows/318da3ee/x64/boot.txt) · [Files](Windows/318da3ee/x64/inputs.sha256) · [Results](Windows/318da3ee/x64/verification.txt) |
| `6422ad866a09cfb7c80cb16fac4e53f8b20f773e556c28254a700c02a4e56d92` | [6422ad86 x64](Windows/6422ad86/x64/boot.txt) · [Files](Windows/6422ad86/x64/inputs.sha256) · [Results](Windows/6422ad86/x64/verification.txt) |
| `49788b5cf5bd7208b3b684d91630cc522e5e9493003f9d4cc0f33950b387dc31` | [49788b5c x64](Windows/49788b5c/x64/boot.txt) · [Files](Windows/49788b5c/x64/inputs.sha256) · [Results](Windows/49788b5c/x64/verification.txt) |
| `c4b5ffe8d28fdfcae10686cd0f65bbe885ea53c8b4585b4ae7ee7214867e01f2` | [c4b5ffe8 ARM64](Windows/c4b5ffe8/ARM64/boot.txt) · [Files](Windows/c4b5ffe8/ARM64/inputs.sha256) · [Text fields](Windows/c4b5ffe8/ARM64/edit.txt) |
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

[Switch between the four styles](Windows/Paragraph.html). The [multiline probe](../../sources/qa/thaana/windows/paragraph.cpp) saved three paragraphs of Divehi, English and numerals as UTF-16LE text, then reopened the file in a fresh Windows EDIT control. It reapplied each font because plain text carries no style information. Windows returned the exact font file for each of the eight tests.

| Styles | Size | Lines before and after | Changed pixels |
| --- | ---: | ---: | ---: |
| Regular, Italic, Bold, Bold Italic | 18 px | 3 | 0 |
| Regular, Italic, Bold, Bold Italic | 36 px | 4 | 0 |

The viewer uses build `8f3c9c67`. Its uncompressed paragraph bitmap matched the next three builds byte for byte. The [log](Windows/c4b5ffe8/ARM64/paragraph.txt) and [full capture](Windows/c4b5ffe8/ARM64/Paragraph.png) show all eight results. English names and digits remained readable in the right-to-left text. Vowels stayed visible above and below the letters, including after the first paragraph wrapped. Windows Validation OS did not include the RichEdit libraries, so the optional page-layout check was skipped.

## Coverage across platforms

All 52 main files, including the 18 WOFF2 files, passed the [Thaana reference check](../../sources/check_thaana.py) against the compact Divehi edition. The [extended run](Windows/318da3ee/reference.txt) tested every integer weight from 100 through 800 in both variable TTFs. The checks compared outlines and advances, all 429 letter and mark positions, and the italic punctuation cases at weight 445. The platform tests below cover the 34 desktop files.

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

**Android.** The [c4b5ffe8 run](Android/c4b5ffe8/results.txt) used all [34 release files](Android/c4b5ffe8/SHA256SUMS). The [b66072e6](Android/b66072e6/results.txt), [26f70cc3](Android/26f70cc3/results.txt) and [8f3c9c67](Android/8f3c9c67/results.txt) Android runs returned the same positions and proof image. The ARM64 emulator used build `BE2A.250530.026.F3`. TextRunShaper returned glyphs from the expected font buffers without synthetic styles. Canvas rendered a distinct bitmap for each mark and its bare base at 12, 16 and 24 px. No tile touched the edge. All 162 two-line StaticLayout samples preserved the direction of the Divehi text, embedded English and digits, with room between the lines.

**DirectWriteCore.** The earlier Windows App SDK comparison on the `df2da299` build used Wine 10 on ARM64 Linux. The test opened the files directly, shaped the text with the Divehi locale and rasterized each run at 16, 32 and 64 px. Its proof was pixel-identical to the later native ARM64 system DirectWrite proof. The comparison rejected an intentionally shifted vowel.

## Isolated marks in teaching examples

The x64 test checked 99 isolated signs plus 99 explicit-circle examples across nine instances. It reproduced the ARM64 behavior below. On native ARM64 Windows, DirectWrite automatically inserted a dotted circle for each isolated mark in the main build. All 594 positions matched a single circle with the mark attached. Typing U+25CC as well produced two circles. The earlier DirectWriteCore test with the 3,231-code-point build and a control with Noto Sans Thaana reproduced this behavior. Android placed all eleven marks correctly on an explicit circle in the earlier build, with 1,782 distinct-mark checks at three sizes. The [specimen](../../docs/index.html?lang=dv) uses haa as a base, which avoids this ambiguity across engines.

In the 4,349-code-point web preview, the default stylesheet assigned the circle and vowel to separate files. Chromium 151 differed from the full webfont in all 88 dotted examples. The revised CSS includes U+25CC in the Arabic and Thaana range. All 128 comparisons then matched the full font in width and pixels, including 40 ordinary text samples. See [mark examples on the web](../../documentation/Divehi.md#reading-and-typing) for the optional language-specific stylesheet.

## Reading the proofs

Open the [Android proof](Android/c4b5ffe8/proof.png) and [native Windows proof](Windows/c4b5ffe8/ARM64/Windows.png) at actual size. The columns show 12, 16, 24 and 46 px. VF denotes a variable font and the suffix i denotes italic. Both images show the main 4,349-code-point build.

Thin is faint at 12 px on both proofs. Start with Regular for small body text. Check the final size and line spacing on the intended display.

## Release checks

The [Android steps](../../documentation/Divehi.md#platform-checks) and [Windows steps](../../sources/qa/thaana/windows/README.md) reproduce the tests. These checks leave application-specific font selection, document reopening and print preview for the [desktop review](../../TODO.md). Physical Android displays and sustained reading by a Divehi reader remain separate review steps.

The [Windows job](../../.github/workflows/multilingual.yml) checks the ZIP digest and runs DirectWrite and both text-control tests on the packaged fonts. The [local Windows command](../../sources/qa/thaana/windows/README.md#check-a-multilingual-release-zip) tests a single release in a fresh directory.

The checksums below identify separately distributed test kits. If you have the kit for the desired build, extract it and run `Run-Divehi.cmd` to repeat the DirectWrite check. Each kit includes 34 fonts, the HarfBuzz reference and unsigned x64 and ARM64 executables with C++ source. Keep `result.txt` and `positions.txt` with the included checksums.

| Windows test kit | Kit SHA-256 |
| --- | --- |
| 318da3ee x64 and ARM64 kit | `510f7641460852cc9cd811ac75eb55291ea79208bd4fdfa0d54109ce74ff5b7d` |
| c4b5ffe8 | `6097ffb0f34428aa5a9cc59c028ae974654e352da9a0c78862e214037fd6c11e` |
| b66072e6 | `355df76beee3c8387ee192a515b91df0a2e9137a503d8f0204f8690944a8fcbd` |
| 26f70cc3 | `3e3ecdcaf2582811af291d93e037d0fd43d4f0313902037fb9587f78dc7b2a9c` |
| 8f3c9c67 | `6058046f26ab3152109b814c6bea23808b076fa37bcc32147589061ec622b511` |
| Earlier build | `e8465f9121ebcae6712d0c90c5a75db50f3da759123eba1a14284799be435151` |
| Spacing build | `0df7355371d499911231a03b34abf95c17c5acac2d46b094b22162dcc56c35a3` |
