# Mongolian in Sora · Монгол хэл

[![Thin, Regular and ExtraBold traditional Mongolian with Cyrillic and English](../docs/sora-mongolian.png)](../docs/index.html?lang=mn-Mong)

Try [Mongolian Cyrillic](../docs/index.html?lang=mn) or [traditional Mongolian](../docs/index.html?lang=mn-Mong) in the specimen. Both scripts use Sora’s 100–800 weight axis in upright and italic.

Open the [offline reading proof](../output/Sora-Mongolian/Sora-Mongolian-Reading.html) in a browser to compare the same passage in both scripts. Select a weight, choose **Both** to place upright and italic together, and use the slider to check text from 3 to 34 px. **Print** puts both styles on one A4 sheet.

For small text, select **Thin** or **ExtraBold** and toggle **Optical sizing** to compare the drawings at the same size. See both scripts on a 1× display at [3–4 px](Mongolian-tiny.png), [5–6 px](Mongolian-mini.png), [7–9 px](Mongolian-micro.png) and [10–13 px](Mongolian-optical-sizes.png).

The variable fonts have an optical size axis (`opsz`) from 3 to 14. Smaller values strengthen Thin strokes and open the counters and spacing of ExtraBold Cyrillic. In traditional text, the dots of NA, GA and SHA have more room. The joining stroke stays continuous.

At 10–13 px only Thin and ExtraBold change among the named weights. Below 10 px the correction tapers through ExtraLight, Light, SemiBold and Bold to keep the weights in order. Regular and Medium stay unchanged. The default of 14 keeps the standard drawings. Below 3 px the axis stays at 3.

At 3–4 px, the traditional joining stroke moves closer to the middle of a pixel row. The dots of NA, GA and SHA and the punctuation have more ink. In Cyrillic, Thin gains stronger stem ends and ExtraBold gains more space between letters. See the [enlarged comparison](Mongolian-tiny-detail.png). At these sizes, fine dots and counters can still merge on a 1× screen. Check short labels on the target display and increase the size if people need to read them reliably.

On the web, use `font-optical-sizing: auto`. To reproduce the proof exactly, match the axis to the pixel size, for example `font-variation-settings: "opsz" 4` at 4 px. Desktop apps may tie optical size to points or leave it at the default.

For apps without optical sizing, choose a fixed family. Each includes Thin and ExtraBold in upright and italic and can coexist with Sora.

| Label size | Family | Optical size |
| --- | --- | ---: |
| 3–4 px | [Sora Tiny](../output/Sora-Mongolian/tiny/) | 3.5 |
| 5–6 px | [Sora Mini](../output/Sora-Mongolian/mini/) | 5.5 |
| 7–9 px | [Sora Micro](../output/Sora-Mongolian/micro/) | 8 |
| 10–13 px | [Sora Small Text](../output/Sora-Mongolian/small-text/) | 11.5 |

For continuous reading, start with Regular or Medium at 16 px.

Install both [variable TTFs](../output/Sora-Mongolian/variable/) for desktop use. If your application needs separate files for each weight, choose the [static TTFs](../output/Sora-Mongolian/ttf/) instead. Use the [WOFF2 files](../output/Sora-Mongolian/woff2/) on the web. The standard editions share the family name Sora. Install one edition and format at a time.

## Setting text

For Cyrillic, use ordinary horizontal text with the language set to Mongolian. All 35 uppercase and lowercase letters are included, with Өө and Үү. Turn on tabular figures for aligned prices. The tugrik sign ₮, the Latin digits and the traditional digits ᠐᠑᠒᠓᠔᠕᠖᠗᠘᠙ then share the same advance.

Traditional Mongolian reads down the page, with each new column to the right. Use an application that supports Mongolian shaping and vertical layout. For the web, load [Sora’s webfonts](../README.md#use-on-the-web) and apply the following styles. [W3C Mongolian layout requirements](https://www.w3.org/TR/mlreq/)

```html
<p lang="mn">Үүлгүй хөх тэнгэр</p>
<p lang="mn-Mong">ᠮᠣᠩᠭᠣᠯ ᠪᠢᠴᠢᠭ</p>
```

```css
:lang(mn) {
  font-family: Sora, sans-serif;
}
:lang(mn-Mong) {
  writing-mode: vertical-lr;
  text-orientation: sideways;
  letter-spacing: normal;
  line-height: 1.35;
}
```

Keep each word together so the layout engine can choose the joining forms before turning the run into a column. Extra tracking can break the connections. In a horizontal-only editor you may see the whole word on its side.

Use normal word spacing. The traditional forms leave a short gap before a separated final vowel, a larger gap before a suffix and a full space between words. Keep the original vowel separators and narrow no-break spaces when pasting text. Replacing them with ordinary spaces can change both the spacing and the letter shapes.

## CJK punctuation

The Mongolian edition includes **、。〈〉《》「」『』！（），：；？［］** and the ideographic space (U+3000). Both halves of each bracket pair are available in upright and italic at every weight. The fullwidth marks and ideographic space each occupy one em.

![Sora Mongolian with angular and corner brackets in horizontal and vertical text](Mongolian-punctuation.svg)

In the [tester](../output/Sora-Mongolian/Sora-Mongolian.html), go forward one sample to see **《ᠪᠢᠴᠢᠭ》**. The traditional Mongolian glyph grid includes all 19 visible marks. The font also supplies vertical alternates through the OpenType `vert` feature for applications using native vertical layout. In the sideways CSS example above the browser turns the entire run, so leave the feature at its default.

Existing articles sometimes use **∙** between initials and **︵︶** around abbreviations. Sora includes these three characters. Keep the paragraph language on any embedded acronyms so the closing parenthesis follows the same orientation as the opening one.

## Drawing and shaping

The common O and U loops have the broad shoulders of Sora’s Latin **o**. As weight increases, the loops widen to keep the inside space open. The spine runs at half the height of an English capital in the unrotated drawing. The italic leans nine degrees about that spine, keeping adjacent letters joined.

The comma and full stop use the square shape of the Latin period with less variation in dot size from Thin to ExtraBold. The traditional zero shares the Latin zero’s outline. The tugrik uses Sora’s **T** and two diagonal bars.

The [before-and-after proof](Mongolian-review.svg) shows how the Thin joins and ExtraBold dots, rings and curls changed during review. See the [release checks and remaining review](Mongolian-review.md) for the scope of the tests.

The [rare joins proof](Mongolian-joins.svg) shows how the dots and hooks fit together at four weights. After the font selects the positional forms and ligatures, a required contextual rule extends the joining stroke for specific pairs. This keeps the spine continuous with the default letter spacing.

The font covers 171 assigned characters in the Mongolian and Mongolian Supplement blocks. OpenType rules select isolated, initial, medial and final forms, contextual ligatures and vowel harmony variants. The font handles all four free variation selectors and the Mongolian vowel separator. For suffixes it also accepts the older narrow no-break space convention. See [Unicode, chapter 13, Mongolian](https://www.unicode.org/versions/Unicode16.0.0/core-spec/chapter-13/).

## Building and checking

The default family includes traditional Mongolian. The core includes Cyrillic and ₮. To build only the core and the shared Mongolian script, including [Manchu](Manchu.md), set up the [build environment](Building.md) and run these commands from the repository root.

```sh
sources/build.sh --mongolian --variable-only --output .build/sora-mn
python sources/check.py --fonts .build/sora-mn --variable-only --mongolian
python sources/check_mongolian.py .build/sora-mn/variable/*.ttf .build/sora-mn/woff2/*.woff2
python sources/package_mongolian.py --fonts .build/sora-mn --publish
```

The [standalone check](../sources/check_mongolian.py) tests paragraph shaping, space widths, dots and tight Cyrillic pairs at all eight named weights and in every static font supplied. At 100, 400, 625 and 800 it also shapes every pair from U+1820 through U+1842 in four word positions and checks that the strokes meet across the spine. These checks cover controls, counters, figures, bracket orientation, the ideographic space and all 19 vertical punctuation alternates.

The checks also compare Thin and ExtraBold at optical sizes 3 through 14 in both styles. They measure changes in stroke area, spacing between the GA and SHA dots, and Cyrillic advances. At 3–9 px they also check the order of all eight named weights. A grayscale FreeType test samples eight starting positions per pixel and checks for fewer faint rows in Thin and fewer touching Cyrillic pairs in ExtraBold than at the next larger optical master. A separate test checks that GA retains its two dots at intermediate weights and half sizes between 3 and 7. At 3–5 px, six additional sequences test the dots next to LA, LHA and following hooks at 71 weights.

The last command creates `dist/Sora-Mongolian.zip` with the variable TTFs, webfonts, license, interactive specimen and reading proof. The `--publish` option also updates [the Mongolian edition](../output/Sora-Mongolian/) and the website’s dedicated Mongolian webfonts. Open [Sora-Mongolian.html](../output/Sora-Mongolian/Sora-Mongolian.html) to try the fonts offline.

To include static fonts, omit `--variable-only` from the first two commands, include `.build/sora-mn/ttf/*.ttf` in the standalone check, and add `--static` to the packaging command. This creates `dist/Sora-Mongolian-Static.zip` with eight weights and their italics, four Sora Tiny files in `tiny/`, four Sora Mini files in `mini/`, four Sora Micro files in `micro/` and four Sora Small Text files in `small-text/`. Verify both downloads and both HTML files with `(cd dist && shasum -a 256 -c Sora-Mongolian-SHA256SUMS)`.

For an optional reference check, pass `--reference /path/to/mongolian/qa/shaping_tests` to `check_mongolian.py` using the revision linked below. It compares the ordered glyphs in 3,931 cases from `core-hud`, `core-hag` and `eac-hud`, allowing for Sora’s different advances and glyph names for shared characters.

Add `--extended` to test triples and all four variation selectors, including a selector on each of two adjacent letters. The check looks for breaks in the spine and unintended extra contact at all eight named weights and 625. In the Mongolian variable edition it repeats those joins at optical sizes 3 to 13 for both Thin and ExtraBold. With a reference directory it also includes all 336 mixed-script cases in `mongolian.json`. Together the four suites check 4,267 sequences. The [release workflow](../.github/workflows/mongolian.yml) runs these additional checks on both variable TTFs. It also tests static fonts and webfonts and verifies the two archives.

## Sources and credits

The [zipped UFO](../sources/extensions/mongolian.ufoz) contains the unmodified Noto Sans Mongolian 3.103 source by the Monotype Design Team from [notofonts/mongolian at 2262a36](https://github.com/notofonts/mongolian/tree/2262a36d355c7a1585f5ea2ed7a1a9ee8352b5e4/sources). Copyright 2022 and 2023 The Noto Project Authors. Distributed under the [SIL Open Font License 1.1](../OFL.txt).

[Sora’s Mongolian extension](../sources/extensions/mongolian.py) adapts the outlines, spacing and shaping rules to the family’s three masters. [Finance](../sources/extensions/finance.py) supplies the tugrik. The [upstream shaping tests](https://github.com/notofonts/mongolian/tree/2262a36d355c7a1585f5ea2ed7a1a9ee8352b5e4/qa/shaping_tests) provide reference glyph sequences. A native reader should review the drawings and spacing before a production release.
