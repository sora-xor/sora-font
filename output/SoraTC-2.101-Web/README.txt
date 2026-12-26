Sora TC 2.101 · 繁體中文 · Web

將 Web 資料夾複製到網站，並在網頁中載入 Web/sora-tc.css。
繁體中文段落請標示 zh-Hant、zh-TW、zh-HK 或 zh-MO。
瀏覽器會依照文字內容及樣式下載所需的字型檔案。

Copy the entire Web folder to your site. Keep all WOFF2 files beside the
stylesheet. Include the stylesheet once, then set the language on the page
or on individual passages. For example,

<link rel="stylesheet" href="Web/sora-tc.css">
<p lang="zh-Hant">Sora 山海之間　臺北</p>
<p lang="zh-HK">香港　搭小輪去尖沙咀</p>

Use zh-Hant or zh-TW for Taiwan, zh-HK for Hong Kong and zh-MO for Macao.
The CSS selects Sora TC followed by Sora TC Ext for rare characters. Both
families support font-weight from 100 through 800 and font-style italic.
Regular is 400. Browsers fetch files on demand. Text changes, other
characters or italics may request additional files.

Use this stylesheet on its own. Its subsets replace the complete Sora TC
webfonts and are intended for the web. Use the full TTFs for installation.
Keep OFL.txt with redistributed copies. See it for credits and license terms.
