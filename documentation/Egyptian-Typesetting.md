# Typeset complex Egyptian groups

The exporter reads Egyptian Unicode text and draws the supplied Sora Egyptian outlines into a standalone SVG. The SVG retains the original inscription in its title. The visible signs are paths, so readers can view and print them without installing the font.

For editable text in native macOS applications, select **Sora Egyptian Mac** or **Sora Egyptian Mac Cover** from the separate Mac package. Those fonts keep dense groups such as a three-by-three grid of `𓂑︀𓑀𓑇` in one family even across CoreText buffer boundaries. The SVG exporter works with the standard package on every platform.

## Run from the extracted font package

Use Python 3.12 with [fontTools](https://fonttools.readthedocs.io/). The exporter uses the two TrueType fonts in `Variable` and works offline once fontTools is installed.

```sh
python -m pip install fonttools==4.69.1
python Tools/egyptian_typeset.py '𓇓𓐱𓆤𓐰𓏏𓐱𓏏 𓈖𓐰𓈖𓐰𓈖' -o groups.svg
python Tools/egyptian_typeset.py '𓍹𓐼𓋹𓅓𓇳𓐽𓍺' --rtl --weight 550 --italic -o cartouche.svg
python Tools/egyptian_typeset.py --size 144 -o inscription.svg < inscription.txt
```

In the source checkout, replace `Tools/` with `sources/`. Use `--font path/to/file.ttf` to choose a specific upright, italic or static face. Variable weights range from 100 to 800. The default weight comes from the font. The default size is 96 pixels per em.

## Prepare the text

Use UTF-8, one horizontal line per input line. Spaces separate groups. Keep each control adjacent to its operands. Use a separate text run for translations, labels and transliterations. The exporter follows the precedence in [Unicode §11.4](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-11/).

| Example | Placement |
| --- | --- |
| 𓄂𓐲𓏏 | Insert a sign in the upper starting corner |
| 𓅊𓐴𓐷𓈌𓐰𓈌𓐸 | Insert a vertical pair as one grouped unit |
| 𓂝𓐶𓎛 | Overlay at the center |
| 𓇓𓐱𓆤𓐰𓏏𓐱𓏏 | Build two horizontal rows, one above the other |
| 𓍹𓐼𓋹𓅓𓇳𓐽𓍺 | Connect cartouche ends around a sequence |
| 𓊈𓐾𓋹𓐿𓊉 | Connect wall ends around a sign |
| 𓂑︀𓑀 | Use the font’s registered rotation, then reflect the sign |
| 𓋹𓑇 𓑃︀𓑃︀ | Shade a damaged quarter and mark a continuous loss |

Use U+13437 and U+13438 to group a compound operand. Segment and enclosure pairs can nest up to 32 levels. In a damaged enclosure, keep the paired controls and omit the missing end sign. In right-to-left output, signs face the other way and the first vertical member stays on top.

Insertion placement uses the open space in the host outline at the chosen weight. Proof the result at final size, especially for small details. If no suitable opening exists, the exporter reports the affected line. It also reports unsupported characters, unregistered rotations, dangling joiners and unmatched controls. Check the source text before substituting another arrangement.

## Export a single sign as a transparent PNG

Native FreeType 2.12 tests exercise wide strokes at 768, 1,024, 2,048 and 4,096 pixels per em. For a single sign, the PNG tool tries the normal grayscale renderer first. If the buffer overflows, it clips the original outline into strips at the requested resolution. The result is a tightly cropped black sign with a transparent background. The size specifies pixels per em, so the actual width and height depend on the drawing.

```sh
python -m pip install fonttools==4.69.1 freetype-py==2.3.0 pillow==13.0.0
python Tools/egyptian_raster.py '𓒴' --size 2048 --weight 400 -o sign.png
```

Use `--italic` for the slanted face. The PNG tool accepts one sign at 1–4,096 pixels per em and weights 100–800. Use the SVG tool above for groups or multiple signs. For custom rendering in Python, `egyptian_raster.rasterize(face, glyph_id)` accepts a configured freetype-py face and a glyph ID from that face. It returns the left and top bearings, width, height and top-down grayscale coverage bytes. Position the mask at the baseline origin plus the left bearing and minus the top bearing in a screen coordinate system.
