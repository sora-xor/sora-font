# Sora release TODO

## Native Windows testing for the full multilingual family

**Pending on Windows 10 or 11.** Use the 4,349-code-point release of Sora 2.100. The desktop set contains two variable TTFs, 16 static TTFs and 16 static OTFs. Test the files from the same build together. Keep the separate CJK, Egyptian and single-script families out of this check.

Use the checked-in `fonts` directory. The [SHA-256 manifest](documentation/Multilingual.sha256) identifies the files tested with FontBakery, Safari and Firefox. The main Windows test needs no Python environment, font installation, ZIP download or rebuild. The build scripts include newer spacing changes, so keep any new build in a different directory.

- [ ] From the repository root, run the following command in a signed-in Windows desktop session with Windows PowerShell 5.1 and .NET Framework 4.8. The checks use process-private fonts and need no permanent installation.

  ```powershell
  powershell.exe -NoProfile -STA -File .\sources\check_multilingual_windows.ps1
  ```

  The default input is `fonts\`. To check an extracted `Sora-Multilingual.zip`, append `-Fonts "C:\path\to\extracted\fonts"`. The matching [PowerShell driver](sources/check_multilingual_windows.ps1) and [C# probe](sources/check_multilingual_windows.cs) must be side by side.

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
- [ ] Inspect the pointed Hebrew sample **(וַ֚)** in Thin at text and display sizes. A later outline check found contact between the accent and punctuation at weight 100 in the browser-tested build. Record whether it is visible in the application and compare with a corrected build when available.

- [ ] Record the Git revision (`git rev-parse HEAD`), Windows build, application versions, font hashes, proof locations and any failures in the release QA notes. For a failure, record the exact face, text, size and application, fix the relevant source or test, rebuild if needed, and rerun before checking off this section. Retain the results outside the ignored `.build` directory when handing off. Wine or a browser run alone cannot close this item.
