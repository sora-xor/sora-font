# Sora release TODO

## Word and PowerPoint on Windows

For [issue #17](https://github.com/sora-xor/sora-font/issues/17), use the **[Sora Office Windows test kit](https://github.com/sora-xor/sora-font/actions/runs/51935326919/artifacts/17906882191)**. Sign in to GitHub to download the ZIP. It contains four Office families with their own names. The multilingual fonts below are for a separate test.

- [x] [Windows GDI matched all 16 fonts](https://github.com/sora-xor/sora-font/actions/runs/51935326919/job/160573596133) from `8018f5e`, including the real Bold and Bold Italic faces. Desktop app checks remain open.
- [ ] Extract the ZIP to a writable folder on your Windows PC. Save your work, close both desktop apps and run `Test-Sora-Office.cmd`. Keep its window open while reviewing the files in the new results folder. If scripts are blocked, use the [manual test](https://github.com/sora-xor/sora-font/blob/8018f5efc03a38cc329d0d7d8e0a912b1ca2beb6/documentation/Office.md#manual-test-if-scripts-are-unavailable) in `Office.md`.
- [ ] **Word** — Open `Sora-Word.docx`. On pages 1, 5, 9 and 13, select the 12 pt and 48 pt examples and toggle **Ctrl+B** on and off. Check that the joins in **w** and stems and dots in **i** stay intact at 100% zoom. Compare with pages 3, 7, 11 and 15.
- [ ] **PowerPoint** — Open `Sora-PowerPoint.pptx`. Select the text inside the boxes and repeat on slides 1, 5, 9 and 13. Compare with slides 3, 7, 11 and 15. The four families are Sora Thin Office, Sora ExtraLight Office, Sora Light Office and Sora Medium Office.
- [ ] Save and reopen a copy in each app. Confirm the weight and italic settings persist. Close both apps and record each result at the prompts. Share `Results.txt` and both original exported PDFs privately for review. Include Windows scaling and a cropped screenshot of any missing strokes.
- [ ] **Maintainer** — Check both original PDFs with the [PDF checker](https://github.com/sora-xor/sora-font/blob/8018f5efc03a38cc329d0d7d8e0a912b1ca2beb6/sources/check_office_pdf.py) included in the ZIP. Close #17 only after both desktop apps pass the visual checks and the fix is available to users.

GitHub lists the download until March 26, 2027. The [build instructions](https://github.com/sora-xor/sora-font/blob/8018f5efc03a38cc329d0d7d8e0a912b1ca2beb6/documentation/Office.md#build-and-check) reproduce the kit from the Office branch at `8018f5e`.

## Native Windows testing for the full multilingual family

**Pending on Windows 10 or 11.** Use the 4,349-code-point release of Sora 2.100. The desktop set contains two variable TTFs, 16 static TTFs and 16 static OTFs. Test the files from the same build together. Keep the separate CJK, Egyptian and single-script families out of this check.

Use the checked-in `fonts` directory. The Hebrew spacing correction is included in all 52 files. The Windows probe checks the 34 desktop files against the [SHA-256 manifest](documentation/Multilingual.sha256) before rendering each face. It needs no Python environment, font installation, ZIP download or rebuild.

- [ ] From the repository root, run the following command in a signed-in Windows desktop session with Windows PowerShell 5.1 and .NET Framework 4.8. The checks use process-private fonts and need no permanent installation.

  ```powershell
  powershell.exe -NoProfile -STA -File .\sources\check_multilingual_windows.ps1
  ```

  To check a separate build, append `-Fonts "C:\path\to\extracted\fonts"`. This records its hashes without comparing them with the checkout. The matching [PowerShell driver](sources/check_multilingual_windows.ps1) and [C# probe](sources/check_multilingual_windows.cs) must be side by side.

- [ ] Require exit code 0, 34 passing WPF faces and 16 passing Win32 Edit faces. Review `.build\multilingual-windows\summary.txt`, `results.csv` and the 50 PNG proofs from this run. At 23 samples per face, the two checks produce 1,150 sample renderings. WPF checks the source font of each glyph run and uses the default weight for variable files. Win32 verifies the exact static TTF selected by GDI and checks for ink. Inspect the individual Win32 rows visually for fallback and missing characters.
- [ ] Open a sample in a native desktop editor such as Microsoft Word or LibreOffice Writer. Use an isolated Windows account or an existing test installation of this exact build. Install only one Sora format at a time. Check Regular, Italic, Bold and Bold Italic at body and heading sizes, reopen the saved document, and inspect print preview or an exported PDF. Confirm actual font selection for complex scripts. Include the following lines and the script samples in the C# probe.

  | Look for | Text |
  | --- | --- |
  | Attached stress marks and preserved dots on ї | Ки́їв · Украї́на · молоко́ · ё́ |
  | Right-to-left order and aligned points | שָׁלוֹם עוֹלָם |
  | Joined letters and positioned marks | الْعَرَبِيَّة · نیلا آسمان · ދިވެހި |
  | Clear upper marks and stacks | ကြည့်ရှု ရွှေ · ខ្មែរ · རྫོང་ཁ |
  | Headline, dots, loops and counters | ः ख छ ख़ १ ॿ · ฐ ๏ ๕ |

- [ ] Run the [Divehi DirectWrite check](sources/qa/thaana/windows/README.md) with the same multilingual files on Windows. Check **ދިވެހި ބަސް** and **ޤޫ ފޭ ޕޫ** in the editor, including italic at weight 445 where available. The optional DirectWrite check requires the Windows SDK and Python packages listed in its guide.

- [ ] Run the [Burmese WPF checks](sources/qa/burmese/windows/README.md#wpf-proofs) for multilingual Sora. Review the ten proofs for **ကြည့်ရှု**, **မြှိုက်**, **စက္ကန့်၂** and consecutive lines of **ကြယ်ရောင်**.

  ```powershell
  powershell.exe -NoProfile -STA -File .\sources\check_burmese_windows.ps1 -FamilyName Sora
  ```

- [ ] Inspect **لِإِعَادَةِ**, **جَزِيرَةٌ** and **ދިވެހި ބަސް** for clipped marks in fixed-height desktop controls.
- [ ] Inspect **(וַ֚)** in the fourth row of the WPF and Win32 proofs, especially Thin and Thin Italic. In a desktop editor, use a right-to-left paragraph and check the same text at body and heading sizes. The accent should clear the parenthesis and the vowel should stay attached to the letter. Check italic weight 794 if the editor supports custom variable weights.
- [ ] In row 14, check that the closing quote in **ခေါ်”** stays clear of the Burmese mark, especially in Light and Light Italic.

- [ ] Record the Git revision (`git rev-parse HEAD`), Windows build, application versions, font hashes, proof locations and any failures in the release QA notes. For a failure, record the exact face, text, size and application, fix the relevant source or test, rebuild if needed, and rerun before checking off this section. Retain the results outside the ignored `.build` directory when handing off. Wine or a browser run alone cannot close this item.
