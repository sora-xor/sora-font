# Sora desktop release checks

## Word and PowerPoint

Use [the kit instructions](README.txt) for a Windows run. The portable kit tests 16 style-linked Sora Office faces and the Regular, Italic, Bold and Bold Italic faces from the 4,349-character TrueType family. It uses the same Word and PowerPoint automation as the [16-face test](../../check_office_windows.ps1). The two applications run outside the PowerShell process, so the kit uses [Windows session font registration](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-addfontresourceexw) and removes those registrations at the end. It leaves existing Office sessions alone.

Build from the extracted full release and the corresponding Sora Office ZIP. Use the project Python environment with FontTools installed.

```sh
python sources/qa/office/build_kit.py --fonts fonts --office dist/Sora-GoogleFonts-Review/Sora-2.100-Office.zip
```

Keep the exact test kit with its returned results. The Word document and presentation each have 20 cases. The last four test both cases of Bashkir-specific letters, eight currency signs and the same English controls as the first 16. Automated evidence cannot replace reviewing the rendered text at normal and enlarged sizes.

Use Python 3.12 with FontTools and pypdf to check a returned bundle on any supported host. Pass the original kit and the ZIP created beside Run.cmd. The validator reads the documents and PDFs without launching Office, running code from either ZIP or uploading any files.

```sh
python sources/qa/office/verify_results.py --kit dist/Sora-Windows-Office-Test.zip --results Sora-Results-EXAMPLE.zip
```

An **EXPORTED** run records both application versions and confirms that the documents reopened with their requested styles. The validator then checks the font digests, page and slide breaks, proof text, selected sizes, embedded PDF font names and representative Latin and Bashkir outlines. Keep failed reports and identify which application, style and row need review.

## Static desktop and web coverage

The separate lightweight desktop edition has two families per weight and slant. The web edition uses a single full CFF webfont for each style. Neither of these packages is the 20-face TrueType Office test kit.

```sh
python sources/package_multilingual_static_web.py --fonts fonts
python sources/qa/office/check_split.py dist/Sora-Multilingual-Lightweight.zip --reference fonts --combined --json release-checks.json
```

Use the full OTF reference files for that exact build. The second command compares each weight and slant with its source, including Microsoft names, character mappings, script runs, positioning, advances and outlines. It runs the default FontBakery size check on the extracted files. For the complete Universal result, also supply `--reports` and `--tested` with the Universal JSON reports and their matching desktop inputs.
