# Sora 2.100

Open [the interactive specimen](docs/index.html) to try the family offline. You can edit text, compare eight weights and matching italics, and test OpenType features with your own words and numbers.

The [reading proof](docs/proof.html) fits two A4 pages. Print at 100% with browser headers and footers off.

## Install

Choose one format. Remove older copies of Sora before installing this update.

- **Variable desktop** — Install both TTFs in [fonts/variable](fonts/variable/). The weight axis runs from Thin at 100 to ExtraBold at 800.
- **Static desktop** — Install the desired weights from [fonts/ttf](fonts/ttf/) or [fonts/otf](fonts/otf/).
- **Windows Office** — To pair a lighter text weight with a real Bold face, see the [optional Office package](documentation/Office.md).
- **Web** — Copy both variable WOFF2s in [fonts/woff2](fonts/woff2/) to your website and adjust these paths as needed.

```css
@font-face {
  font-family: Sora;
  src: url("fonts/woff2/Sora[wght].woff2") format("woff2");
  font-weight: 100 800;
  font-style: normal;
  font-display: swap;
}
@font-face {
  font-family: Sora;
  src: url("fonts/woff2/Sora-Italic[wght].woff2") format("woff2");
  font-weight: 100 800;
  font-style: italic;
  font-display: swap;
}
body { font-family: Sora, sans-serif; }
.amount { font-variant-numeric: tabular-nums slashed-zero; }
```

This core build includes Latin and Cyrillic, with support for Ukrainian, Kazakh and [Bashkir](docs/index.html?lang=ba). Try the new ₺ ₽ ₸ ₮ ₴ ₹ ₩ ₿ signs in a table. Turn on tabular figures to align amounts and slashed zero to distinguish zero from capital O.

Designed by Jonathan Barnbrook and Julián Moncada for SORA. See [OFL.txt](OFL.txt) for the license and [FONTLOG.txt](FONTLOG.txt) for changes. The [source repository](https://github.com/sora-xor/sora-font) includes build instructions and an issue tracker.

## Bashkir · Башҡорт теле

The family includes all 42 Bashkir letters in both cases. This edition uses the
same family name as other editions of Sora. Install only one edition at a time.

To self-host the variable fonts, copy [sora.css](sora.css) and the two variable
WOFF2 files with their paths intact. Link the stylesheet from your page.

```html
<link rel="stylesheet" href="sora.css">
<p lang="ba" style="font-family: Sora, sans-serif">Йондоҙҙар аҫтында</p>
```
