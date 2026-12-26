# Sora TC 2.101 production review

This review covers the Sora TC and Sora TC Ext variable families, their Windows static equivalents, Sora TC Compact and the split web distribution. See [installation and edition choices](TraditionalChinese.md#windows-installation) before upgrading.

## Reviewed archives

| Package | Bytes | SHA-256 |
| --- | ---: | --- |
| `SoraTC-2.101-Windows.zip` | 64,421,435 | `39f9f3cc459672204acf40616006c0c14437566ce1c27755016bc4ded6e3b620` |
| `SoraTC-2.101-Compact.zip` | 20,621,960 | `6109c9b8028e14b4dca23275757e88b059a247ec275928ed0fc100e0a2cb6386` |
| `SoraTC-2.101.zip` | 137,006,479 | `cbaad0b6039e0798542a671fcc34c956b248d4fa4fb4afd8c3cd156f33c97435` |
| `SoraTC-2.101-Web.zip` | 67,573,028 | `4a7a8ea2fc45309482e92706987ecdc87d299740e5e345809dfb65dcb5f3866d` |

These digests identify the reviewed files. Recompression can change the digest. Use the checksum supplied with each subsequent build.

## Windows

The complete Windows archive contains eight static TTFs. Both families expose Regular, Bold, Italic and Bold Italic in a single style group. HarfBuzz instantiated the actual 400 and 700 drawings. Checks compared every static glyph’s bounds and advances with the corresponding variable instance. The Windows Unicode subtables agree, and the primary family advertises Traditional Chinese code page 950. The extension retains its supplementary Unicode repertoire without claiming Big5 coverage.

**Native Windows rendering passed. XPS text recovery failed. Desktop Word remains unverified.** These results come from Windows 11 Pro Arm64 build 26100.4349 running locally in a QEMU virtual machine on Apple silicon. All 16 TTFs on the test media matched the release files by SHA-256. The checks ran during setup using the installed operating system and private font registration.

| Native test | Result |
| --- | --- |
| [System DirectWrite](../sources/windows/check_tc_windows.ps1) | **44 of 44 passed.** Eight static faces, 32 named variable styles and four Compact faces rendered with the expected file, weight and slant. The probe rejected simulated styles and checked Taiwan and Hong Kong glyph selection. |
| [GDI](../sources/windows/check_tc_gdi.ps1) | **20 of 20 passed.** Windows selected the exact font bytes and found the requested glyphs in 12 default character set checks and eight Big5 checks. |
| [WPF printing](../sources/windows/check_tc_print.ps1) | **Failed Unicode round-trip.** The reopened XPS passed the eight-face and 68-glyph counts before the original test stopped on a text mismatch. That run did not establish which characters changed or complete the ink checks. |
| Desktop Word | Pending. The native Windows rendering results do not cover Word’s DOCX, PDF or XPS output. |

The [WPF writer](https://github.com/dotnet/wpf/blob/main/src/Microsoft.DotNet.Wpf/src/ReachFramework/Serialization/VisualSerializer.cs#L1563-L1643) filters UTF-16 code units individually. This can turn a character such as 𠀀 into two spaces in the text layer even if the visible glyph survives. This is a possible explanation for the failure. The revised test saves `WPF.xps`, checks the printed outlines and ink, and records expected and recovered UTF-16 values. A mismatch still fails the test. Verify search and copy of rare Han characters before using a WPF-generated XPS for archiving.

See the [native rendering log](qa/sora-tc-2.101/windows-arm64.txt) and [original WPF error](qa/sora-tc-2.101/wpf-first-run.txt).

## Release checks

| Area | Result |
| --- | --- |
| Packages | OpenType Sanitizer accepted four variable TTFs, eight complete static TTFs, four compact TTFs, four full WOFF2s and 40 web subsets. Each archive passed CRC and SHA-256 checks. |
| Coverage | The full families supply 34,859 and 31,046 distinct Han characters with no overlap. The Unicode 18 check includes all 60,270 Taiwan source references and the Hong Kong and Macao inventories. Each Compact style covers 17,673 Han characters including the Big5, CP950 and Big5-HKSCS inventories. |
| Rendering | FreeType rendered 40,441 main and 31,816 extension glyphs per style at 16 and 56 pixels, at weights 100, 240, 400, 613 and 800. All 1,445,140 loads and rasterizations succeeded. Every encoded Han character had ink, a full-cell advance and increasing ink coverage across the five weights. |
| English | All 95 printable ASCII characters matched Sora’s outlines and advances at eight named weights. Sample runs matched kerning and ligatures. The hooked F and f and a separate soft hyphen complete the supported Windows Latin sets. |
| Regional forms | Of 30,319 shared Han characters, the same 2,417 switched to Hong Kong and Macao forms in Sora TC and the source. The Taiwan forms stayed unchanged. |
| Spacing | Contextual horizontal and vertical spacing passed tests on each complete main style and the common web subsets. Nested brackets can tighten by half a cell while centered Taiwan dots retain their full advance. The rare-character extension has no Chinese punctuation to adjust. |
| Desktop | macOS Core Text registered all four variable files in a private process and distinguished the 32 named styles. |
| FontBakery | 119 targeted checks passed across five family and format combinations, including style links, naming, italic angles and vertical metrics. Case mapping, mark classes, PostScript table version and average advance passed on all 16 TTFs. Contextual spacing passed for all ten main and Compact files. The six Ext files trigger spacing warnings because they contain no Chinese punctuation. |
| Printing | Test phrases including 山海之間, 香港, 搭小輪去尖沙咀 and supplementary characters survived search and extraction in macOS and Chromium PDFs. Chromium embedded the static version without the two Type 3 space warnings seen in the variable-font PDF. For print workflows that reject Type 3 fonts, use the static edition. |
| Web | Chromium selected a single 3,750,844-byte upright file for the common sample. The stylesheet adds 496,848 bytes before compression. Samples reached all 40 subsets. The offline specimen passed keyboard, regional form, fallback and mobile-width checks. |

## Corrections and limits

- Repaired 15 more Thin drawings including 𣑁, 𢒈 and 𱧻. Ten-weight raster comparisons matched the repaired masters. For dense text, proof the chosen size and weight at the intended output resolution.
- All 12 complete TTFs exceed FontBakery’s generic 9 MiB file-size threshold. The four **Compact** files are 8.21–8.59 MB each and trigger its 1 MiB warning. Use the full Windows or variable edition for complete rare-character coverage and the split stylesheet for websites.
- System-wide Windows installation, Microsoft Word and physical printing still require deployment checks. The Windows tests use temporary font registrations.

## Test the Windows edition in desktop Word without a cloud runner

Use **SoraTC-2.101-Windows-Word-Test.zip** on an interactive Windows 11 x64 or Arm64 desktop with activated Word. The [kit builder](../sources/package_tc_word_tests.py) takes all eight static TTFs directly from the checked Windows release. Each native test reads the files from the extracted kit. It needs Windows PowerShell 5.1 and permission to run the local test scripts and executables. It requires no compiler or Python installation on the PC.

1. Save your work and close Word. Extract the kit into a writable local folder. For the cleanest result use an account with no earlier Sora TC installation.
2. Run `Test-SoraTC.cmd`. The script verifies the checksums, tests system DirectWrite and WPF, and [temporarily registers](https://learn.microsoft.com/en-us/windows/win32/gdi/font-installation-and-deletion) missing fonts for the session. GDI checks the actual font bytes before Word opens. Existing families stay installed. The script removes its own registrations after Word closes.
3. Open `Report.json` in the new results folder. A complete run reports the Windows build, Word version and seven successful checks. A failure or incomplete run requires inspection. An older family that fails the byte comparison should be tested again in a clean session.

The [Word test](../sources/windows/check_tc_word.ps1) uses the Latin and East Asian font settings and the Bold and Italic controls. It saves and reopens a DOCX with one line per page, then exports PDF and XPS. Pages 1–4 exercise Sora TC. Pages 5–8 assign the rare characters directly to Sora TC Ext. The [XPS check](../sources/windows/check_tc_word_xps.ps1) compares the 132 non-space glyphs with the selected release outlines, checks that their bounds fit on the page and compares the rendered ink with an unclipped reference at 192 dpi. It flags a loss exceeding 15% of the ink in a glyph's bounding box. This checks explicit font assignment. Application-specific automatic fallback and physical printing still require separate checks.

For independent PDF checks, use the [outline verifier](../sources/windows/check_tc_word_pdf.py) and [ink verifier](../sources/windows/check_tc_word_ink.py) from the extracted folder on a machine with Python, fontTools, pypdf, pypdfium2 and Pillow. Replace the example path with the exported Word PDF.

~~~sh
python check_tc_word_pdf.py "Results-folder/Word/SoraTC-Word.pdf" --fonts Desktop --cases tc_word_cases.json
python check_tc_word_ink.py "Results-folder/Word/SoraTC-Word.pdf" --preview Proof.png
~~~

The ink check compares each PDF page with the same text repainted in black without clipping at 288 dpi. It expects a single line on each white page. It flags pixel differences of 48 or more grayscale levels. Rotated pages or nested PDF forms require separate inspection. Three controls passed and 11 altered documents failed, including one with only a single invisible rare Han character.

The test kit has no upload step. Word files can include user metadata. Keep them local when sharing only the JSON report. To rebuild from the repository with Zig and Python installed, run `python sources/package_tc_word_tests.py`.

**Local preflight** covered compiled x64 and Arm64 probes, C# compilation against .NET Framework 4.8 reference assemblies and simulated Word automation. The PDF verifier accepted an eight-page Chromium export and a mixed-encoding fixture and rejected ten altered fixtures, including substituted Latin, Han and supplementary glyphs. An independent LibreOffice export of the same eight [Word cases](../sources/windows/tc_word_cases.json) passed the PDF check with searchable text, eight embedded faces and all 132 visible glyph outlines matching the Windows TTFs. Desktop Word requires separate verification.

## Repeat the native checks with the Windows SDK

The [release workflow](../.github/workflows/traditional-chinese.yml) checks the desktop files on Windows after packaging. To run the same tests locally, extract the Windows, Compact and variable ZIPs into `Windows`, `Compact` and `Variable` respectively at the repository root. Use Windows PowerShell 5.1 with Visual Studio C++ build tools and a Windows SDK. The checks use private fonts and do not change the installed families.

~~~powershell
.\sources\windows\check_tc_windows.ps1 -StaticDir Windows\Desktop -VariableDir Variable\Desktop -CompactDir Compact\Desktop
.\sources\windows\check_tc_gdi.ps1 -StaticDir Windows\Desktop -CompactDir Compact\Desktop
powershell.exe -NoProfile -STA -File .\sources\windows\check_tc_print.ps1 -StaticDir Windows\Desktop
~~~

For a deployment check, use the target application to compare 香骨直返邊茶 in Taiwan and Hong Kong language settings. Check that 𠀀 and 𪚥 select Sora TC Ext, that ㄊㄞˊ ㄨㄢ displays correctly in vertical text, and that 香港 and 山海之間 can be searched in a printed PDF.
