"""Protect the left edges of slanted Ethiopic forms after punctuation."""

from .multilingual_spacing import _apply_pairs


def apply(font):
    cmap = font.getBestCmap()
    if not font["head"].macStyle & 2 or 0x1374 not in cmap:
        return False
    table = font["GPOS"].table
    dash, thirty = cmap[0x2013], cmap[0x1374]
    # Existing static instances can already carry the variable pair lookup.
    for lookup in table.LookupList.Lookup:
        for sub in lookup.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            if getattr(sub, "LookupType", None) != 2 or sub.Format != 1:
                continue
            if dash in sub.Coverage.glyphs:
                row = sub.PairSet[sub.Coverage.glyphs.index(dash)]
                if any(r.SecondGlyph == thirty for r in row.PairValueRecord):
                    return False

    pairs = {}
    # Only adjust the punctuation. The internal bars of a number must still
    # join, with the same width whether contextual alternates are on or off.
    for punctuation, shapes, values in (
        ("–—", "፴", (0, 10, 24)),
        ("–—", "፷፼", (0, 0, 12)),
        (";", "፳፹፰፴፵፷፼", (0, 0, 24)),
        (",;", "ጄꬌዼዴꬋꬊꬉዿዻዺዹጇጃጂጁዷዳዲዱቭኯⶈያⶵⶑⷆ", (0, 0, 16)),
    ):
        for left in punctuation:
            for right in shapes:
                base = cmap[ord(right)]
                pairs[cmap[ord(left)], base] = values
                if 0x1369 <= ord(right) <= 0x137C:
                    pairs[cmap[ord(left)], base + ".init"] = values

    return _apply_pairs(font, table, {("kern", ("ethi",), False): pairs})
