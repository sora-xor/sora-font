# Self-host Sora 2.101

Use this package when your site needs every character in the Sora core fonts, including combining marks, the riel sign (៛), the Sora sign (U+E000), figure spaces and encoded ligatures. Each WOFF2 contains all 683 core code points. The two files cover every weight from 100 to 800 in upright and italic.

## Add the fonts

Copy `sora.css`, `Sora.woff2`, `Sora-Italic.woff2` and `OFL.txt` into a directory such as `/assets/sora/`. Keep these four files together because the stylesheet uses relative URLs. Add the stylesheet to your HTML head.

```html
<link rel="stylesheet" href="/assets/sora/sora.css">
```

The stylesheet only registers the family. Select it on the elements that need full coverage.

```css
.price, .reference {
  font-family: "Sora Core", sans-serif;
  font-weight: 500;
  font-variant-numeric: tabular-nums slashed-zero;
}
.reference { font-style: italic; }
```

To use Sora throughout a site, set `font-family: "Sora Core", sans-serif` on `body`. The distinct CSS name keeps the bundled files separate from a hosted or installed family named Sora. The browser can fetch each style as needed. Serve WOFF2 as `font/woff2` and CSS as `text/css`.

## Check coverage

Open `test.html` alongside the files or serve the extracted folder with `python3 -m http.server 8000 --bind 127.0.0.1` and open [the test page](http://127.0.0.1:8000/test.html). Check both styles at different weights. The loading indicator confirms file loading only. To check which font drew a particular character in Chromium, inspect the sample cell under **Computed → Rendered Fonts**.

The page compares the complete fonts with the proposed `latin`, `latin-ext`, `cyrillic`, `cyrillic-ext` and `vietnamese` sets from `gfsubsets` 2025.11.4. It shows all 29 code points outside those definitions. Actual Google Fonts delivery can change. This package uses the full Sora core files directly and makes no request to Google Fonts.

## Rebuild from the Sora repository

Use Python 3.12 with `requirements-googlefonts.txt` installed. After building the core and staging its Google Fonts package, run the following at the repository root.

```sh
python sources/package_core_web.py --fonts .build/core --family dist/googlefonts/ofl/sora
```

The script checks the two webfonts against the staged TrueType coverage and writes `dist/Sora-2.101-Web/` and `dist/Sora-2.101-Web.zip`. It copies the original variable WOFF2 bytes with shorter filenames.

Designed by Jonathan Barnbrook and Julián Moncada. See [OFL.txt](OFL.txt) for the SIL Open Font License.
