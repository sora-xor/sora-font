# Check Divehi in multilingual Sora on Windows

Use one build of the main family throughout the test. The input directory should contain `variable`, `ttf` and `otf`. The [C++ probe](directwrite.cpp) opens files privately using the [shared DirectWrite code](../../windows/directwrite.h). It sets the locale to `dv-MV` and asks the script analyzer to identify Thaana.

## Check a multilingual release ZIP

In an x64 or ARM64 Visual Studio 2022 Developer Command Prompt with the Windows SDK, activate the project's Python environment. Use a new output directory. The [release test](test-release.cmd) unpacks the ZIP there, builds the three probes and records the Windows version, ZIP checksum, DirectWrite results and text-control proofs. It registers the four static fonts only in the test processes.

```bat
sources\qa\thaana\windows\test-release.cmd dist\Sora-Multilingual.zip .build\divehi-windows
```

The [multilingual workflow](../../../../.github/workflows/multilingual.yml) also runs this check on Windows x64 against the release job's archived ZIP. It checks the archive digest first. The artifact named `Sora-Multilingual-Divehi-Windows` retains the logs, manifest and proofs.

## Run DirectWrite on a Windows development machine

Use an x64 or ARM64 Visual Studio 2022 Developer Command Prompt with the Windows SDK. Activate the project's Python environment with FontTools, uharfbuzz and skia-pathops. From the repository root, run

```bat
if not exist .build mkdir .build
cl /nologo /utf-8 /std:c++17 /EHsc /O2 /MT /Fo.build\Divehi.obj /Fe.build\Divehi.exe sources\qa\thaana\windows\directwrite.cpp
python sources\check_thaana_directwrite.py --fonts fonts --exe .build\Divehi.exe
```

By default the probe uses the system DirectWrite library. For a separate Windows App SDK comparison, place the matching architecture's `DWriteCore.dll` beside the executable and add `--dwritecore`. Add `--variable-only` for a shorter run.

## Run on a separate Windows machine

The [Python driver](../../../check_thaana_directwrite.py) can generate the inputs on another computer. Keep the same relative `fonts` path and the same binaries on both computers.

1. Run `python sources/check_thaana_directwrite.py --fonts fonts --prepare samples.tsv` on the development machine.
2. On Windows, put the built executable, `samples.tsv` and `fonts` in one directory. In **Command Prompt**, run `Divehi.exe samples.tsv > positions.txt 2> result.txt` there. Check the exit code and keep both files. Command Prompt preserves the output encoding.
3. Return both files to the development machine and run `python sources/check_thaana_directwrite.py --fonts fonts --verify positions.txt --log result.txt`. Without the log, the verifier checks positions only. The executable writes its last position row before drawing the final samples.

## Interpret the results

The full test covers 54 instances, 23,166 letter and mark combinations, 810 text samples and 71,928 rasterizations. It checks for missing glyphs, blank runs and ink outside the line metrics at 16, 32 and 64 px. The Python comparison checks glyph identity, mark placement, advances, run width and line height against HarfBuzz. Marks must have zero advance. Rounding allowances are one design unit for advances and two for positions and total width at 1,000 units per em.

The offline ZIP includes its own fonts, reference data and two unsigned Windows executables built from the enclosed sources. Extract it into a writable folder and run `Run-Divehi.cmd`. A **PASS** requires an exact reference match. For **REVIEW**, use the Python verification step above with `--fonts` pointing to the extracted kit's `fonts` directory. Record the Windows version, CPU, build hashes and results.

## Check a Win32 text field

Build the [EDIT probe](edit.cpp) in the same developer prompt. It uses the four static TTF files for Regular, Italic, Bold and Bold Italic. Run it from the project root, where it reads `fonts\ttf` and writes `edit.bmp`.

```bat
if not exist .build mkdir .build
cl /nologo /utf-8 /std:c++17 /EHsc /O2 /MT /Fo.build\Edit.obj /Fe.build\Edit.exe sources\qa\thaana\windows\edit.cpp user32.lib gdi32.lib
.build\Edit.exe > .build\edit.txt
echo %ERRORLEVEL%
```

Require exit code 0, four exact face matches via `GetFontData` and 12 passing EDIT rows. At 42 px, each row is rendered at a measured height of `tmHeight + 8` and compared pixel for pixel with a 160 px control. The two fixed heights of 88 and 100 px are diagnostics. Inspect the lower strokes of **ތި ތީ ހި** and the upper vowels in **ޤޫ ފޭ ޕޫ**. An EDIT control can clip at its formatting rectangle while leaving blank rows at the bottom of the bitmap.

## Save and reopen mixed-direction text

The [multiline probe](paragraph.cpp) included in the release test checks Regular, Italic, Bold and Bold Italic at 18 and 36 px. It saves three paragraphs as UTF-16LE in `document.txt`, reads them back into a fresh EDIT control and reapplies the selected font. Plain text does not store style information. Each line must contain ink, the line count must stay the same and all RGB pixels must match. Review the eight rows in `paragraph.bmp` alongside `paragraph.txt`. Check the English place names and digits, both lower vowels, and wrapping at the larger size.

When Windows supplies RichEdit, the probe also sends `EM_FORMATRANGE` to lay out each style on a bitmap in `print.bmp`. A missing RichEdit library produces an explicit skip. A skip provides no print-layout result. Complete the [desktop application and printing checks](../../../../TODO.md) separately.

## Isolated vowels

For isolated marks, compare the three inputs `ހި` (haa and ibifili), U+07A8 alone and `◌ި` (U+25CC followed by U+07A8). Record how many circles the application displays. The [Microsoft engine test](../../../../output/Sora-Divehi-Platforms/README.md#isolated-marks-in-teaching-examples) found one for the isolated vowel and two with an explicit circle. Haa with the vowel should show a single marked letter.
