# Burmese on Windows

Run from the repository root with multilingual Sora in `fonts`. Both tests
load files privately. Each folder must contain `variable`, `ttf` and `otf`.

## WPF proofs

Run this command in Command Prompt on Windows with Windows PowerShell 5.1.

```bat
powershell.exe -NoProfile -STA -File sources\check_burmese_windows.ps1 -FamilyName Sora
```

For the optional compact edition, use `-FamilyName "Sora Burmese" -Fonts PATH` with its own unpacked font tree. Review the ten PNGs per family in
`.build\burmese-windows` for mark spacing, stacks and clearance between lines
of ကြယ်ရောင်. The script checks the selected file, simulated styles, missing
glyphs, vowel order, kinzi and line spacing.

## System DirectWrite

Use a Visual Studio 2022 x64 Developer Command Prompt with the Windows SDK
and Python 3.12. The validator needs fonttools, skia-pathops and uharfbuzz.
Use the versions in
[requirements.txt](../../../../requirements.txt).

```bat
if not exist .build mkdir .build
cl /nologo /utf-8 /std:c++17 /EHsc /O2 /MT /Fo.build\Burmese.obj /Fe.build\Burmese.exe sources\qa\burmese\windows\directwrite.cpp
python sources\check_burmese_directwrite.py --fonts fonts --exe .build\Burmese.exe
```

Each edition has 3,276 runs across 63 samples, 32 static faces and 20
variable instances. DirectWrite also creates 9,828 ClearType textures per
edition at 16, 32 and 64 px. Blank textures and ink outside the vertical
line box fail the run. The validator compares visible glyphs and positions
with HarfBuzz and checks outline clearance. The current line steps are
1.7 em for Sora Burmese and 1.84 em for multilingual Sora. The
[validator](../../../check_burmese_directwrite.py) permits alternate
anchors only in ပေါ်နှုံ and ရွှဲ after checking placement and clearance.
These can account for 104 placements across the 52 instances.

## Separate test machine

Generate a manifest with a relative font path. Keep identical fonts at that
path on both machines. Run the middle command in Windows Command Prompt
to preserve the probe's output bytes. Verify the returned text file on
the original machine with the same source revision.

```text
python sources/check_burmese_directwrite.py --fonts fonts --prepare inputs.tsv
.build\Burmese.exe inputs.tsv > positions.txt
python sources/check_burmese_directwrite.py --fonts fonts --verify positions.txt
```

For a separate Windows App SDK test, place the matching architecture's
`DWriteCore.dll` beside the executable. Add `--dwritecore` to the Python
`--exe` command or run `.build\Burmese.exe --dwritecore inputs.tsv > positions.txt`.
Record the OS and engine with each result. Without that option, the probe
loads the Windows system library `dwrite.dll`.
