Sora 2.100 | Windows Office check

Use a signed-in Windows desktop with Word and PowerPoint installed and
activated. Save your work. Close Word and PowerPoint, including any blank
or hidden documents. Use a test account without older Sora fonts if possible.

1. Extract the entire ZIP into a short local path such as C:\SoraTest.
2. Double-click Run.cmd once. Allow Word and PowerPoint to finish. Avoid
   opening other Office documents while the test is running.
3. Find Sora-Results-*.zip beside Run.cmd. Review its contents before sharing
   it. Return that ZIP for font and PDF verification, even on a partial run.
   If no ZIP was created, share the message from the console instead.

The runner uses Windows PowerShell 5.1 and session-only Windows font loading.
It has no Python dependency, installer or network upload. An organization
may restrict running local scripts. Follow that policy. Nothing here requires
disabling security settings or running as administrator.

Both apps make a new test document, save it, reopen it, check every text
row and style, and export a PDF. Each document contains 20 pages or slides.
The first 16 check Regular, Italic, Bold and Bold Italic in the four Sora
Office families. The final four use the complete multilingual Sora typeface
in those styles with Bashkir letters, currency signs and English controls.

The test temporarily loads 20 fonts for the Windows session, then releases
them. If the process is interrupted, signing out clears the temporary fonts.
No user documents are opened. The results ZIP contains only these new files
when available.

  run.json and fonts.sha256
  Sora-Word.docx and Sora-Word.pdf
  Sora-PowerPoint.pptx and Sora-PowerPoint.pdf

Office may add its usual author and organization metadata to these files.
The run record contains Windows and Office versions and any errors. No files
are uploaded automatically. EXPORTED means both applications saved and
reopened the requested text and styles. Checking embedded PDF outlines and
viewing the results are separate steps.

Open the PDFs and inspect the last four pages at 100% and enlarged. The
Bashkir pairs and eight currency symbols should be distinct, with no missing
boxes, clipped marks or collisions. Rerun from a fresh folder after a fix.
