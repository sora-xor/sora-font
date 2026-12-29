"""Keep standardized Han variants selectable in a split Sora TC family."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import chain
from unicodedata import decomposition

from fontTools.ttLib.tables._c_m_a_p import CmapSubtable


def sequences():
    """Return (base, selector, compatibility) triples for the Unicode 18.0 inventory.

    Canonical decompositions give the base. For these two ranges, the selector
    index equals the rank of the compatibility character among those with the
    same base. Count *all* entries before filtering by repertoire. The digest
    pins the complete result against the CJK compatibility records in
    https://www.unicode.org/Public/18.0.0/ucd/StandardizedVariants.txt
    """
    result, counts = [], Counter()
    for target in chain(range(0xF900, 0xFB00), range(0x2F800, 0x2FA20)):
        value = decomposition(chr(target))
        if value:
            base = int(value, 16)
            result.append((base, 0xFE00 + counts[base], target))
            counts[base] += 1
    data = "".join("%X %X %X\n" % row for row in sorted(result)).encode("ascii")
    if sha256(data).hexdigest() != "8524be74d7cdaa58fedbae7b426d743358a23cdb953880353883e27c24dceda4":
        raise ValueError("Unexpected CJK compatibility variation sequences")
    return result


def _table(font):
    cmap = font["cmap"]
    table = cmap.getcmap(0, 5)
    if table is None:
        table = CmapSubtable.newSubtable(14)
        table.platformID, table.platEncID, table.language = 0, 5, 0xFF
        table.cmap, table.uvsDict = {}, {}
        cmap.tables.append(table)
    if table.format != 14:
        raise ValueError("Expected a Unicode variation sequence subtable")
    return table


def apply(main, ext):
    """Add variants in place to two matching full TTFonts. Return Han counts.

    Call after both families have their final drawings, before generating
    Compact or web subsets. Keep encoded repertoires unchanged. An alternate
    must live in the base character's font, even when the compatibility
    character itself normally requires the other family.
    """
    fonts = main, ext
    if any(f["head"].unitsPerEm != 1000 for f in fonts) or any(
        getattr(main["OS/2"], prop) != getattr(ext["OS/2"], prop)
        for prop in ("usWeightClass", "fsSelection")
    ) or ("gvar" in main) != ("gvar" in ext):
        raise ValueError("Expected matching styles of Sora TC and Sora TC Ext")

    # Read the original metric counts and glyph order before appending glyphs.
    cmaps = [f.getBestCmap() for f in fonts]
    outlines = [f["glyf"] for f in fonts]
    metrics = [(f["hmtx"].metrics, f["vmtx"].metrics) for f in fonts]
    deltas = [f["gvar"].variations if "gvar" in f else None for f in fonts]
    rows = []
    for i, font in enumerate(fonts):
        table = _table(font)
        entries = {vs: dict(group) for vs, group in table.uvsDict.items()}
        count = 0
        for base, selector, target in sequences():
            if base not in cmaps[i]:
                continue
            donor = i if target in cmaps[i] else 1 - i
            if target not in cmaps[donor]:
                continue
            origin = cmaps[donor][target]
            glyph = outlines[donor][origin]
            if glyph.numberOfContours <= 0:
                raise ValueError(f"Expected a simple Han outline at U+{target:04X}")
            # An independent glyph prevents locl from changing an explicit
            # request. Its name also identifies the input sequence for print.
            # The source build uses internal names until the first save.
            # Resolve the production name as well when working in memory.
            base_name = cmaps[i][base]
            production = getattr(font["post"], "mapping", {}).get(base_name, base_name)
            alternate = f"{production}_uni{selector:04X}"
            group = entries.setdefault(selector, {})
            if alternate in outlines[i].glyphs and group.get(base) != alternate:
                raise ValueError(f"Duplicate Han alternate {alternate}")
            outlines[i][alternate] = deepcopy(glyph)
            for dst, src in zip(metrics[i], metrics[donor], strict=True):
                dst[alternate] = src[origin]
            if deltas[i] is not None:
                deltas[i][alternate] = deepcopy(deltas[donor][origin])
            group[base] = alternate
            count += 1
        if len(outlines[i].glyphOrder) > 65535:
            raise ValueError("Too many Sora TC glyphs after adding variants")
        font.setGlyphOrder(outlines[i].glyphOrder)
        table.uvsDict = {vs: sorted(group.items()) for vs, group in entries.items()}
        font["OS/2"].recalcAvgCharWidth(font)
        rows.append(count)
    if rows != [822, 74]:
        raise ValueError(f"Incomplete Han variation sequence inventory {rows}")
    return tuple(rows)
