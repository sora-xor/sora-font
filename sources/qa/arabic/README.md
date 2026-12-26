# Testing Arabic and Thaana rendering

Use a font root with `variable/`, `ttf/` and `otf/` from one edition of Sora. Both probes use the files directly. There is no font installation. They cover the 32 static fonts and ten weights in each variable font, including 375 and 625. The Divehi cases run when the fonts contain Thaana. Each run needs a new output folder.

## Windows

Use a Visual Studio Developer PowerShell with the C++ workload, a recent Windows SDK and Python 3.12 on Windows 11. From the repository root, run the following commands. Set `-Fonts` to `fonts` for the main family or to the directory of an extracted ZIP.

```powershell
python -m pip install fonttools==4.69.1 uharfbuzz==0.57.0 skia-pathops==0.9.2
.\sources\qa\arabic\windows\run.ps1 -Fonts .\output\Sora-Arabic-Thaana -OutputDirectory .build\arabic-win
```

The probe uses the system DirectWrite DLL, compares glyphs, positions and advances to HarfBuzz, and checks ink at 16, 32 and 64 pixels against the Windows ascent and descent. It also tests Arabic joins and mark collisions, and the clearance between Thaana letters and vowels. Ink beyond the typographic ascender or descender is counted separately. Check fixed-height text boxes in the target application.

Require exit code 0, 34 files, 52 locations and an empty `issues.txt`. Keep `check.txt`, `sums.txt`, `runs.tsv`, `positions.txt` and `images/` with the Windows version. Proof filenames use zero-based row numbers from `runs.tsv`. See the [application checklist](../../../TODO.md) for WPF, GDI and editor testing. A successful run of the optional `--dwritecore` mode under Wine is evidence about that engine only.

## Android 16 emulator

Activate the repository Python environment. Set `ANDROID_HOME` to the Android SDK and use JDK 17 on the path. Install platform 36, platform tools and build tools 36.0.0. For another installed build tools version, set `BUILD_TOOLS_VERSION`. Start an API 36 emulator and use its explicit serial.

```sh
adb devices
bash sources/qa/arabic/android/run.sh output/Sora-Arabic-Thaana .build/arabic-android emulator-5554
```

The probe runs through `app_process` in a temporary directory on the emulator. It uses Android's TextRunShaper, TextShaper and StaticLayout. The SHA-256 digest of each glyph's backing font must match the requested file. Missing glyphs, fallback and synthetic styles fail the run. Each single-direction run is compared with HarfBuzz at 1,000 px/em, with a 2 px limit on position and advance differences. Mixed paragraphs exercise bidirectional text and font selection.

Require exit code 0 and 52 configurations. Inspect `android.png` and keep it with `check.txt`, `native.tsv` and `sources.tsv`. Android results are specific to the device image recorded in the first line.
