# Multilingual spacing in Windows DirectWrite

The probe opens each font by path in an isolated DirectWrite factory. It requests no style simulation and shapes each sample with that single face. It never installs the fonts. Use this test alongside the [WPF and Win32 Edit checks](../../check_multilingual_windows.ps1) when evaluating desktop applications.

## Reproduce the run

Use Python 3.12 with the repository's [requirements](../../../requirements.txt) and a Visual Studio Developer Command Prompt for the target CPU with the Windows SDK. Start in the repository root. Use a directory containing the two Sora variable TTFs, 16 static TTFs and 16 static OTFs from the same 4,349-character edition.

```bat
set "D=%CD%\.build\directwrite-spacing"
python sources\qa\windows\spacing_directwrite.py --fonts fonts --prepare "%D%"
cl /nologo /std:c++17 /utf-8 /EHsc /O2 /MT /Fo"%D%\spacing.obj" /Fe"%D%\spacing.exe" sources\qa\windows\spacing_directwrite.cpp
pushd fonts
"%D%\spacing.exe" "%D%\samples.tsv" "%D%\proof.bin" > "%D%\run.tsv" 2> "%D%\engine.txt"
echo Exit code %ERRORLEVEL%
popd
python sources\qa\windows\spacing_directwrite.py --fonts fonts --verify "%D%" --proofs "%D%"
```

Require exit code zero at every step. Use Command Prompt for the redirected files to preserve the probe's byte encoding. The Python preparation and verification can run on another computer if the same fonts and test sources are available there. Keep the font directory structure intact. For repeatability, run the executable in a second process with different output filenames and compare both the glyph records and the capture bytes.

## Read the results

The 23 rows in [the desktop sample list](../../check_multilingual_windows.cs) cover 19 scripts. Each setting also includes the spacing and Mongolian joining cases from [the outline checks](../../check_multilingual_spacing.py). The two variable fonts are sampled at the eight named weights and at 437 and 625. The 32 static files each use their own design.

- `fonts.sha256` identifies the exact input files.
- `samples.tsv` contains the path, variable weight or zero for a static file, script representative, locale, right-to-left flag, capture flag and text. DirectWrite analyzes the representative scalar to obtain its internal script ID. The samples use horizontal single-script runs, including Mongolian. The last column always holds the text that DirectWrite renders.
- `run.tsv` records the one-based sample number, DirectWrite script ID, ascent and descent, then one field per glyph. Each field contains the glyph ID, advance, advance offset and ascender offset in a 1,000-unit em.
- `engine.txt` names the loaded engine and records totals. The probe rejects missing glyphs, simulated styles, empty textures and visible pixels outside the font's ascent and descent at 16, 32 and 64 pixels per em.
- `proof.bin` contains two sets of 23 captures at 48 pixels per em. Each texture starts with a line giving the sample number, left, top, width and height, followed by one byte of coverage per pixel. The probe averages the three DirectWrite ClearType channels. The verifier places these masks on white at their original resolution in desktop sample order. The sheets show the upright variable font at 400 and italic at 800.

Review the sheets for script-specific placement. Connected strokes and touching marks require separate inspection. The probe measures single-face glyph runs and rasterization. Application fallback, desktop controls, vertical Mongolian layout, printing and proofreading by native readers each require their own tests.

## Myanmar punctuation

For the punctuation revision, add `--quotes` to **both** Python commands. The generator appends 11 cases for every setting. Six quote sheets and six punctuation sheets cover upright and italic in variable TTF, static TTF and static OTF. Each row renders ခေါ် followed by one of these characters, from left to right.

| Sheet | Column order |
| --- | --- |
| Quotes | right double, right single, straight double, straight single |
| Punctuation | percent, exclamation, right brace, right parenthesis, slash, question, right bracket |

Variable rows use weights 100, 200, 300, 400, 437, 500, 600, 625, 700 and 800. Static rows use 100 to 800 in steps of 100. Check the clearance above the last letter in Light, then compare neighboring weights.

The verifier applies the recorded Windows advances and offsets to the outlines from each matching file. It uses HarfBuzz only to read the glyph outlines for these checks. It requires at least 24 design units of clearance around the punctuation, using the same stroked-outline test as the multilingual spacing suite. With `--proofs`, `clearance.csv` lists the horizontal space between bounding boxes. A narrow or negative projection can still have enough clearance if the outlines are separated vertically.
