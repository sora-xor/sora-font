# Sora · Монгол хэл

Open Sora-Mongolian.html in a browser to try the fonts offline. The first
sample is traditional Mongolian. Go back one sample for Cyrillic. Click
the text to edit it, or choose a character in the glyph browser.

Open Sora-Mongolian-Reading.html for side-by-side vertical and Cyrillic
paragraphs. Choose a weight and size, compare the upright and italic
versions, or print both on one sheet.

For desktop use, install the two variable TTF files. They share the Sora
family name with other editions. Use one edition at a time. Both the
upright and italic fonts support weights from 100 to 800.

For 3–13 px text, enable automatic optical sizing. On the web, use
`font-optical-sizing: auto`. To reproduce a specific size, set the
`opsz` axis to the pixel size, for example `font-variation-settings: "opsz" 6`
for 6 px labels. The standard drawing starts at 14. Below 3 the axis
stays at its strongest setting.

For apps without optical sizing, the static package includes Sora Tiny
for 3–4 px, Sora Mini for 5–6 px, Sora Micro for 7–9 px and Sora Small
Text for 10–13 px.
All four offer Thin and ExtraBold in upright and italic. At 3–4 px,
dots and counters can still merge. Use short labels, check the target
display and increase the size for text that needs to be read reliably.

For websites, use the two WOFF2 files with font-weight set to 100 800.
Use lang="mn" for horizontal Cyrillic. For traditional writing use
lang="mn-Mong" with the following CSS.

```css
:lang(mn-Mong) {
  font-family: Sora, sans-serif;
  writing-mode: vertical-lr;
  text-orientation: sideways;
  letter-spacing: normal;
}
```

Keep each word together so the letters can join. The tabular figures
option (tnum) aligns Latin and Mongolian numbers and the tugrik sign ₮.

The font includes 、。〈〉《》「」『』！（），：；？［］ and the ideographic space.
It also supports ∙ and the vertical parentheses ︵ and ︶ in existing text.
The second vertical sample shows the double angle brackets in use.

Sora is by Jonathan Barnbrook and Julián Moncada. Traditional forms and
OpenType rules were adapted from Noto Sans Mongolian by the Monotype
Design Team. See OFL.txt for the copyright notices and license.
