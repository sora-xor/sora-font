"""Cyrillic kerning and traditional Mongolian joins, in 1000-em design units."""

# Final kerning at Thin, Regular and ExtraBold. Preserve the shared Latin
# classes and the lighter masters. Only the heavier end needs more room.
_COMMON = {
    # Near the baseline in ЯВАХ, ЗАВХАН, АЯЛАЛ and ХЯРУУ. Keep a gap
    # comparable to the two legs of АА in УЛААНБААТАР.
    "АХ": (3, -2, 14),
    "ХА": (3, -2, 14),
    "АЯ": (3, -2, 8),
    "ХЯ": (0, 0, 10),
    "ХХ": (0, 0, 16),
    # Repeated bowls and diagonals can share a pixel in өө, уу and үт.
    "өө": (0, 0, 16),
    "уу": (0, 0, 12),
    "ут": (0, 0, 24),
    "үт": (0, 0, 20),
    "тү": (0, 0, 16),
    "гү": (0, 0, 16),
    "үү": (0, 0, 12),
    "гт": (0, 0, 28),
    "гу": (0, 0, 22),
    "ту": (0, 0, 22),
}
_UPRIGHT = {
    "Ах": (0, 0, 14),
    "Хх": (0, 0, 16),
    "Ая": (0, 0, 10),
    "Хя": (0, 0, 12),
}
_ITALIC = {
    # The lower point of the opening quote approaches the following
    # diagonal. The question mark leans back towards the last у or ү.
    "«А": (-12, -8, 14),
    "«Х": (-19, -16, 8),
    "«Д": (-12, -8, 10),
    "у?": (-8, -8, 6),
    "ү?": (-8, -8, 6),
}


def apply_cyrillic_spacing(ufo, index, italic):
    """Set individual glyph pairs after the Cyrillic kerning groups exist."""
    names = {chr(cp): glyph.name for glyph in ufo for cp in glyph.unicodes}
    pairs = _COMMON | (_ITALIC if italic else _UPRIGHT)
    # At the x-height in Туул and Түүх the upper tip needs to clear
    # the underside of the crossbar. Italic already opens this corner.
    for first in "ГТ":
        pairs[first + "у"] = (-50, -46, -20 if italic else -8)
        pairs[first + "ү"] = (-50, -46, -24 if italic else -12)
    for (left, right), values in pairs.items():
        ufo.kerning[names[left], names[right]] = values[index]


# A joining stroke can be lengthened only after all ligatures and language
# alternates have been selected. Values are advances at 100, 400 and 800.
# The paired classes below describe the exit and entry, in reading order.
_BOWS = ("u182A.B", "u182B.P", "u1839.F", "u183A.K2", "u183B.K")
_ROUND = ("u182C.G", "u182D.G", "u182C.Gx", "u182D.Gx")


def _exits(forms):
    return tuple(f"{name}.{pos}" for name in forms for pos in ("init", "medi"))


_BOW = _exits(_BOWS)
_GA = _exits(_ROUND) + ("u1829.AG.medi", "u1829.AG.medi._init")
_MA = ("u182E.M.medi", "u182E_u182E.MM.medi")
_HEAD = ("u182E.M.init",)
_LA = ("u182F.L.medi", "u1840.LHr.medi", "u1840.LHr.medi._fina")
_DOUBLE_LA = ("u182F_u182F.LL.medi",)
_FINAL_LA = ("u182F.L.fina",)
_MA_ENTRY = ("u182E.M.medi", "u182E.M.fina", "u182E.M3.fina", "u182E_u182E.MM.medi")
_MA_LA = ("u182E_u182F.ML.medi",)
_TA = ("u1832.T.fina", "u1832.T.medi")
_JOINS = (
    (_BOW, _LA + _DOUBLE_LA, (156, 172, 180)),
    (_BOW, _FINAL_LA + _TA, (52, 96, 136)),
    (_GA, _LA, (12, 44, 80)),
    (_GA, _DOUBLE_LA, (76, 116, 140)),
    (_GA, _TA, (26, 64, 104)),
    (_HEAD, _LA + _DOUBLE_LA, (92, 100, 108)),
    (_HEAD, _MA_ENTRY + _MA_LA + _FINAL_LA, (12, 32, 92)),
    (_MA, _LA + _DOUBLE_LA, (132, 136, 144)),
    (_MA, _MA_ENTRY + _FINAL_LA, (20, 64, 112)),
    (_MA, _MA_LA, (40, 84, 136)),
    (_MA, _TA, (12, 28, 72)),
    (_exits(("u183D.Z",)), ("u1837.R.medi", "u1837.R.fina"), (12, 24, 52)),
)


def finish_joins(masters):
    """Give just the crowded pairs longer exits without changing tracking."""
    from ufoLib2.objects import Component

    rules = ["lookup MongolianExits {", "    lookupflag IgnoreMarks;"]
    for number, (left, right, advances) in enumerate(_JOINS):
        targets = [f"{name}.exit{number}" for name in left]
        rules.append(f"    sub [{' '.join(left)}]' [{' '.join(right)}] by [{' '.join(targets)}];")
        for weight, advance in zip((100, 400, 800), advances, strict=True):
            font = masters[weight]
            # Reuse the weight and lean of the master's joining stroke.
            # Only move the two points on the far edge. Keep the original
            # overhang at the exit so the next letter overlaps the spine.
            stroke = font["nirugu"].copy(name=f"nirugu.exit{number}")
            stroke.unicodes = []
            for point in stroke.contours[0]:
                if point.x > stroke.width / 2:
                    point.x += advance - stroke.width
            stroke.width = advance
            font.addGlyph(stroke)
            for base, target in zip(left, targets, strict=True):
                glyph = font.newGlyph(target)
                width = font[base].width
                glyph.components.append(Component(base))
                glyph.components.append(Component(stroke.name, (1, 0, 0, 1, width, 0)))
                glyph.width = width + advance
    rules += ["} MongolianExits;", "feature rclt {", "    script mong;",
              "    language dflt;", "    lookup MongolianExits;", "    language MNG;", "} rclt;"]
    for font in masters.values():
        font.features.text += "\n" + "\n".join(rules) + "\n"
