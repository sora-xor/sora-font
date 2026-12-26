# Sora for Windows Office

Use these optional families if a document needs a light text weight and the Bold shortcut. Each folder contains four static TTFs for one independent family. They can coexist with the standard Sora family.

| Family to select | Regular and Italic drawings | Bold and Bold Italic drawings |
| --- | --- | --- |
| Sora Thin Office | Thin | Bold |
| Sora ExtraLight Office | ExtraLight | Bold |
| Sora Light Office | Light | Bold |
| Sora Medium Office | Medium | Bold |

Install all four files from the chosen folder. Restart Word or PowerPoint and select that family by its full name. Use Ctrl+B and Ctrl+I to switch styles. For example, **Sora Light Office** gives you Light for body text and Sora Bold for emphasis. The files use the standard 400 and 700 metadata for those roles. Existing documents need to be explicitly switched to the new family.

For ordinary Regular and Bold text use the main Sora family. Use the main family for CSS numeric weights, design tools and variable text.

## Quick visual check

1. Install one family and restart Word and PowerPoint. Set “Wide windows, Wi-Fi, Illinois, willow, 1111” at 12 and 48 pt in both applications.
2. Toggle Ctrl+B, Ctrl+I and both together. Inspect the joins in *w*, the stems and dots in *i* and the distinction between *I*, *l* and *1*.
3. Compare Bold with the main Sora Bold face. Save, reopen and export to PDF. Check that all four styles survive and that no strokes disappear.

## Automated Windows acceptance test

Use a signed-in Windows desktop with Word and PowerPoint, Windows PowerShell 5.1 or PowerShell 7, and Python 3.12. Run this for each supported Office version. Use the extracted Office ZIP or a checkout of the project containing `sources/check_office_windows.ps1` and `sources/check_office_pdf.py`.

1. Extract the Office ZIP to `dist\Office` inside the checkout, or use the four family directories produced there by the packaging script. For example, the first folder should contain `dist\Office\Sora Thin Office\SoraThinOffice-Regular.ttf`.
2. Install all 16 TTFs from those four directories for the test user. Replace any earlier copies of these Office families so the installed faces match the reference files.
3. Save your work and close Word and PowerPoint. Leave both closed until the test finishes. The script stops if it detects an existing session. It does not install fonts, send keystrokes, change application preferences or terminate processes.
4. From the repository root, run the following in PowerShell.

```powershell
py -3.12 -m venv .build\office-test-env
$python = (Resolve-Path .build\office-test-env\Scripts\python.exe).Path
& $python -m pip install pypdf==7.4.2 fonttools==4.69.1
powershell.exe -NoProfile -STA -File .\sources\check_office_windows.ps1 -Python $python
```

For PowerShell 7, substitute `pwsh.exe` on the last line. Use `-Fonts 'C:\path\to\Office'` to select a different directory containing the four reference folders. Use `-OutputDirectory` to choose a parent directory for new proofs.

Each run creates a unique folder under `.build\office-windows` by default. It writes a 16-page Word document, a 16-slide PowerPoint deck and a PDF from each. Each page or slide uses one family and one style. The test sets the application's Bold and Italic properties, saves the files, reopens them read-only and verifies the text, family, size and style of every sample before export.

The PDF checker requires the expected page count, searchable samples and matching embedded TrueType face names. It compares the embedded outlines of **w W i I l** with the reference TTFs, even when the PDF assigns new glyph IDs. It rejects missing fonts, unexpected substitutions and changed outlines. An exporter that converts text to pictures or paths will also fail this check.

Expect two `PASS` lines and a successful exit. Record the Windows and Office builds with the proof folder. Inspect the pages at 100% and enlarged, then do the shortcut check above. A PDF can contain the right outlines even when the screen renderer drops a stroke.

To repeat PDF validation on any supported Python host, use the same reference TTFs and Python packages. Replace the path below with the run folder.

```powershell
$run = 'C:\path\to\proofs'
& $python .\sources\check_office_pdf.py --fonts .\dist\Office "$run\Sora-Word.pdf" "$run\Sora-PowerPoint.pdf"
```


### From the extracted Office ZIP

The archive contains the same two test scripts. Keep the four font directories together. Follow the installation and Python setup steps above, then run this command from the extracted folder to use its reference fonts.

```powershell
powershell.exe -NoProfile -STA -File .\sources\check_office_windows.ps1 -Python $python -Fonts (Get-Location).Path
```
