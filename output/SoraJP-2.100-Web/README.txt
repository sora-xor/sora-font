Sora JP 2.100 ・ Web

Web フォルダーをサイトにコピーして sora-jp.css を読み込みます。
日本語の文章には lang="ja" を指定してください。
ひらがな・カタカナ・JIS 第1水準漢字などをまとめて読み込みます。
そのほかの漢字は必要に応じてダウンロードされます。

Copy the entire Web folder to your site. Serve the WOFF2 files next to
sora-jp.css. Load just this stylesheet and mark Japanese passages with
lang="ja". Avoid preloading the fonts. The browser selects the files.

<link rel="stylesheet" href="Web/sora-jp.css">
<p lang="ja">Sora 空　そら・ソラ・ｿﾗ</p>
<p lang="ja" style="font-feature-settings: 'hwid' 1">ひらがな</p>

Upright and italic both support weights 100 to 800. Each style has one
file for kana, Latin, Cyrillic, symbols and the 2,965 JIS level 1 kanji.
Further kanji load on demand. This delivery option retains the complete
Sora JP character set. Use the desktop TTFs for installation.

Keep OFL.txt with redistributed copies. It includes the license and credits.
