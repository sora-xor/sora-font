# Sora SC 2.100 in Microsoft Word

**Word for Mac displayed and printed all four styles.** The [copyable proof](SoraSC-Word-copy.pdf) preserves the Pinyin spacing in both tested PDF readers. The [original Word print](Word-original.pdf) shows the same page, but PDFium drops spaces around some combining marks when copying.

## What ran

On December 26, 2026, Microsoft Word for Mac 16.118.1 opened the [current DOCX](SoraSC-Word.docx) and the [compatibility DOCX](compatibility/SoraSC-Compatibility.docx) in read-only mode on macOS 27.3. Both documents were reviewed onscreen and printed to local PDFs using the macOS print dialog. No sign-in, subscription or trial was used. The two release TTFs were registered for the macOS session and then unregistered.

The [installer](https://learn.microsoft.com/en-us/officeupdates/update-history-office-for-mac) was signed by Microsoft Corporation and notarized by Apple. The extracted application passed macOS code signature verification. Its package was `Microsoft_Word_16.118.26121929_Installer.pkg` with SHA-256 `000b02e4ea30c7d13311e26ca21cde0def0629a793a8e520deb73519d37d6279`.

| Check | Result |
| --- | --- |
| Face selection | Both originals embedded Sora SC Regular, Italic, Bold and Bold Italic. Every non-whitespace character used Sora SC. A Calibri resource contributed only a space. |
| Chinese | The current document preserved all 101 Han occurrences and the compatibility document preserved all 90. Both include nine rare characters above U+FFFF. |
| Pinyin and punctuation | Both documents displayed composed and decomposed input, nasal tones, full-width forms and the two distinct ellipsis characters U+2026 and U+22EF. |
| Current DOCX print | pypdf preserved all 23 lines. PDFium dropped internal spaces on lines 15, 16 and 20. |
| [Compatibility print](compatibility/Word-original.pdf) | pypdf preserved all 21 lines. PDFium changed internal spacing on eight lines, including repeated spaces. |
| [Copyable PDF](SoraSC-Word-copy.pdf) | Both readers preserved all 23 lines. Thirty individual marked letters have Unicode replacement text in PDF ActualText spans. The font files and drawing commands are unchanged. |

The tests compare lines after NFC normalization and removal of trailing ASCII spaces. They preserve internal spacing for comparison. PDFium rendered the original and labelled copy identically at 72, 144 and 288 dpi. Poppler also produced identical pages at 110 dpi. pypdf warns about an unused object at offset zero in the two original Quartz prints. Both readers opened and processed the pages.

The test covers opening, viewing and printing in Word for Mac. It does not cover document editing, Office for Windows, Excel or PowerPoint. The full Han repertoire is tested separately in DirectWrite.

## Recheck the results

The [verification log](Verification.txt) records the original hashes and exact lines affected. Use Python with pypdf 6.21.4, pypdfium2 5.13.0 and Pillow. From the project root, run the following commands. The second command uses a new output name and leaves the original alone.

```sh
python3 sources/qa/sc/word/verify.py
python3 sources/qa/sc/word/prepare_copy.py output/SoraSC-2.100-Word/Word-original.pdf new-proof.pdf
```

The [copy utility](../../sources/qa/sc/word/prepare_copy.py) only handles simple, untagged Word for Mac Quartz prints containing standalone Sora SC nasal tones. It checks the rendering and text before writing. It refuses the compatibility sample because the readers still disagree about repeated spaces. Keep the original Word document and print.
