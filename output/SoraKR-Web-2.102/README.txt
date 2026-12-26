Sora KR 2.102 · Web

Serve SoraKR.css and all the WOFF2 files side by side. Link the stylesheet
and set lang="ko" on Korean text. Each style loads Hangul, symbols, Latin
and Cyrillic in one file. Browsers fetch additional Hanja ranges on demand.
Use only this stylesheet on the page. Avoid preloading the Hanja files.

Open SoraKR-Print.html in Chrome and choose Print, then Save as PDF.
Turn off headers and footers. Consecutive blank rows between paragraphs
copy with the text. Download PDF also works offline.
Choose Other PDF readers for ordinary spaces without separators. If a
reader trims the page selection, choose Download PDF in this mode and
copy the full passage from the note on the first page.

To enable historical Hangul printing on another page, add
  <script defer src="SoraKR-print.js"></script>
beside the stylesheet link.
On a dedicated print page, put data-sora-kr-lines="auto" on the plain-text
article to widen the sheet for long lines. Use "a4" to fit the text to A4.
The script uses local outlines and never sends the page text anywhere.
