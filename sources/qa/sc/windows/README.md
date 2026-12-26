# Sora SC on Windows

Use a Windows 10 (build 17763 or later) or Windows 11 PC with an Intel, AMD or ARM64 processor. This test uses Windows' own DirectWrite renderer. It works offline and requires no administrator account, payment, font installation or developer tools.

1. Extract the entire `SoraSC-2.100-windows-test.zip` to a short writable path, such as a new folder on your Desktop.
2. Double-click **Test Sora SC.cmd**. The launcher selects the native test for your PC. The bundled executables are unsigned. If your PC blocks them, follow your organization's software policy. The C++ source is included for local compilation.
3. Wait for the status and open the new **Results-…** folder. Keep **RESULT.TXT** and **DONE.TXT** together. Each run gets a fresh folder.

A pass requires `PASS 0` in DONE.TXT and `Launcher PASS 0` at the end of RESULT.TXT. A missing log or a nonzero code means the test is incomplete or failed. Send both files back for review if you want the result recorded. The report includes the Windows build, CPU architecture, DirectWrite version, file hashes and per-weight results. Nothing is uploaded.

## What runs

The launcher checks for a native Windows process and verifies that the two TTFs and the test executable match this 2.100 release. It rejects Wine, Windows PE and mismatched architectures. The probe creates a private DirectWrite collection and checks the selected font, variable weight, style, Pinyin marks and increasing ink. Both Regular faces must render 34,184 Han characters apiece. The remaining weights receive representative samples including rare characters. All 16 faces together produce 736 sample rasters.

The test does not certify individual applications, printers, PDF exporters or the appearance of every character.

## Review or rebuild

For an optional independent check on any computer with Python 3.10 or newer, run `python sources/qa/sc/windows/verify.py Results-123-456` from the extracted folder or project root, using your actual results path. This checks log consistency, including the two font digests, expected architecture, completion and the weight sequence.

To compile and run the underlying check yourself, open a native Visual Studio developer command prompt with the Windows SDK in the extracted folder.

```bat
cl /nologo /std:c++17 /O2 /MT /Fe:sc-check.exe sources\test_sc_windows.cpp
sc-check.exe Desktop
```

A self-built executable produces console output. The packaged launchers are tied to the original probe hashes. To rebuild the two launchers, use Python and Zig with `python sources/qa/sc/windows/build.py output`. The fonts are covered by OFL.txt. SHA256SUMS lists the contents of this kit.
