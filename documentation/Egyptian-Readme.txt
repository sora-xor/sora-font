Sora Egyptian

Desktop
Install the two TTFs in Variable and select Sora Egyptian. The upright
and italic faces support weights 100 through 800. Both contain 1,072
Egyptian Hieroglyphs and 3,995 Extended-A signs, Latin and Cyrillic.

Static contains the Regular and Bold TTFs of Sora Egyptian Cover. This
separate family keeps the English letterforms and spacing used on the
SORA Nexus whitepaper cover. It omits legacy TrueType hints and updates
the asterisk, capital sharp S and selected math operators. Stylistic set
1 includes the split asterisk. The layout engine handles soft hyphens.
You can install the cover fonts alongside Sora Egyptian.

On macOS, install these same TTFs in Font Book. Version 2.101 keeps
densely annotated groups together in CoreText. If your document uses
the earlier Mac-specific fonts, select Sora Egyptian or Sora Egyptian
Cover in the application. Keep the original Unicode text.

Smaller desktop files
Each full TTF exceeds 1 MiB. The separate Text edition includes 200
signs. The Ranges package divides the 5,067 signs among 20 families.
For a custom subset, save the whole document as UTF-8 plain text.
Run the following from this folder with Python 3.12 in a virtual
environment. Repeat with the matching input and a new output name for
each style.

python -m pip install uharfbuzz==0.57.0 fonttools==4.69.1
python Tools/egyptian_subset.py "Variable/SoraEgyptian[wght].ttf" text.txt -o Document.ttf

The tool keeps the selected signs, the other scripts, format controls
and related rotations, and checks the 1 MiB limit. Install just one
Text edition per style. For larger documents use the full family.

Web
Use the SoraEgyptianCore files in Web for the 1,072 signs U+13000 through
U+1342F, format controls and Latin transliteration. For text containing
U+13460 through U+143FA, use the full SoraEgyptian files on the whole
run. Splitting a group between two webfonts breaks its layout. Register
each WOFF2 as a variable face with font-weight 100 800 and the appropriate
normal or italic style. Keep letter-spacing normal.

Typesetting
Enter Unicode hieroglyphs directly. Try 𓋹𓅓𓇳𓆣𓂀 or the pair 𓂋𓐰𓈖.
English letters remain English. Applications vary in support for
hieroglyphic controls. To compose complex groups as vector artwork,
see documentation/Egyptian-Typesetting.md and Tools/egyptian_typeset.py.
Keep the Variable folder beside Tools so the program can find its fonts.
For very large artwork, use the SVG exporter or Tools/egyptian_raster.py
for a transparent PNG of one sign. Native FreeType 2.12 tests cover
both orientations at 768, 1,024, 2,048 and 4,096 pixels per em. If a
renderer runs out of raster memory, the PNG tool can also draw narrow
strips at full resolution.
For searchable PDF, export directly and verify the text in the PDF.
Proof fine details at the final size. For scholarly editions, have an
Egyptologist review the sign forms and grouping.

Credits
Sora was designed by Jonathan Barnbrook and Julián Moncada. The Egyptian
extension combines original drawings and outlines adapted from
UniHieroglyphica 19.000 by Michel Suignard and contributors.

https://github.com/sora-xor/sora-font
https://github.com/thesaurus-linguae-aegyptiae/unihieroglyphica/tree/9375eba4e2b626658e57e3a526118b8225c0581e

See OFL.txt for the SIL Open Font License 1.1 and
Egyptian-Unicode-License.txt for the Unicode data license.
