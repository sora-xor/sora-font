# Sora Windows rendering tests

These tests open local files directly through the system DirectWrite library. They require no font installation. Run them separately for each Windows architecture. A successful run covers shaping, rasterization and advance preservation. It does not establish application-level font selection, Office editing or language-reader approval.

## Sora 2.202

Follow the 2.201 steps below with `dist/Sora-2.202/fonts` and `.build/coverage-2.202/stage`. The input rows and compiled programs are unchanged.

## Sora 2.201

Use the [Windows build instructions](#run-on-windows) below with the current harness. The seven original input columns are unchanged. An optional eighth column selects one OpenType feature for the full run, either `smcp`, `c2sc` or `tnum`. For 2.201, prepare a fresh directory with

```sh
python sources/qa/coverage_windows/coverage.py --canonical --fonts dist/Sora-2.201/fonts \
  --stage .build/coverage-2.201/stage --output .build/windows-coverage
```

The 315 rows per setting include 85 additional controls for Yoruba, Igbo, small caps and mixed-script spacing. DirectWrite shapes the North Indic signs with a Burmese prefix and separately. The verifier places each separate run at the previous run's recorded advance, then tests the corresponding outlines at that weight. It also compares the width of န့ and န့် at run end with their width before ordinary letters, a digit, punctuation and a word space. The measured prefix widths exclude the next glyph and any offset on it.

After both runs, verify the two returned directories separately. For a replay, substitute the matching published folders for the input paths.

```sh
for arch in ARM64 x64; do
  python sources/qa/coverage_windows/coverage.py --canonical --fonts dist/Sora-2.201/fonts \
    --stage .build/coverage-2.201/stage --verify ".build/windows-returned/$arch" \
    --output ".build/windows-verified/$arch"
done
python sources/qa/coverage_windows/compare_architectures.py \
  .build/windows-verified/ARM64 .build/windows-verified/x64
```

The comparison checks the architecture recorded in each guest log before comparing all shaping data, width tables, masks and proof sheets byte for byte. The remaining 2.200 examples use the earlier build paths and test set.

## Prepare

After building 2.200, keep the staging directory, which supplies the original pre-merge variable glyph order. From the repository root, use the Python environment with the release requirements.

```sh
python sources/qa/coverage_windows/coverage.py --canonical --fonts dist/Sora-2.200/fonts \
  --stage .build/coverage-work/stage --output .build/windows-coverage
```

The new directory contains 34 release files, two pre-merge references, the font digests, the input table and the Windows command script. Do not install the internal references.

## Run on Windows

In a Visual Studio Developer Command Prompt for the target architecture, run the following from the repository root. Compile the two executables into the prepared directory. To run in an isolated test guest, copy the entire directory to Windows first.

```bat
set D=.build\windows-coverage
cl /nologo /std:c++17 /EHsc /MT /O2 /Fo"%D%\coverage.obj" /Fe"%D%\coverage.exe" sources\qa\windows\spacing_directwrite.cpp
cl /nologo /std:c++17 /EHsc /MT /O2 /Fo"%D%\advances.obj" /Fe"%D%\advances.exe" sources\qa\coverage_windows\advances.cpp
call "%D%\run.cmd"
```

The recorded isolated runs used Zig to cross-compile the same sources. To reproduce those binaries, substitute `x86_64-windows-gnu` for the x64 target. Run the commands from the repository root.

```sh
target=aarch64-windows-gnu
zig c++ -target "$target" -std=c++17 -municode -O2 -fno-rtti -fno-exceptions -nostdlib++ -fms-extensions \
  -o .build/windows-coverage/coverage.exe sources/qa/windows/spacing_directwrite.cpp -luuid
zig c++ -target "$target" -std=c++17 -municode -O2 -fno-rtti -fno-exceptions -nostdlib++ -fms-extensions \
  -o .build/windows-coverage/advances.exe sources/qa/coverage_windows/advances.cpp -luuid
```

## Verify

Copy the resulting directory back to the build machine. Use a separate empty output directory.

```sh
python sources/qa/coverage_windows/coverage.py --canonical --fonts dist/Sora-2.200/fonts \
  --stage .build/coverage-work/stage --verify .build/windows-coverage --output .build/windows-verified
```

The verifier checks guest exit codes and input digests, all 230 samples at each of 58 settings, and native advance comparisons. It keeps compressed positions and grayscale coverage masks. The two sheets use those masks at the original 48-pixel size in upright 400 and italic 800. To identify individual rows, open `samples.tsv`. The columns give the filename, axis coordinate (zero for static files), script representative, locale, right-to-left flag, capture flag and UTF-8 text. Each `run.tsv` line starts with the row number, DirectWrite script ID, ascent and descent. The remaining entries give each glyph ID, advance, horizontal offset and vertical offset.

The `--canonical` option adds 19 controls to the original 211 samples. It requires equal total widths for all 20 adjacent NFC/NFD pairs, identical positioned glyphs for the Arabic-script and Sinhala pairs, and the expected count of dotted circles in every row. The eight Arabic characters appear alone and in three joining contexts. The Sinhala rows include two long vowels, ra and ya conjuncts, repha, and intentional dotted circles with and without a thin space. Stacked Latin marks may use separate or precomposed glyphs. Review the per-locale counts in `summary.json` and the image sheets.

`advances.cpp` compares the pre-merge glyph prefix with each finished variable face at weights 100 through 800 in steps of 25. Each results row lists the weight, number of glyphs compared and number of differing horizontal advances.

## Compare normalization results

For a copy of the earlier build with the hinting correction alone, repeat the main preparation and verification steps without `--canonical` in a separate directory. The internal 2.200 baseline archive also works. The following command compares shared sample rows and generates a proof of the Persian, Uyghur and Sinhala changes.

```sh
python sources/qa/coverage_windows/compare.py output/Sora-2.200-QA/Windows/Baseline/ARM64 \
  .build/windows-verified .build/windows-comparison
python sources/qa/coverage_windows/latin.py .build/windows-verified
```

The Latin proof reads the verified native masks for Yoruba, Igbo and Nigerian Pidgin. It uses the positions of the spaces to select matching words, aligns by the recorded baseline and enlarges every pixel by a factor of three. The JSON measurements are in original Windows pixels.

### Windows system font controls

The optional control tests inspect Windows' own fonts through DirectWrite on a full desktop image. They query existing faces in Nirmala, Segoe UI, Arial and Iskoola Pota. Missing files are listed. The program skips scripts unsupported by a face. The file records contain the face index and glyph IDs for the dotted circle, Sinhala ba and Arabic yeh with hamza. Text rows contain the locale, code points, clusters, positioned glyphs and total advance at a 1,000-unit em.

```bat
cl /nologo /std:c++17 /EHsc /MT /O2 /Fe:system.exe sources\qa\coverage_windows\system_fonts.cpp
ver > system.txt
echo %PROCESSOR_ARCHITECTURE% >> system.txt
system.exe >> system.txt 2>&1
echo result %errorlevel% >> system.txt
```

### Sinhala forms

To repeat the isolated Sinhala test, supply the static Regular TrueTypes from immediately before and after the normalization changes. The harness never installs either file.

```sh
python sources/qa/coverage_windows/sinhala.py .build/before/ttf/Sora-Regular.ttf \
  dist/Sora-2.200/fonts/ttf/Sora-Regular.ttf .build/windows-sinhala
```

Copy the main `coverage.exe` for the selected architecture to this directory. In the Windows guest, run the following from that directory.

```bat
ver > boot.txt
echo %PROCESSOR_ARCHITECTURE% >> boot.txt
coverage.exe samples.tsv proof.bin > run.tsv 2> engine.txt
echo coverage %errorlevel% >> boot.txt
```

Copy the folder back and verify all 328 pairs and nine controls per build.

```sh
python sources/qa/coverage_windows/sinhala.py .build/before/ttf/Sora-Regular.ttf \
  dist/Sora-2.200/fonts/ttf/Sora-Regular.ttf .build/windows-sinhala-results \
  --verify .build/windows-sinhala
```

## Diagnose a line-box failure

The strict release probe stops on the first nonzero pixel outside the nominal line box. The optional `diagnose.cpp` instrumented build logs every such occurrence and continues to isolate individual glyphs. Build it using the same flags and pass a focused input table and a new capture path. This diagnostic assumes the 2.200 main font's Windows metrics of 1,760 above and 960 below the baseline. Each `spill` row lists the sample number, pixel size, glyph ID (−1 for an entire run), first and last nonempty image rows, maximum channel value outside the line box, and maximum channel value outside the Windows metrics. It supplements the strict probe and never replaces its pass criteria.

Use the following commands to reproduce the diagnostic. Keep two separate folders containing the uncorrected and corrected 16 TrueTypes. The input table comes from the main preparation step. Replace the example paths with your two builds as needed.

```sh
python sources/qa/coverage_windows/diagnose.py --table .build/windows-coverage/samples.tsv \
  --before .build/before/ttf --candidates dist/Sora-2.200/fonts/ttf --output .build/windows-hinting
zig c++ -target aarch64-windows-gnu -std=c++17 -municode -O2 -fno-rtti -fno-exceptions -nostdlib++ -fms-extensions \
  -o .build/windows-hinting/diagnose.exe sources/qa/coverage_windows/diagnose.cpp -luuid
```

In the guest, from the prepared directory, use Command Prompt to record the results.

```bat
ver > boot.txt
echo %PROCESSOR_ARCHITECTURE% >> boot.txt
diagnose.exe samples.tsv proof.bin > run.tsv 2> engine.txt
echo coverage %errorlevel% >> boot.txt
```

After transferring the results back, verify the run and prepare the comparison.

```sh
python sources/qa/coverage_windows/diagnose.py --table .build/windows-coverage/samples.tsv \
  --before .build/before/ttf --candidates dist/Sora-2.200/fonts/ttf \
  --verify .build/windows-hinting --output .build/windows-hinting-results
```
