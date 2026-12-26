# Sora cuneiform sign review

All 1,638 characters were compared visually with the representative glyphs in the six Unicode 18 charts below. The revised fonts change 268 drawings in both upright and italic. That count includes changes to spacing and proportions as well as corrections to sign structure. The text encoding is unchanged.

The [sign index](CuneiformIndex.tsv) is a UTF-8 tab-separated table. Filter **Review** by **Revised** to see each change, or follow the last column to inspect a character in its Unicode chart. The **Notes** column records disputed readings and duplicate encodings.

| Unicode 18 chart | Reviewed | Revised | Retained |
| --- | ---: | ---: | ---: |
| [Cuneiform](https://www.unicode.org/Public/18.0.0/charts/PDF/U12000.pdf) | 922 | 65 | 857 |
| [Numbers and punctuation](https://www.unicode.org/Public/18.0.0/charts/PDF/U12400.pdf) | 128 | 10 | 118 |
| [Early Dynastic](https://www.unicode.org/Public/18.0.0/charts/PDF/U12480.pdf) | 196 | 15 | 181 |
| [Archaic numerals](https://www.unicode.org/Public/18.0.0/charts/PDF/U12550.pdf) | 311 | 167 | 144 |
| [Ugaritic](https://www.unicode.org/Public/18.0.0/charts/PDF/U10380.pdf) | 31 | 6 | 25 |
| [Old Persian](https://www.unicode.org/Public/18.0.0/charts/PDF/U103A0.pdf) | 50 | 5 | 45 |
| **Total** | **1,638** | **268** | **1,370** |

## How to interpret the drawings

Sora uses one normalized form per character. The review checked wedge count, direction, relative size, joins, openings and the location of components within compound signs. Where the historical sources show several forms, the Unicode chart guided the default arrangement. Sora retains its flat wedge heads, square stem ends, geometric curves and nine-degree italic. See [Unicode 18, chapter 11, sections 11.1–11.3](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-11/) for the scope and conventions of the scripts.

The [Oracc Global Sign List](https://github.com/oracc/osl/blob/9b5f358c29636a3c23c505e19a2f58dd2e9687ef/00lib/osl.asl) supplies identifiers for 1,393 rows, including the explicit cross-reference from U+1243A to U+1203C. Of the indexed characters, 1,078 have catalogue references. Blank fields indicate no match in the consulted data. The index preserves the formal Unicode names alongside [correction aliases](https://www.unicode.org/Public/18.0.0/ucd/NameAliases.txt). The [Unicode data license](Cuneiform-Unicode-License.txt) accompanies the index.

Catalogue numbers identify related signs. Selected drawings were also compared with historical hand copies. These checks cannot establish that every encoded form is attested or reproduce a particular period, city or tablet. The set has not received independent specialist sign-off.

## Selected decisions

### Sumerian and Akkadian

- KAK (U+12195) has an open centre and one vertical. GUD × KUR (U+12120) preserves three inner angles. Compare Deimel’s Fara sign copies [LAK 504](https://oracc.museum.upenn.edu/osl/images/lak/rows/LAK504.png) and [LAK 124](https://oracc.museum.upenn.edu/osl/images/lak/rows/LAK124.png).
- The three BI compounds at U+1204A–1204C recover the hatching of the enclosing sign. Hatch counts vary across the copies. The revised TAG series preserves the enclosure around each inner sign. See [LAK 642](https://oracc.museum.upenn.edu/osl/images/lak/rows/LAK642.png) and [LAK 628](https://oracc.museum.upenn.edu/osl/images/lak/rows/LAK628.png).
- DAR and DARA4 retain different numbers of internal bars and diagonals. UN and KALAM already agreed with the corrected chart. Their mappings were retained after checking [Leroy’s analysis](https://www.unicode.org/L2/L2024/24074-cuneiform-un-kalam.pdf) and [UTC decision 179-C51](https://www.unicode.org/L2/L2024/24061.htm).

### Numerals and Early Dynastic signs

- The angle of each GESHU unit now meets its vertical. The groups of five, seven and nine AŠ TENÛ use staggered rows. Compare the [proposal on TENÛ numerals](https://www.unicode.org/L2/L2024/24270-tenu-numerals.pdf).
- Changes include the opening in LAK-483, the grid inside NINDA2 × GUL and the grouping of verticals in LU2 compounds. See [N4278](https://www.unicode.org/L2/L2012/12208-n4278-early-dynastic-cuneiform.pdf) and the [Fara sign list](https://oracc.museum.upenn.edu/listfontdata/lak/), especially LAK 112, 338–342 and 483.
- Archaic numerals maintain consistent impression sizes within each series. The N15 slit, continuous N06 incisions, N07A and N07B combs, grain marks and flat N22 divider were redrawn. More vertical Uruk IV groups and alternative arrangements of N26 and N29A are historical variants. See [Leroy, Pandey and Tinney, L2/24-210R](https://www.unicode.org/L2/L2024/24210r-archaic-numerals.pdf#page=40), especially pp. 40–43 and 46–47.

### Ugaritic and Old Persian

- In Ugaritic SAMKA (U+10392) the two upper strokes reach the lower wedge. Five other letters have revised proportions. See [Schniedewind and Hunt, A Primer on Ugaritic, fig. 2.3](https://e-learning.tsu.ge/pluginfile.php/5817/mod_resource/content/0/Ugaritic_language_-_William_M._Schneidewind.pdf#page=57).
- In Old Persian HUNDRED (U+103D5) the opposing horizontals meet above a separate vertical. KA, CA, PA and LA have revised spacing. The full-height oblique word divider stays in place. See [Schmitt, Old Persian, table 5.1](https://www.elamit.net/depot/resources/schmitt2004old-persian.pdf#page=3) and [Everson, N2583R](https://www.unicode.org/wg2/docs/n2583r.pdf#page=5).
