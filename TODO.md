# Sora release TODO

## Word and PowerPoint on Windows

For [issue #17](https://github.com/sora-xor/sora-font/issues/17), sign in to GitHub and **[download the merged Sora Office Windows test kit](https://github.com/sora-xor/sora-font/actions/runs/51979397110/artifacts/17924381480)**. Extract it to a writable folder on your PC. These fonts have separate Office names. Existing Sora documents need to switch to those families to use the new bold links.

- [x] [Windows GDI matched all 16 font files](https://github.com/sora-xor/sora-font/actions/runs/51979397110/job/160712792084) from `680a3c5`, including the real Bold and Bold Italic faces.
- [x] Word for Mac 16.118.1 opened and printed the preformatted Word sample with the pre-merge fonts. All 16 pages used the expected faces and preserved the **w W i I l** outlines. The Windows shortcut checks below remain open.

### Set up the test

Save your work and close both desktop apps. Choose one method.

- **With the script** — Run `Test-Sora-Office.cmd` and keep its window open. It temporarily loads the fonts and creates both editable files and their PDFs. Use the new results folder that opens.
- **Without the script** — Install all 16 TTFs from the four Office folders for your Windows account. Download the [Word sample](https://raw.githubusercontent.com/sora-xor/sora-font/refs/heads/qa/multilingual-windows/documentation/office-17/Sora-Word.docx) and [PowerPoint sample](https://raw.githubusercontent.com/sora-xor/sora-font/refs/heads/qa/multilingual-windows/documentation/office-17/Sora-PowerPoint.pptx). Open them in the desktop apps and export all 16 pages and 16 slides to PDF **before editing**.

### Check Ctrl+B at 100% zoom

| Office family | Start on page or slide | Compare with Bold |
| --- | ---: | ---: |
| Sora Thin Office | 1 | 3 |
| Sora ExtraLight Office | 5 | 7 |
| Sora Light Office | 9 | 11 |
| Sora Medium Office | 13 | 15 |

- [ ] **Word** — In `Sora-Word.docx`, select the 12 pt example, press **Ctrl+B** and clear the selection. Check that the joins in **w** and the stems and dots in **i** stay intact. Select the text again and press **Ctrl+B** to restore the starting weight. Repeat on the 48 pt lines for each family.
- [ ] **PowerPoint** — In `Sora-PowerPoint.pptx`, select the letters inside each text box. Repeat the Word checks at both sizes for all four families.
- [ ] **Both apps** — Check the Italic and Bold Italic samples on the even pages and slides. Save an edited copy in each app with bold applied and confirm the family and emphasis survive reopening. Close both apps.
- [ ] **Results** — Record each app’s result at the script prompts, or write your own `Results.txt` for the manual test. Include Windows and Office versions, display scaling and any missing strokes with a cropped screenshot. For manual cleanup, remove only the Office fonts you added. Share the report and both original PDFs privately after checking their author information.
- [ ] **Maintainer** — Run the [PDF checker](https://github.com/sora-xor/sora-font/blob/680a3c59d1f502907d41e13e27b8ae57d3ae0884/sources/check_office_pdf.py) from the kit on both exports. Close #17 only after both Windows desktop apps pass the visual and PDF checks and the fix is available to users.

GitHub lists the ZIP until March 26, 2027. The [build instructions](https://github.com/sora-xor/sora-font/blob/680a3c59d1f502907d41e13e27b8ae57d3ae0884/documentation/Office.md#build-and-check) reproduce the kit at `680a3c5`.

## Windows testing for the lightweight edition

For the lightweight and full multilingual tests below, run the commands from the root of the [Sora 2.102 Windows QA checkout](https://github.com/sora-xor/sora-font/tree/6da5a043f83b3efdd63ddbfb4570b7c1cf9aa1bd). The Office test above runs from its own ZIP.

- [ ] Use both Sora 2.102 companion families. In a Windows desktop session, run the following command from the repository root. It reads the [companion fonts](https://github.com/sora-xor/sora-font/blob/6da5a043f83b3efdd63ddbfb4570b7c1cf9aa1bd/lightweight/README.md) directly and verifies their [checksums](https://github.com/sora-xor/sora-font/blob/6da5a043f83b3efdd63ddbfb4570b7c1cf9aa1bd/lightweight/SHA256SUMS).

  ```powershell
  powershell.exe -NoProfile -STA -File .\sources\check_multilingual_windows.ps1 -Lightweight
  ```

- [ ] Require exit code 0, 32 passing WPF faces and 16 PNG proofs in `.build\lightweight-windows`. Rows 16–19 and 27 use Sora Inner Asia. The other 22 rows use Sora Text. Review the [four spacing samples](#parentheses-and-marks) in rows 24–27. Compare the Hebrew accent in **(וַ֚)** and the Burmese quote in **ခေါ်”** with the full OTF proofs below.
- [ ] In a desktop editor, select the two families explicitly for their respective passages. Confirm the chosen styles survive saving, reopening and printing. Record the Windows version, app version and commit with the results. The full-family Win32 and variable font checks remain separate.

## Native Windows testing for the full multilingual family

**Pending on Windows 10 or 11.** Use the 4,349-code-point build from the [Sora 2.102 Windows QA checkout](https://github.com/sora-xor/sora-font/tree/6da5a043f83b3efdd63ddbfb4570b7c1cf9aa1bd). The desktop set contains two variable TTFs, 16 static TTFs and 16 static OTFs. Test the files from the same build together. Keep the separate CJK, Egyptian and single-script families out of this check.

Use the checked-in `fonts` directory. All 52 files include the new spacing for Bengali, Hebrew, Burmese and Dzongkha. The Windows probe checks the 34 desktop files against the [SHA-256 manifest](https://github.com/sora-xor/sora-font/blob/6da5a043f83b3efdd63ddbfb4570b7c1cf9aa1bd/documentation/Multilingual.sha256) before rendering each face. It needs no Python environment, font installation, ZIP download or rebuild.

- [ ] From the repository root, run the following command in a signed-in Windows desktop session with Windows PowerShell 5.1 and .NET Framework 4.8. The checks use process-private fonts and need no permanent installation.

  ```powershell
  powershell.exe -NoProfile -STA -File .\sources\check_multilingual_windows.ps1
  ```

  To check a separate build, append `-Fonts "C:\path\to\extracted\fonts"`. This records its hashes without comparing them with the checkout. The matching [PowerShell driver](https://github.com/sora-xor/sora-font/blob/6da5a043f83b3efdd63ddbfb4570b7c1cf9aa1bd/sources/check_multilingual_windows.ps1) and [C# probe](https://github.com/sora-xor/sora-font/blob/6da5a043f83b3efdd63ddbfb4570b7c1cf9aa1bd/sources/check_multilingual_windows.cs) must be side by side.

- [ ] Require exit code 0, 34 passing WPF faces and 16 passing Win32 Edit faces. Review `.build\multilingual-windows\summary.txt`, `results.csv` and the 50 PNG proofs from this run. Each proof has 27 rows, for 1,350 sample renderings. Use `samples.txt` to identify each row. WPF checks the source font of each glyph run and uses the default weight for variable files. Win32 verifies the exact static TTF selected by GDI and checks for ink. Inspect the individual Win32 rows visually for fallback and missing characters.
- [ ] Open a sample in a native desktop editor such as Microsoft Word or LibreOffice Writer. Use an isolated Windows account or an existing test installation of this exact build. Check for version 2.102 before testing to avoid an older copy of Sora. Install only one Sora format at a time. Check Regular, Italic, Bold and Bold Italic at body and heading sizes, reopen the saved document, and inspect print preview or an exported PDF. Confirm actual font selection for complex scripts. Include the following lines and the script samples in the C# probe.

  | Look for | Text |
  | --- | --- |
  | Attached stress marks and preserved dots on ї | Ки́їв · Украї́на · молоко́ · ё́ |
  | Right-to-left order and aligned points | שָׁלוֹם עוֹלָם |
  | Joined letters and positioned marks | الْعَرَبِيَّة · نیلا آسمان · ދިވެހި |
  | Clear upper marks and stacks | ကြည့်ရှု ရွှေ · ខ្មែរ · རྫོང་ཁ |
  | Headline, dots, loops and counters | ः ख छ ख़ १ ॿ · ฐ ๏ ๕ |

- [x] Tested [Divehi on Windows x64](output/Sora-Divehi-Platforms/README.md#windows-x64) in multilingual Sora `318da3ee`. All 34 font files passed 23,976 DirectWrite runs under CPU emulation. All 12 text-field rows and eight plain-text save-and-reopen cases passed. [Inspect the Windows captures](output/Sora-Divehi-Platforms/Windows/Windows-x64.html).
- [x] Ran the [Divehi DirectWrite check](sources/qa/thaana/windows/README.md) on native ARM64 Windows Validation OS, including italic at weight 445. All 34 multilingual files passed. All 12 Win32 EDIT rows matched the reference after sizing the field from the selected font. [Eight multiline save-and-reopen checks](output/Sora-Divehi-Platforms/Windows/Paragraph.html) also passed in four styles at 18 and 36 px. These plain-text tests reapplied each style. See the [native results and proofs](output/Sora-Divehi-Platforms/README.md#native-windows).

- [ ] Run the [Burmese WPF checks](https://github.com/sora-xor/sora-font/blob/6da5a043f83b3efdd63ddbfb4570b7c1cf9aa1bd/sources/qa/burmese/windows/README.md#wpf-proofs) for multilingual Sora. Review the ten proofs for **ကြည့်ရှု**, **မြှိုက်**, **စက္ကန့်၂** and consecutive lines of **ကြယ်ရောင်**.

  ```powershell
  powershell.exe -NoProfile -STA -File .\sources\check_burmese_windows.ps1 -FamilyName Sora
  ```

- [ ] Inspect **لِإِعَادَةِ**, **جَزِيرَةٌ** and **ދިވެހި ބަސް** for clipped marks in fixed-height desktop controls.
- [ ] Inspect **(וַ֚)** in the fourth row of the WPF and Win32 proofs, especially Thin and Thin Italic. In a desktop editor, use a right-to-left paragraph and check the same text at body and heading sizes. The accent should clear the parenthesis and the vowel should stay attached to the letter. Check italic weight 794 if the editor supports custom variable weights.
- [ ] In row 14, check that the closing quote in **ခေါ်”** stays clear of the Burmese mark, especially in Light and Light Italic.

### Parentheses and marks

- [ ] Inspect rows 24–27 in the full WPF, Win32 Edit and lightweight WPF proofs. The automated checks cannot detect touching outlines. Compare each sample in the editor at body and heading sizes and zoom in to check clearance. Use a right-to-left paragraph for Hebrew. Select the indicated family for the entire sample, including both parentheses, when testing the lightweight edition.

  | Row | Sample | Lightweight family | Check for visible space |
  | --- | --- | --- | --- |
  | 24 | Bengali **(মেনু)** | Sora Text | Between the lower vowel and the closing parenthesis, especially in Regular |
  | 25 | Hebrew **(לָאוֹר֙)** | Sora Text | Between the pashta above resh and the left parenthesis, especially in ExtraBold |
  | 26 | Burmese **(နေ့)** | Sora Text | Between the dot below and the closing parenthesis, especially in Italic |
  | 27 | Dzongkha **(རྫོང་ཁ)** | Sora Inner Asia | Between the upper vowel and the opening parenthesis, especially in ExtraBold |

### Windows test results

- [ ] Record the Git revision (`git rev-parse HEAD`), Windows build, application versions, font hashes, proof locations and any failures in the release QA notes. For a failure, record the exact face, text, size and application, fix the relevant source or test, rebuild if needed, and rerun before checking off this section. Retain the results outside the ignored `.build` directory when handing off. Wine or a browser run alone cannot close this item.
