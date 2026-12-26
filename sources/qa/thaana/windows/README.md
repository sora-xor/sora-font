# Check Divehi in multilingual Sora on Windows

Use one build of the main family throughout the test. The input directory should contain `variable`, `ttf` and `otf`. The [C++ probe](directwrite.cpp) opens files privately using the [shared DirectWrite code](../../windows/directwrite.h). It sets the locale to `dv-MV` and asks the script analyzer to identify Thaana.

## Run on a Windows development machine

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
3. Return `positions.txt` to the development machine and run `python sources/check_thaana_directwrite.py --fonts fonts --verify positions.txt`.

## Interpret the results

The full test covers 54 instances, 23,166 letter and mark combinations, 810 text samples and 71,928 rasterizations. It checks for missing glyphs, blank runs and ink outside the line metrics at 16, 32 and 64 px. The Python comparison checks glyph identity, mark placement, advances, run width and line height against HarfBuzz. Marks must have zero advance. Rounding allowances are one design unit for advances and two for positions and total width at 1,000 units per em.

A separately distributed offline ZIP includes its own fonts, reference data and two unsigned Windows executables built from the enclosed sources. Extract it into a writable folder and run `Run-Divehi.cmd`. A **PASS** requires an exact reference match. For **REVIEW**, use the Python verification step above with `--fonts` pointing to the extracted kit's `fonts` directory. Record the Windows version, CPU, build hashes and results.

Complete the [application checks](../../../../TODO.md) separately. Check a multi-line paragraph, small vowels and the italic punctuation cases in the editor and in print preview.

For isolated marks, compare the three inputs `ހި` (haa and ibifili), U+07A8 alone and `◌ި` (U+25CC followed by U+07A8). Record how many circles the application displays. The Microsoft engine test found one for the isolated vowel and two with an explicit circle. Haa with the vowel should show a single marked letter.
