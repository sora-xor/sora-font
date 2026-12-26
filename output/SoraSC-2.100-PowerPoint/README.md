# Sora SC 2.100 in Microsoft PowerPoint

**PowerPoint for Mac displayed and printed all four styles.** The [copyable proof](SoraSC-PowerPoint-copy.pdf) preserves all seven lines, including their spaces, in pypdf and PDFium. The [original print](PowerPoint-original.pdf) and [test slide](SoraSC-PowerPoint.pptx) are available for comparison.

## What ran

On December 26, 2026, Microsoft PowerPoint for Mac 16.118.1 opened the local slide in read-only mode on macOS 27.3. I inspected the slide onscreen and saved a PDF using the macOS print dialog. This used no sign-in, trial or subscription. The two release TTFs were registered only for the session and then unregistered.

The [Microsoft installer](https://learn.microsoft.com/en-us/officeupdates/update-history-office-for-mac) carried a Microsoft Corporation signature and Apple notarization. The extracted app passed macOS code signature verification. The package was `Microsoft_PowerPoint_16.118.26121929_Installer.pkg` with SHA-256 `17b53a43ab24f8d0175a76ec7496ce1b3ec6029d331ec02986c0bb11c5510d13`.

| Check | Result |
| --- | --- |
| Face selection | Every non-whitespace character in the print matched the style requested by the slide. The PDF embedded Regular, Italic, Bold and Bold Italic. |
| Chinese | All four styles rendered the same mixed Chinese and Latin sentence. The slide also included nine rare Han characters above U+FFFF, full-width digits and distinct U+2026 and U+22EF ellipses. |
| Original print | Both readers preserved all non-whitespace text. pypdf omitted spaces on lines 2 through 7. PDFium omitted spaces on the Pinyin line only. |
| Copyable proof | Both readers recovered all seven lines after NFC normalization, including the spaces between marked letters. PDFium rendered both PDFs identically at 72, 144 and 288 dpi. Poppler matched at 110 dpi. |

The slide has eleven text boxes. Each style name and its sample occupy the same printed line. The check compares those two boxes with a single space between them. PowerPoint positions some text without encoding the intervening space. The separate proof restores 20 spaces at the ends of text objects and supplies Unicode replacement text for ten Pinyin clusters. Those corrections apply only to this specimen. The original slide, print and font files are unchanged.

This test covers viewing and printing in PowerPoint for Mac. Editing and Windows Office applications remain untested. The [Word for Mac report](../SoraSC-2.100-Word/README.md) covers two DOCX formats.

## Verification

The [verification record](Verification.txt) includes file digests, face counts and reader results. With Python, pypdf 6.21.4, pypdfium2 5.13.0 and Pillow, run the [check](../../sources/qa/sc/powerpoint/verify.py) from the project root. The optional second command writes to a new file only.

```sh
python3 sources/qa/sc/powerpoint/verify.py
python3 sources/qa/sc/powerpoint/verify.py --write new-slide-proof.pdf
```
