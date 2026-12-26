# Burmese on Windows

Run from the repository root with the full desktop package in
`output/Sora-Burmese` or the multilingual edition in `fonts`. These tests
load files privately, except for the classic Notepad test, which temporarily
registers a font for the Windows session. Each folder must contain
`variable`, `ttf` and `otf`.

## WPF proofs

Run these commands in Command Prompt on Windows with Windows PowerShell 5.1.

```bat
powershell.exe -NoProfile -STA -File sources\check_burmese_windows.ps1 -FamilyName "Sora Burmese"
powershell.exe -NoProfile -STA -File sources\check_burmese_windows.ps1 -FamilyName Sora
```

Use `-Fonts PATH` for another unpacked copy. Review the 34 PNGs per family in
`.build\burmese-windows` for mark spacing, stacks and clearance between lines
of ကြယ်ရောင်. The script checks the actual glyph runs for fallback, simulated
styles, missing glyphs, vowel order, kinzi and line spacing. The two variable
files are tested at their default weight, with all eight weights covered by
the static files. Each log records 33 samples per file, including the initial
advance of ဉ and the widths of seven combinations with punctuation.

In the last row the ASCII range uses European number substitution so
`my-MM` cannot localize both sets to Burmese digits. Each `DIGITS` record
lists the glyph IDs WPF actually used for ၀၁၂၃၄၅၆၇၈၉ and 0123456789. The
validator compares all 20 with the font's character map. Only the ASCII
span has an override. Other samples retain the default Burmese locale.

If Windows blocks scripts before the test starts, the compiled probe below
runs the same WPF code. In a disposable test guest that permits locally
authored scripts, we ran the trusted checkout with `-ExecutionPolicy RemoteSigned`
on the individual `powershell.exe` command before `-File`. This
[process setting](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_execution_policies?view=powershell-5.1)
expires with that process. Leave machine, user and organization policies intact.

### Windows 11 and .NET Framework 4.8

For separate AnyCPU and x64 runs, use a 64-bit Windows 11 test machine with
the .NET SDK and the .NET Framework 4.8 Developer Pack. Both builds use the
same [WPF tests](WpfProof.cs). The [Framework entry point](FrameworkProof.cs)
records the target framework, installed release, PresentationCore version,
process and OS architecture, bitness and session. Save the console output as
well as the PNGs. On Windows on Arm, keep x64 application results separate
from results on an x64 operating system.

Build the project with its [application manifest](WpfProof.manifest).
[Windows compatibility declarations](https://learn.microsoft.com/en-us/windows/win32/sysinfo/targeting-your-application-at-windows-8-1)
let the Framework executable log the current Windows version. A standalone
compiler invocation that omits the manifest can report NT 6.2 on Windows 11.

```bat
for %A in (AnyCPU x64) do @dotnet build sources\qa\burmese\windows\WpfProof.csproj -c Release -p:BuildNet48=true -p:PlatformTarget=%A -o .build\net48-%A
for %A in (AnyCPU x64) do @.build\net48-%A\WpfProof.exe "Sora Burmese" output\Sora-Burmese .build\proof-%A > .build\compact-%A.txt 2>&1
for %A in (AnyCPU x64) do @.build\net48-%A\WpfProof.exe Sora fonts .build\proof-%A > .build\multi-%A.txt 2>&1
```

Expect 34 passes and 1,122 samples in each of the four logs. Run the Python
verification below for each output folder, replacing `.build\burmese-windows`
with `.build\proof-AnyCPU` and then `.build\proof-x64`. Record the installed
version separately from the 4.8 compile target.

### .NET 8

For .NET 8, build the same probe with the .NET 8 SDK and use the Windows
Desktop Runtime on the test machine.

```bat
dotnet build sources\qa\burmese\windows\WpfProof.csproj -c Release -o .build\burmese-probe
dotnet .build\burmese-probe\WpfProof.dll "Sora Burmese" output\Sora-Burmese .build\burmese-windows
dotnet .build\burmese-probe\WpfProof.dll Sora fonts .build\burmese-windows
```

Verify the saved measurements against HarfBuzz and check every PNG with
the Python build dependencies. This step can run on any platform.

```bat
python sources\check_burmese_wpf.py --require-digits --family "Sora Burmese" --fonts output\Sora-Burmese --proof .build\burmese-windows
python sources\check_burmese_wpf.py --require-digits --family Sora --fonts fonts --proof .build\burmese-windows
```

## Desktop text control

Use a Visual Studio Developer Command Prompt for the target architecture.
The program registers one private font at a time and checks the selected GDI
font's name, style and font tables against the source. It renders ten lines
in a multiline EDIT control and saves the actual control pixels as BMPs.
It checks the text round trip, line positions, blank rows, repeated-line
pixels, visible separation and ink width against an independent GDI draw.
Inspect the images for mark placement. Run each format in a fresh process.
After switching from a static to a variable font of the same name in one
process, EDIT can use stale glyph indices even after the font is removed.
The WPF test above separately checks which file supplied each glyph run.

```bat
if not exist .build mkdir .build
cl /nologo /utf-8 /std:c++17 /EHsc /O2 /MT /Fo.build\desktop.obj /Fe.build\desktop.exe sources\qa\burmese\windows\desktop.cpp user32.lib gdi32.lib
(for %D in (output\Sora-Burmese fonts) do @for %F in (%D\variable\Sora[wght].ttf %D\variable\Sora-Italic[wght].ttf) do @echo %F) > .build\variable.txt
(for %D in (output\Sora-Burmese fonts) do @for %F in (%D\ttf\*.ttf) do @echo %F) > .build\ttf.txt
(for %D in (output\Sora-Burmese fonts) do @for %F in (%D\otf\*.otf) do @echo %F) > .build\otf.txt
for %T in (variable ttf otf) do @.build\desktop.exe --out .build\desk-%T --pixels 44 @.build\%T.txt > .build\desk-%T.log 2>&1
```

In a batch file, double the loop variables' percent signs. Expect 4 variable,
32 TTF and 32 OTF cases with zero failures in each of the three logs.
Keep the manifests and original BMP filenames for the [capture checker](../../../check_burmese_desktop.py).
It matches each case against the input order, remeasures the ink and line
spacing in the saved control image and compares the repeated lines.

```bat
for %T in (variable ttf otf) do @python sources\check_burmese_desktop.py --manifest .build\%T.txt --log .build\desk-%T.log --proof .build\desk-%T
```

## Classic Notepad

Use the three manifests above and an isolated Windows session with English
classic Notepad. The [probe](notepad.cpp) opens a new blank Notepad process
for each file. It checks the editor font, text round trip, line positions,
ink widths against GDI and blank rows between lines at 20 px. The saved
BMPs retain the blinking caret when visible. The repeated-line comparison
allows only a full-height inverted caret at the insertion point.

```bat
cl /nologo /utf-8 /std:c++17 /EHsc /O2 /MT /Fo.build\notepad.obj /Fe.build\notepadproof.exe sources\qa\burmese\windows\notepad.cpp user32.lib gdi32.lib
for %T in (variable ttf otf) do @.build\notepadproof.exe --out .build\notes-%T --pixels 20 @.build\%T.txt > .build\note-%T.log 2>&1
```

If the system launcher redirects to Store Notepad, specify the path to the
classic executable with `--app` before the manifest. Keep the editor visible
and unobstructed for the fallback capture path. This test can change the
test profile's Notepad preferences. Check for zero failures and 4, 32 and
32 cases respectively. Store Notepad uses a different editor.

## System DirectWrite

Use a Visual Studio 2022 x64 Developer Command Prompt with the Windows SDK
and Python 3.12. The validator needs fonttools, skia-pathops and uharfbuzz.
The [workflow](../../../../.github/workflows/burmese.yml) uses the versions in
[requirements.txt](../../../../requirements.txt).

```bat
if not exist .build mkdir .build
cl /nologo /utf-8 /std:c++17 /EHsc /O2 /MT /Fo.build\Burmese.obj /Fe.build\Burmese.exe sources\qa\burmese\windows\directwrite.cpp
python sources\check_burmese_directwrite.py --fonts output\Sora-Burmese --exe .build\Burmese.exe
python sources\check_burmese_directwrite.py --fonts fonts --exe .build\Burmese.exe
```

Each edition has 4,004 runs across 77 samples, 32 static faces and 20
variable instances. DirectWrite also creates 12,012 ClearType textures per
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
python sources/check_burmese_directwrite.py --fonts output/Sora-Burmese --prepare inputs.tsv
.build\Burmese.exe inputs.tsv > positions.txt
python sources/check_burmese_directwrite.py --fonts output/Sora-Burmese --verify positions.txt
```

For a separate Windows App SDK test, place the matching architecture's
`DWriteCore.dll` beside the executable. Add `--dwritecore` to the Python
`--exe` command or run `.build\Burmese.exe --dwritecore inputs.tsv > positions.txt`.
Record the OS and engine with each result. Without that option, the probe
loads the Windows system library `dwrite.dll`.
