Sora TC 2.101
Native Windows and Microsoft Word test

1. Use a Windows 11 x64 or Arm64 desktop with .NET Framework 4.8 and an
   activated desktop copy of Word. Open Word once to finish any setup,
   save your work and close Word. Use a local folder outside cloud sync.
2. Extract this entire ZIP. Keep the files together. You do not have to
   install fonts first. Use a clean account if older Sora TC or Sora TC
   Ext files are already installed.
3. Open Test-SoraTC.cmd. This runs Windows PowerShell 5.1 and the native
   DirectWrite test for the PC. The test requires permission to run local
   PowerShell scripts and executables. The launcher requests RemoteSigned
   for this PowerShell process only. It leaves system and user policies
   unchanged. Organization policies and downloaded-file restrictions apply.
4. Read Report.json in the new Results folder. PASS means all native checks
   succeeded. CHECK REQUIRED or INCOMPLETE means no sign-off. If there is
   no report, check the launcher window for a startup or file integrity error.

The kit makes missing fonts available to the current Windows session and
removes its registrations after Word closes. It compares the selected font
bytes with the included TTFs before testing Word. It leaves already installed
fonts and running documents alone. If the test is interrupted, signing out
unloads temporary fonts. If the system has trouble seeing temporary fonts,
install the eight files in Desktop on a clean Windows test account, reopen
the session and run the test again.

WPF.xps is the independent Windows printing proof. The test compares the
embedded outlines and rendered ink before checking the exact text and
supplementary character clusters. Some WPF writers replace surrogate
pairs with spaces. Treat this as a search and copy failure even if the
page looks correct. Review the Word tests separately in Report.json.

The Word folder contains a DOCX, PDF and XPS. Each has eight pages with one
test line per page. Pages 1 to 4 use Sora TC. Pages 5 to 8 use Sora TC Ext.
Each group runs through Regular, Bold, Italic and Bold Italic in order.
The test script reopens the DOCX and compares the XPS glyphs with the
shipped outlines. It checks that each glyph fits on the page and compares
rendered ink with an unclipped copy at 192 dpi. Check both groups visually
in the PDF as well.

For a separate PDF check on any computer with Python 3.12, pypdf and
fontTools, run this command from the extracted kit, replacing PATH.pdf with
the path to the exported Word PDF.

python check_tc_word_pdf.py "PATH.pdf" --fonts Desktop --cases tc_word_cases.json

To check for invisible or clipped text, use pypdf, pypdfium2 and Pillow
and run the following command. Use a new file name for the preview.

python check_tc_word_ink.py "PATH.pdf" --preview "Proof.png"

This compares each page with an unclipped reference at 288 dpi. It expects
one line of black text per white page. Rotated pages and nested PDF forms
need separate review. Both PDF checks are independent of Report.json.

The scripts have no upload step. Word may include the signed-in user's
name in document metadata. Keep the generated files local unless you
choose to share them. Report.json contains the run status and diagnostics.
The full repertoire spans both families. This test deliberately assigns
the rare characters to Sora TC Ext. It does not verify automatic fallback
in other applications or physical printer output.

繁體中文
請在已啟用桌面版 Word 的 Windows 11 電腦上解壓縮整個檔案。
儲存文件並關閉 Word，執行 Test-SoraTC.cmd。測試會暫時載入所需的字型，
並在結束時卸載。請查看 Results 資料夾中的 Report.json。
只有 PASS 表示所有原生測試都已通過。測試不會自動上傳結果。
