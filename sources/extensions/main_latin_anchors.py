"""Complete Sora's Latin top anchors without rebuilding the mark lookups."""

from copy import deepcopy


# Target, existing base with the same attachment geometry, horizontal offset.
# The Cyrillic lookalikes reuse these Latin drawings. Copying the full record
# also carries its variation indices, including the changing x-height.
_TOP = {
    "B": ("В", 0),
    "M": ("М", 0),
    "P": ("Р", 0),
    "X": ("Х", 0),
    "p": ("р", 0),
    "x": ("х", 0),
    "b": ("h", 0),    # identical ascender
    "F": ("E", -8),   # centre of the top bar
    "V": ("Х", 4),
    "f": ("I", 95),   # above the hook, at cap height
    "q": ("o", -14),  # centre of the bowl, excluding the downstroke
    "v": ("х", -5),
    "Æ": ("W", 10),
    "æ": ("m", 0),
}


def _top_subtable(font, cmap):
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            if (hasattr(sub, "BaseCoverage")
                    and cmap[0x0307] in sub.MarkCoverage.glyphs
                    and cmap[ord("A")] in sub.BaseCoverage.glyphs):
                if sub.ClassCount != 1 or cmap[0x0301] not in sub.MarkCoverage.glyphs:
                    raise ValueError("Review Sora's Latin top mark classes")
                return sub
    raise ValueError("Missing Latin mark-to-base coverage")


def apply(font):
    """Extend the compiled full family's mark-to-base table once per face."""
    cmap = font.getBestCmap()
    sub = _top_subtable(font, cmap)
    records = dict(zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord, strict=True))
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    added = False
    for char, (model, dx) in _TOP.items():
        name = cmap[ord(char)]
        if name in records:
            continue
        if classes.get(name, 0) not in (0, 1):
            raise ValueError(f"Unexpected GDEF class for {name}")
        record = deepcopy(records[cmap[ord(model)]])
        record.BaseAnchor[0].XCoordinate += dx
        records[name] = record
        classes[name] = 1
        added = True
    if added:
        # Coverage indices address the parallel base array in glyph ID order.
        names = sorted(records, key=font.getGlyphID)
        sub.BaseCoverage.glyphs = names
        sub.BaseArray.BaseRecord = [records[name] for name in names]
        sub.BaseArray.BaseCount = len(names)
    return added
