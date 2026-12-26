"""Latin pair exceptions for Sora's three masters, in font units.

Each row specifies final kerning, not an increment to existing classes.
Keep these as glyph pairs because the shared classes also contain Cyrillic
letters, unaccented Latin, and alternates with different sidebearings.
"""

# Lefts, rights, (Thin, Regular, ExtraBold), optional separate italic values.
_PAIRS = (
    # The foot of K reaches past its advance, especially in KAIKKI and SEKÄ.
    ("KĶǨ", "AÀÁÂÃÄÅĀĂĄǍǺ", (8, 4, 22)),
    ("KĶǨ", "Æ", (8, 20, 36)),
    ("KĶǨ", "Xx", (8, 14, 24)),
    ("X", "Æ", (-2, -4, 24)),
    ("x", "AX", (0, 0, 12), (0, 2, 26)),
    ("Ľ", "YÝ", (-60, -84, -64)),

    # The overhang of the left letter needs room for the accent. Grave
    # takes less room than dieresis or circumflex. Examples include Tïis,
    # Wî, kêfî, Zĩĩg and the all-capital BÊÎ.
    ("TŢŤŦȚ", "ïîĩīĭ", (8, 28, 62)),
    ("TŢŤŦȚ", "ì", (-28, -30, -4)),
    ("V", "ïîĩīĭ", (0, 18, 50)),
    ("YÝŸ", "ïîĩīĭ", (0, 30, 66)),
    ("YÝŸ", "ì", (-26, -16, 12)),
    ("WŴ", "ïîĩīĭ", (0, 18, 52)),
    ("F", "ïîĩīĭ", (-10, 6, 44)),
    ("fſ", "ïîĩīĭ", (12, 30, 70)),
    ("ZŹŻŽ", "ïîĩīĭ", (0, -2, 54)),
    ("Ê", "Î", (0, 0, 42), (0, 22, 122)),
    ("d", "î", (0, 0, 8), (0, 0, 30)),
    ("ïî", "l", (0, 0, 42)),
    ("í", "ì", (0, 0, 62)),
    ("Ĩ", "Ĩ", (8, 60, 92)),
    ("ĩ", "ĩ", (16, 22, 48)),
    ("Ī", "Ī", (0, 40, 94)),
    ("ī", "ī", (0, 0, 40)),
    ("Î", "Î", (0, 82, 160)),
    ("î", "î", (4, 40, 108)),
    ("Ï", "Ï", (4, 50, 104)),
    ("ï", "ï", (4, 38, 84)),

    # Right-hand carons intrude into ascenders, diacritics and closing
    # punctuation in Czech and Slovak, e.g. veľký, voľba, keďže, poďte.
    ("ďľ", "bhk", (0, 0, 76), (0, 0, 56)),
    ("ďľ", "ľl", (12, 60, 130), (4, 54, 122)),
    ("ďľ", "ijfí", (0, 0, 70)),
    ("ďľ", "tť", (0, 0, 54), (0, 0, 44)),
    ("ďľ", "šž", (0, 12, 116)),
    ("ďľ", "čňä", (0, 0, 50)),
    ("ďľ", '?!“”‘’"', (0, 34, 106), (0, 28, 100)),
    ("ť", ")", (-6, -8, 28)),

    # Narrow punctuation neighbours and the oblique j descender.
    ("’ʼ", "î", (0, 16, 50)),
    ("‘“", "ï", (6, 6, 34)),
    ("(", "ï", (0, 0, 48)),
    ("ţț", "j", (4, 4, 2), (4, 22, 66)),
    ("ț", ")", (-6, -8, -12), (-6, -8, 68)),
)


def extend(masters, italic):
    for weight, font in masters.items():
        names = {cp: glyph.name for glyph in font for cp in glyph.unicodes}
        index = (100, 400, 800).index(weight)
        for left, right, upright, *slanted in _PAIRS:
            values = slanted[0] if italic and slanted else upright
            for first in left:
                for second in right:
                    pair = names[ord(first)], names[ord(second)]
                    font.kerning[pair] = values[index]
