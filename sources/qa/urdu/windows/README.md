# Sora Urdu on Windows

This console test opens individual font files through an isolated DirectWrite
factory. The files stay private to the process. Shaping uses an explicit
font face, so an installed font cannot supply a missing letter.

## Build and run

Use Windows 11 and a Visual Studio 2022 Developer Command Prompt for x64
or ARM64 with the C++ build tools and Windows SDK installed. The Windows SDK
must provide DWrite_3.h with IDWriteFactory6 for variable font instances.
Run these commands from the repository root.

~~~bat
if not exist .build\ur-platform\windows mkdir .build\ur-platform\windows
cl /nologo /O2 /MT /EHsc /std:c++17 /utf-8 /Fo.build\ur-platform\windows\directwrite.obj /Fe.build\ur-platform\windows\SoraUrduCheck.exe sources\qa\urdu\windows\directwrite.cpp /link kernel32.lib
.build\ur-platform\windows\SoraUrduCheck.exe output\Sora-Urdu
~~~

The source uses UTF-8 Urdu literals. The compiler links the C runtime
statically and loads the system dwrite.dll at runtime through Kernel32.
No DirectWrite import library, .NET runtime or font installation is needed.

Pass the unpacked edition root containing the ttf, otf and variable
directories. Add a final argument of ttf, otf or variable to test one format.
For example, to inspect a variable-only build and capture the UTF-8 log in
Command Prompt, run the following command.

~~~bat
.build\ur-platform\windows\SoraUrduCheck.exe .build\urdu-fonts variable > .build\ur-platform\windows\variable.log
~~~

For a separate test of Microsoft's redistributable DirectWrite implementation,
place the matching architecture's DWriteCore.dll from the Windows App SDK
beside the executable and use the explicit option below. It loads only that
copy of the library. Record which implementation and OS produced each log.

~~~bat
.build\ur-platform\windows\SoraUrduCheck.exe --dwritecore output\Sora-Urdu
~~~

## Optional raster proofs

Place `--proof` before the edition path and after `--dwritecore` if present.
The command writes one bitmap per selected format in the current directory,
replacing any existing proof with the same filename.

~~~bat
.build\ur-platform\windows\SoraUrduCheck.exe --proof output\Sora-Urdu
.build\ur-platform\windows\SoraUrduCheck.exe --dwritecore --proof output\Sora-Urdu variable
~~~

Open `SoraUrdu-ttf.bmp`, `SoraUrdu-otf.bmp` and `SoraUrdu-variable.bmp` at
100% zoom. Compare the slope in Urdu and Arabic, then check vowel positions
and the dots below peh. Rows show upright and italic at 18, 24, 36 and 48 px.
DirectWrite rasterizes each shaped run with natural symmetric rendering.
The proof averages the three subpixel coverage values for a grayscale image
independent of display orientation. Empty or clipped runs fail the test.

## Reading the result

A full run checks 48 face instances across eight weights, two styles and
three formats. Each line reports the language, sample, glyph IDs, advances,
horizontal and vertical offsets, and the vertical ink range in font units.
An exit code of 0 means all checks passed. Code 1 indicates a failed check,
and code 2 indicates an invalid invocation or a Windows API failure.

The probes compare the Urdu and Arabic forms of مسلسل, check descending
joins with vowels, verify lam-alef substitution and look for missing ink,
synthetic styling and overlapping marks. The line tests measure clearance
at 1.65 em for plain text and 2 em for vowelled text. These are design-unit
checks. Review screen rendering, installation and app-specific line spacing
separately.

For a second check, redirect the full console output to a UTF-8 file from
Command Prompt. With the repository Python environment active, compare
the results against HarfBuzz on the identical release.

~~~bat
.build\ur-platform\windows\SoraUrduCheck.exe output\Sora-Urdu > .build\ur-platform\windows\results.txt
python sources\qa\urdu\windows\compare.py .build\ur-platform\windows\results.txt output\Sora-Urdu
~~~

The comparison expects all 672 runs. It requires matching glyph IDs and
advances and allows one design unit of rounding in mark positions.
