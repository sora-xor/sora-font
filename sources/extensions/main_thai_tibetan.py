"""Keep stacked Thai marks and Tibetan subjoined forms clear of their neighbours."""

from .multilingual_spacing import _apply_pairs, _context


def _installed(table):
    for lookup in table.LookupList.Lookup:
        for sub in lookup.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            if getattr(sub, "LookupType", None) != 2 or sub.Format != 1:
                continue
            if "uni0F510F74" in sub.Coverage.glyphs:
                i = sub.Coverage.glyphs.index("uni0F510F74")
                if any(p.SecondGlyph == "slash" for p in sub.PairSet[i].PairValueRecord):
                    return True
    return False


def apply(font):
    """Add spacing once, including when static faces inherit the variable GPOS."""
    if not {0x12000, 0x0E1B, 0x0F5A} <= font.getBestCmap().keys():
        return False
    table = font["GPOS"].table
    if _installed(table):
        return False

    # The narrow mai tri in ปั๊ reaches left over the preceding syllable.
    # Move the second base and its pen together, leaving zero-width marks
    # attached. Ordinary ป, including ป without a tone, needs no extra space.
    _context(table, font, {"thai"}, "kern", """
        pos [uni0E49.small uni0E4C.small] uni0E1B' <60 0 60 0> uni0E31.narrow uni0E4A.narrow;
        pos uni0E4A.small uni0E1B' <112 0 112 0> uni0E31.narrow uni0E4A.narrow;
        pos uni0E4B.small uni0E1B' <32 0 32 0> uni0E31.narrow uni0E4A.narrow;
    """)

    # Measured at Thin, Regular and ExtraBold in both slopes. Thai mai tri
    # rises above the closing parenthesis at heavier weights. Tibetan du
    # and tshwa are single spacing glyphs after substitution.
    return _apply_pairs(font, table, {
        ("kern", ("thai",), True): {
            ("uni0E4A.small", "parenright"): (84, 116, 0),
        },
        ("dist", ("tibt",), False): {
            ("uni0F510F74", "slash"): (56, 68, 88),
            ("uni0F5A0FAD", "uni0F3D"): (0, 48, 80),
        },
    })
