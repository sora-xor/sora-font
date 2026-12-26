"""Keep the ends of Devanagari syllables clear of following punctuation."""

from .multilingual_spacing import _apply_pairs, _context


# Added separation in design units at Thin, Regular and ExtraBold. Each pair
# was measured on filled, shaped outlines, including the italic slope. The
# bottom of a comma leans away from lower vowels in the italic.
_CLOSE = "bracketright braceright"
_COMMA = "comma semicolon"
_QUOTES = "quoteright quotedblright"


def _pairs(italic):
    # The first group consists of spacing forms (including दू and दृ).
    # Ignore intervening marks such as reph in उर्दू. The second contains
    # zero-advance vowels, where only the punctuation may move.
    bases, marks = {}, {}

    def add(pairs, names, right, values):
        for name in names.split():
            for other in right.split():
                pairs[name, other] = values

    add(bases, "da_uuMatradeva", "parenright", (116, 140, 176))
    add(bases, "da_uuMatradeva", _CLOSE, (88, 112, 148))
    add(bases, "da_uuMatradeva", _COMMA, (8, 44, 96) if italic else (60, 88, 136))
    add(bases, "da_uuMatradeva", "slash", (24, 28, 72))
    add(bases, "da_uMatradeva", "parenright", (36, 52, 68))
    add(bases, "da_uMatradeva", _CLOSE, (0, 28, 52))
    add(bases, "da_uMatradeva", _COMMA, (0, 0, 36) if italic else (12, 44, 76))
    add(bases, "da_uMatradeva", "slash", (24, 20, 52))
    add(bases, "da_rVocalicMatradeva", "parenright", (0, 44, 84))
    add(bases, "da_rVocalicMatradeva", _CLOSE, (0, 16, 56))
    add(bases, "ha_rVocalicMatradeva", "parenright " + _CLOSE, (0, 0, 48))
    add(bases, "ha_rVocalicMatradeva", "slash", (28, 0, 28))
    add(bases, "da_rVocalicMatradeva ha_rVocalicMatradeva", _COMMA,
        (0, 0, 24) if italic else (0, 0, 68))
    add(bases, "sha_rVocalicMatradeva", "parenright", (0, 20, 60))
    add(bases, "sha_rVocalicMatradeva", _CLOSE, (0, 0, 32))
    if not italic:
        add(bases, "sha_rVocalicMatradeva", _COMMA, (0, 0, 32))

    add(bases, "iiMatra_anusvaradeva", "parenright", (0, 12, 92))
    add(bases, "iiMatra_anusvaradeva", _CLOSE, (0, 0, 64))
    add(bases, "iiMatra_anusvaradeva.01 iiMatra_anusvaradeva.02", "parenright", (0, 0, 72))
    add(bases, "iiMatra_anusvaradeva.01 iiMatra_anusvaradeva.02", _CLOSE, (0, 0, 44))
    add(bases, "iiMatra_anusvaradeva.03 oCandraMatradeva", "parenright", (0, 0, 52))

    add(marks, "uuMatradeva", "parenright", (120, 144, 180))
    add(marks, "uuMatradeva", _CLOSE, (92, 112, 152))
    add(marks, "uuMatradeva", _COMMA, (8, 44, 96) if italic else (64, 92, 136))
    add(marks, "uuMatradeva", "slash", (36, 28, 60))
    add(marks, "rVocalicMatradeva", "parenright", (0, 20, 60))
    add(marks, "rVocalicMatradeva", _CLOSE, (0, 0, 32))
    if not italic:
        add(marks, "rVocalicMatradeva uMatradeva uMatra_Narrowdeva", _COMMA, (0, 0, 32))

    # Above-base vowels can fuse with a nasal sign, as in काठमाडौँ.
    add(marks, "aiMatra_candraBindudeva", "parenright", (80, 124, 164))
    add(marks, "aiMatra_candraBindudeva", _CLOSE, (52, 92, 136))
    add(marks, "aiMatra_candraBindudeva", "exclam " + _QUOTES, (0, 0, 64))
    add(marks, "aiMatra_candraBindudeva", "quotedbl", (0, 12, 80))
    add(marks, "eMatra_candraBindudeva", "parenright", (96, 148, 184))
    add(marks, "eMatra_candraBindudeva", _CLOSE, (68, 116, 156))
    add(marks, "eMatra_candraBindudeva", "exclam " + _QUOTES, (0, 24, 84))
    add(marks, "eMatra_candraBindudeva", "quotedbl", (0, 28, 100))
    add(marks, "eCandraMatra_candraBindudeva", "parenright", (36, 68, 84))
    add(marks, "eCandraMatra_candraBindudeva", _CLOSE, (0, 36, 56))
    return bases, marks


def _stacked(font):
    # The nasal sign between the lower vowel and the punctuation prevents
    # the simple pair from firing. Candrabindu already has partial spacing.
    table = font["GPOS"].table
    _context(table, font, {"dev2", "deva"}, "dist", """
        pos uuMatradeva candraBindudeva [parenright bracketright braceright]' <96 0 96 0>;
        pos uuMatradeva candraBindudeva [comma semicolon]' <136 0 136 0>;
        pos uuMatradeva candraBindudeva slash' <64 0 64 0>;
        pos uuMatradeva [anusvaradeva rephdeva] [parenright bracketright braceright]' <178 0 178 0>;
        pos uuMatradeva [anusvaradeva rephdeva] [comma semicolon]' <136 0 136 0>;
        pos uuMatradeva [anusvaradeva rephdeva] slash' <64 0 64 0>;
        pos [uMatradeva uMatra_Narrowdeva rVocalicMatradeva] [candraBindudeva anusvaradeva rephdeva] [comma semicolon]' <32 0 32 0>;
        pos rVocalicMatradeva [anusvaradeva rephdeva] [parenright bracketright braceright]' <60 0 60 0>;
    """)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)


def apply(font):
    """Install the pairs once, including when a static inherits them from a VF."""
    table = font["GPOS"].table
    for lookup in table.LookupList.Lookup:
        for sub in lookup.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            if getattr(sub, "LookupType", None) != 2 or sub.Format != 1:
                continue
            if "da_uuMatradeva" in sub.Coverage.glyphs:
                index = sub.Coverage.glyphs.index("da_uuMatradeva")
                if any(pair.SecondGlyph == "parenright" for pair in sub.PairSet[index].PairValueRecord):
                    return False

    tags = ("dev2", "deva")
    bases, marks = _pairs(font["head"].macStyle & 2)
    _apply_pairs(font, table, {
        ("dist", tags, False): bases,
        ("dist", tags, True): marks,
    })
    _stacked(font)
    return True
