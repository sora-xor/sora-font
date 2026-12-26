"""Attach combining top marks to additional Latin letters in multilingual Sora."""

from copy import deepcopy

from .main_latin_anchors import _top_subtable


# Reuse cap and x-height anchors, including their variation indices. The
# Eng follows N, while thorn uses the same rising stem as I or b. Eth needs
# extra clearance above the diagonal crossing its ascender.
_MODELS = {
    "Þ": ("I", 0, 0),
    "þ": ("b", 0, 0),
    "Ŋ": ("N", 0, 0),
    "Œ": ("W", 4, 0),
    "œ": ("m", 60, 0),
    "ẞ": ("B", 30, 0),
    "ß": ("B", -38, 0),
    "ð": ("B", -22, 65),
}


def apply(font):
    """Extend the compiled top-mark subtable after main_latin_anchors.apply."""
    cmap = font.getBestCmap()
    table = _top_subtable(font, cmap)
    records = dict(zip(table.BaseCoverage.glyphs, table.BaseArray.BaseRecord, strict=True))
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    for char, (model, dx, dy) in _MODELS.items():
        name = cmap[ord(char)]
        if name in records:
            continue
        if classes.get(name, 0) not in (0, 1):
            raise ValueError(f"Unexpected Latin base class for {name}")
        record = deepcopy(records[cmap[ord(model)]])
        anchor = record.BaseAnchor[0]
        anchor.XCoordinate += dx
        anchor.YCoordinate += dy
        records[name] = record
        classes[name] = 1

    if len(records) == len(table.BaseCoverage.glyphs):
        return False
    names = sorted(records, key=font.getGlyphID)
    table.BaseCoverage.glyphs = names
    table.BaseArray.BaseRecord = [records[name] for name in names]
    table.BaseArray.BaseCount = len(names)
    return True
