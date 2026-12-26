# Sora Egyptian

[![English and Egyptian signs in four weights and styles](../docs/sora-egyptian.png)](../docs/index.html?lang=egy)

Install the [upright](../fonts/variable/SoraEgyptian%5Bwght%5D.ttf) and [italic](../fonts/variable/SoraEgyptian-Italic%5Bwght%5D.ttf) variable fonts and select **Sora Egyptian**. Both include Sora’s Latin and Cyrillic and support weights 100–800. For the web, use the [upright](../fonts/woff2/SoraEgyptian%5Bwght%5D.woff2) and [italic](../fonts/woff2/SoraEgyptian-Italic%5Bwght%5D.woff2) WOFF2s.

For Pages, TextEdit and other native macOS applications, install [Sora Egyptian Mac](../output/Sora-Egyptian-Mac/) or **Sora Egyptian Mac Cover** for densely annotated groups. The Mac fonts keep all 5,067 signs and use the same outlines, metrics and layout as their standard counterparts. Choose the Mac family in the application. No changes to the inscription are needed.

## Try the signs

Open the [specimen](../docs/index.html?lang=egy). Choose **Glyphs → Egyptian hieroglyphs** or **Egyptian Extended-A**, select a sign and press **Try in tester**. Use Unicode signs directly. Typing English letters leaves them in English.

| Example | What to compare |
| --- | --- |
| O 𓇳 o | The broad, almost circular outline and lighter top and bottom strokes |
| H 𓋹 | The crossbar with flat ends and a slightly heavier vertical |
| Q 𓅓 𓄿 𓅱 | The bowls and open contours, the straight cuts on the wings and feet |
| 𓂋𓈖 𓂋𓐰𓈖 | Two separate signs and a vertical pair |
| 𓅓 𓅓𓑀 | The owl in its usual orientation and reflected |

## Coverage and layout

The font covers the 1,072 signs in [Egyptian Hieroglyphs](https://www.unicode.org/Public/18.0.0/charts/nameslist/13000/) (U+13000–1342F) and the 3,995 signs in [Extended-A](https://www.unicode.org/Public/18.0.0/charts/nameslist/13460/) (U+13460–143FA). A sign’s advance stays the same as its weight or slant changes. The 9° italic pivots around half the 730-unit cap height.

### Text layout

Use normal letter spacing and a shaping engine with the Egyptian script enabled. Left-to-right is the default. For a right-to-left inscription, explicitly override direction on the entire run. Direction and U+13440 reflection compose independently. The first member of a vertical pair stays on top.

| Example | OpenType layout |
| --- | --- |
| 𓀀𓐰𓉐 | U+13430 puts the figure above the house |
| 𓈖𓐰𓈖𓐰𓈖 | Three shallow signs share the full row width |
| 𓇓𓐱𓆤𓐰𓏏𓐱𓏏 | U+13431 joins horizontally before vertical grouping |
| 𓐷𓀀𓐰𓉐𓐸𓐱𓅓 | U+13437 and U+13438 keep the vertical pair together beside the owl |
| 𓄂𓐲𓏏 | U+13432 places the small sign at the upper start |
| 𓂝𓐶𓎛 | U+13436 overlays two signs |
| 𓂑︀𓑀 | Rotate with a variation selector and then reflect |
| 𓀀𓑇𓐰𓉐 | U+13447 marks damage in the upper start quarter of the seated figure |
| 𓑃︀𓐱𓑃︀ | U+FE00 after each lost sign keeps the shading continuous across the join |
| ꜥnḫ ḥtp ꜣḫ ꞽ | Latin transliteration letters and combining accents |

The font maps all [38 format-block characters](https://www.unicode.org/Public/18.0.0/charts/nameslist/13430/) and [146 standardized Egyptian sequences](https://www.unicode.org/Public/18.0.0/ucd/StandardizedVariants.txt). Native rules fit up to three rows of one to three signs per row in a 740-unit cell. They include selected grouped columns, seven fixed insertion positions, simple overlays, damage marks and lost signs. An application that skips Egyptian GSUB or GPOS can misplace signs. Use the [SVG typesetter](Egyptian-Typesetting.md) for nested or longer groups, outline-aware insertion and connected cartouches or wall enclosures. The native rules do not draw connecting lines of arbitrary length. Proof small details at the final size. The designs have not received independent Egyptological approval.

Damage modifiers U+13447–U+13455 follow the sign they describe. The hatching follows its position within a group and switches start and end sides in right-to-left text. When transcribing a continuous loss, put U+FE00 after each lost sign. Omit it to leave visible gaps. In the web specimen, choose Egyptian to keep Latin readings such as `ḥtp` in the same typeface when editing.

The static **Sora Egyptian Cover** [Regular](../fonts/ttf/SoraEgyptianCover-Regular.ttf) and [Bold](../fonts/ttf/SoraEgyptianCover-Bold.ttf) faces preserve the English metrics of Sora 2.000. Both can be installed beside the variable family. On the web choose SoraEgyptianCore for the basic block. Use a full WOFF2 on the entire Egyptian run when any Extended-A sign occurs. Splitting a group across fonts prevents shaping.

Desktop fonts use OpenType `post` format 2 with named signs and alternates. The generator aligns nearly horizontal strokes across weights so that wide bars do not exhaust the FreeType 2.12 grayscale rasterizer. Native poster tests cover 768, 1,024, 2,048 and 4,096 pixels per em. The [SVG and PNG tools](Egyptian-Typesetting.md) also work for large artwork. Export PDF directly for searchable text and verify text extraction.

### Choosing a desktop edition

| Edition | Signs per family | Use |
| --- | ---: | --- |
| Sora Egyptian | 5,067 | Install for unrestricted mixing of signs and groups. |
| Sora Egyptian Text | 200 | Includes the specimen, the Kotodama messages and all 146 standardized sequences. |
| Sora Egyptian by range | 208–256 | Choose the folder by the first three digits of a five-digit Unicode value. Each folder includes a sign list. |

The complete fonts exceed FontBakery’s advisory size of 1 MiB per TTF. Each Text and range font fits that budget. The 20 range families together cover all signs. Keep each group within one font. For a document spanning pages, install the complete family or generate a single subset from the document. See [the packaged instructions](Egyptian-Readme.txt).

## Drawing sources and build

The [bird drawings](../sources/extensions/egyptian_birds.py) and [geometric signs](../sources/extensions/egyptian_signs.py) use original quadratic outlines at 100, 400 and 800. The [fitting code](../sources/extensions/egyptian.py) adapts the remaining signs from [UniHieroglyphica 19.000](https://github.com/thesaurus-linguae-aegyptiae/unihieroglyphica/tree/9375eba4e2b626658e57e3a526118b8225c0581e) by Michel Suignard and contributors. It resolves contour direction before offsetting, centers each sign on the capitals and limits stroke growth by the space between opposing edges. The static and variable faces share the same design envelope. Z002A uses three solid strokes. The round tambourine uses a wider rim than the ball. These are optical distinctions between signs whose source outlines coincide when centered. The [layout rules](../sources/extensions/egyptian_layout.py) use the same outlines in stacked and reflected forms.

Copyright (c) 2011-2025, Regents of the University of California, with Reserved Font Name "UniHieroglyphica". The fonts use the [SIL Open Font License 1.1](../OFL.txt).

The build uses a C++17 compiler (`c++`, or set `CXX` to the compiler path) for quadratic curve fitting and variation point selection. The compiled helper runs only during generation. Small geometric signs and a set of optically sensitive drawings keep their full detail. The remaining signs share a fitted point structure across the three masters. The generator stores a separate mirror outline with matching winding. All layout components use positive scales. The static faces omit the original hint programs.

With the [build dependencies](Building.md) installed, run the following from the project root.

```sh
release=.build/egyptian/release
sources/build.sh --egyptian --output "$release"
python sources/build_egyptian.py --cover "$release/static"
python sources/check_egyptian_curves.py
python sources/check_egyptian_bars.py
python sources/check_egyptian_cleanup.py
python sources/check_egyptian_cover.py "$release"/static/*.ttf
python sources/check_egyptian.py "$release"/{static,variable}/*.ttf "$release"/woff2/SoraEgyptian{,-Italic}'[wght].woff2'
python sources/check_egyptian_editorial.py "$release"/{static,variable}/*.ttf "$release"/woff2/*.woff2
python sources/check_egyptian_ink.py "$release"/variable/*.ttf
python sources/check_egyptian_freetype.py "$release"/{static,variable}/*.ttf --sizes 16 32 64 128 256 512
for orientation in "" "--mirrored"; do
    python sources/check_egyptian_freetype.py "$release"/{static,variable}/*.ttf $orientation --poster --sizes 256 384 512 513 768 1024 2048 3000 3072 3600 3952 4000 4030 4069 4082 4095 4096
    python sources/check_egyptian_freetype.py "$release"/variable/*.ttf $orientation --weights 101 110 125 150 399 401 410 425 450 799 --sizes 4096
    python sources/check_egyptian_freetype.py "$release"/{static,variable}/*.ttf $orientation --sizes 768 1024 2048 4096
done
python sources/check_egyptian_freetype.py "$release"/{static,variable}/*.ttf --default-hinting --sizes 16 32 64 128 256 512
python sources/check_egyptian_raster.py "$release"/{static,variable}/*.ttf
python sources/check_egyptian_typeset.py "$release"/{static,variable}/*.ttf
small=.build/egyptian/small
python sources/package_egyptian_text.py --source "$release" --output "$small"
python sources/package_egyptian_text.py --source "$release" --output "$small" --ranges
python sources/check_egyptian_editorial.py "$small"/{static,variable}/*.ttf
python sources/check_egyptian_text.py --source "$release" --output "$small"
fontbakery check-universal --skip-network --error-code-on WARN \
    -c file_size -c contour_count -c interpolation_issues -c math_signs_width \
    -c opentype/post_table_version -c overlapping_path_segments -c soft_hyphen \
    -c stylisticset_description -c unreachable_glyphs "$small"/1??/{static,variable}/*.ttf
for family in static variable; do
    fontbakery check-universal --skip-network --error-code-on FAIL --json "$release/$family.json" "$release/$family"/*.ttf || exit 1
    python sources/check_egyptian_reports.py "$release/$family.json" "$release/$family" || exit 1
    fontbakery check-universal --skip-network --error-code-on WARN --json "$small/$family.json" "$small/$family"/*.ttf || exit 1
    python sources/check_egyptian_reports.py "$small/$family.json" "$small/$family" || exit 1
done
python sources/package_egyptian_mac.py --source "$release" --output dist
python sources/package_egyptian.py --source "$release" --output dist
python sources/check_egyptian_package.py dist/Sora-Egyptian.zip
python sources/check_egyptian_editorial.py docs/fonts/SoraEgyptianCore*.woff2
```

The first build retrieves the pinned reference file. To build offline, place that file in `.build/egyptian/UniHieroglyphica.ttf` first. The [builder](../sources/build_egyptian.py) verifies its SHA-256 digest in either case.

The static build reads the original Sora 2.000 revision `7f9a9c5d0ccd1c099cfac420aa27133df1c5fdc4` from local Git history and the asterisk and capital sharp S from Sora 2.100 at `c00c43e1cc5fa4a69c316f58daf2867e97f1fa5a`. The original asterisk remains available in stylistic set 1. The cover aligns math operator widths, joins intersecting contours and selects the capital form of U+0312 after capitals. The layout engine handles discretionary hyphens. The packager generates both Core subsets and checks the variable source tables. The [Unicode data license](Egyptian-Unicode-License.txt) covers the rotation data.

The regional test renders every sign and its reflection at 256 pixels per em in all eight named weights. It requires increasing pixel coverage and rejects losses above 2% of the originally dark region between any two weights. Paired layout tests allow two design units of integer rounding when comparing variable instances with static faces. Native FreeType tests report any raster overflow directly. The full poster scan covers both orientations at all three masters and in the two static fonts. The 63-sign regression set also covers every named intermediate weight. Off-grid sizes expose nearly level bars that land on a single scanline at certain pixel boundaries. A separate PNG tool test compares the two raster paths at 256 pixels per em and renders the 39 regression signs up to 4,096 pixels per em.

With Playwright and Chromium installed, run `node sources/check_egyptian_specimen.cjs` to check the fonts Chromium actually uses for transliteration and mixed-script lines.

A dense quadrat can make CoreText inject dotted circles between a sign and its modifiers. The fonts keep these placeholders transparent during grouping and restore the drawing for a typed circle. Independently, at a 64-unit UTF-16 buffer boundary CoreText can ask the font for a high surrogate in isolation. Only the Mac families answer the five such probes for the Egyptian blocks. Those non-scalar entries are internal to CoreText font selection. Use the standard family for general distribution, web fonts and subsetting.

On macOS run `python sources/check_egyptian_mac.py --source "$release" --mac dist/Sora-Egyptian-Mac` to check the actual fonts, glyph IDs, positions and line widths with both private and process-registered fonts.

On macOS with a CoreText-enabled build of `hb-shape`, compare both shaping engines in each direction with `python sources/check_egyptian_engines.py "$release"/{static,variable}/*.ttf`.
