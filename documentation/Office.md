# Sora for Word and PowerPoint on Windows

These optional families give Ctrl+B a real Sora Bold face when the body text is light. In the standard Sora family, Bold pairs with Regular. The lighter weights have separate Windows menu names and may receive simulated bold.

| Choose this family | Body text | Ctrl+B |
| --- | --- | --- |
| Sora Thin Office | Thin | Bold |
| Sora ExtraLight Office | ExtraLight | Bold |
| Sora Light Office | Light | Bold |
| Sora Medium Office | Medium | Bold |

Each family has four static TTFs. Its Regular and Italic styles use the chosen body weight. Its Bold and Bold Italic styles use the original 700 drawings and hinting. The new names let the families coexist with Sora. Existing documents need to be switched to the Office family explicitly.

## Test issue 17 on a Windows PC

Use the desktop editions of Word and PowerPoint. Keep your results local until you have reviewed them. Office files and PDFs may contain author information.

1. Extract the ZIP to a writable folder. Save your work and close both apps.
2. Run **Test-Sora-Office.cmd** and leave its window open. It loads missing families for this test session, checks all 16 files against Windows font selection and creates a DOCX, a PPTX and two PDFs. It reopens both documents before exporting. No Python or permanent font installation is needed.
3. In the results folder, open **Sora-Word.docx** in Word and **Sora-PowerPoint.pptx** in PowerPoint. Work on the editable text. In PowerPoint, select the letters inside the text box.
4. Use the checklist below. Close the files without saving changes. Return to the command window and record each result. The script unloads the fonts it added. Keep **Results.txt** and the two original PDFs for verification.

### Visual checklist

Each sample starts in Regular. Use the following pairs in both applications.

| Family | Test page or slide | Compare with Bold |
| --- | ---: | ---: |
| Thin | 1 | 3 |
| ExtraLight | 5 | 7 |
| Light | 9 | 11 |
| Medium | 13 | 15 |

- [ ] **Word** — At 100% zoom, select the 12 pt sample and press Ctrl+B. Repeat on the 48 pt lines. Check all four families. The joins in **w** and the stems and dots in **i** must remain intact. Press Ctrl+B again to restore the starting weight.
- [ ] **PowerPoint** — Repeat the same steps at 100% zoom. Check the letters after clearing the selection as well. Compare each result with the Bold slide.
- [ ] **Both apps** — Check the Italic and Bold Italic pages and slides directly after each upright sample. Save and reopen a copy of each edited file. Check that the selected family and emphasis persist.
- [ ] Record the Windows and Office versions, zoom and display scaling. For a failure, include the app, family, size and a cropped screenshot. Include any error if the script stopped.

### Manual test if scripts are unavailable

Install all four TTFs from each family folder for your user, then start both apps. In a new document and a new slide, enter “Wide windows, Wi-Fi, Illinois, willow, 1111” at 12 pt and “Wide windows” at 48 pt. For each family in the table, select its full Office name and follow the visual checklist. Export a PDF from each app with the regular and bold examples side by side. Report the two results separately.

## Build and check

From a checkout with the project requirements installed, run `python sources/package_office.py` to create `dist/Sora-2.100-Office.zip`. The script uses the current static TTFs in `fonts/ttf`. It checks the style links, hinting, outlines and layout data and runs OpenType Sanitizer.

To check only the Windows font mapper, run the following from the extracted ZIP. This loads fonts privately for the test process. It does not exercise Word or PowerPoint.

```powershell
powershell.exe -NoProfile -STA -File .\sources\check_office_windows.ps1 -Fonts . -GdiOnly
```

To check the two original PDF exports on a computer with Python, fontTools and pypdf, run the following from the extracted ZIP, replacing the example folder with the results folder.

```powershell
python .\sources\check_office_pdf.py --fonts . .\Results\Sora-example\Sora-Word.pdf .\Results\Sora-example\Sora-PowerPoint.pdf
```

The checker looks for the expected embedded faces and outlines of **w W i I l** across the 16 pages of each PDF. The visual shortcut checks remain necessary because a screen rendering failure may leave the exported PDF intact.
