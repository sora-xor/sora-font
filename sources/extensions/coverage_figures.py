"""Opt-in 676-unit figures for the new writing systems, in both outline formats."""

from copy import deepcopy
from functools import lru_cache
from unicodedata import category

from fontTools.otlLib.builder import buildLookup, buildSingleSubstSubtable
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from .expanded_layout import _charstring, extend_advances, original_advances
from .script_sources import SCRIPTS
from .static_contours import merge_overlaps

CELL = 676


@lru_cache(maxsize=2)
def drawings(fitted, italic):
    """Use the same three fitted drawings in TrueType, CFF and gvar."""
    figures = {}
    for tag, (_, first, *_) in SCRIPTS.items():
        if tag == "Grek":
            continue
        path = fitted / (tag + ("-Italic" if italic else "") + ".ttf")
        with TTFont(path, recalcTimestamp=False) as source:
            masters = [source.getGlyphSet(location={"wght": w}) for w in (100, 400, 800)]
            names = {}
            for cp, name in source.getBestCmap().items():
                if first <= cp < first + 128 and category(chr(cp)) in {"Nd", "Sc"}:
                    names[name] = cp, ""
            # Odia selects weight-specific drawings before the figure
            # features run. Keep tabular counterparts for those as well.
            if tag == "Orya":
                for name in source.getGlyphOrder():
                    base, separator, _ = name.partition(".BRACKET.")
                    if separator and base in names:
                        names[name] = names[base][0], f"{tag}.{source.getGlyphID(name)}"
            for name, key in names.items():
                glyphs = []
                for master in masters:
                    pen = TTGlyphPen(None)
                    master[name].draw(pen)
                    glyph = pen.glyph()
                    glyph.recalcBounds(None)
                    glyphs.append(glyph)
                # A constant horizontal scale across weights preserves the
                # contrast of Thin vs ExtraBold. Leave room for ink on
                # both sides, including the italic overhang.
                width = max(g.xMax - g.xMin for g in glyphs)
                scale = min(1, (CELL - 68) / width)
                for glyph in glyphs:
                    centre = (glyph.xMin + glyph.xMax) / 2
                    glyph.coordinates = GlyphCoordinates(
                        (round((x - centre) * scale + CELL / 2), y) for x, y in glyph.coordinates)
                    glyph.flags[0] |= 0x40
                    glyph.recalcBounds(None)
                thin, regular, bold = glyphs
                if any(g.endPtsOfContours != regular.endPtsOfContours for g in (thin, bold)):
                    raise ValueError(f"Incompatible tabular masters for {chr(cp)}")
                figures[key] = regular, thin.coordinates - regular.coordinates, bold.coordinates - regular.coordinates
    if len({cp for cp, _ in figures}) != 92:
        raise ValueError("Incomplete script figure set")
    return figures


def apply(font, fitted):
    italic = bool(font["head"].macStyle & 2)
    axis = font["OS/2"].usWeightClass
    cmap = font.getBestCmap()
    mapping = {}
    order = list(font.getGlyphOrder())
    metrics = font["hmtx"].metrics
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    variable = "gvar" in font
    if variable:
        hvar = original_advances(font)
        variations = font["gvar"].variations
    if "glyf" in font:
        glyf = font["glyf"]
    else:
        top = font["CFF "].cff.topDictIndex[0]
    for (cp, variant), (glyph, thin, bold) in sorted(drawings(fitted, italic).items()):
        name = (variant or f"uni{cp:04X}") + ".tnum"
        if name in metrics:
            raise ValueError(f"Duplicate {name}")
        mapping[variant or cmap[cp]] = name
        order.append(name)
        if variable:
            variations[name] = [
                TupleVariation({"wght": (min(0, end), end, max(0, end))}, list(delta) + [(0, 0)] * 4)
                for end, delta in ((-1, thin), (1, bold))
            ]
        elif axis != 400:
            glyph = deepcopy(glyph)
            delta = thin * ((400 - axis) / 300) if axis < 400 else bold * ((axis - 400) / 400)
            glyph.coordinates += delta
            glyph.coordinates.toInt()
            glyph.recalcBounds(None)
        if not variable:
            glyph = merge_overlaps(glyph)
        if "glyf" in font:
            glyf[name] = glyph
            bearing = glyph.xMin
        else:
            bearing = _charstring(top, name, glyph, CELL)
        metrics[name] = CELL, bearing
        classes[name] = 1
    font.setGlyphOrder(order)
    font["maxp"].numGlyphs = len(order)
    if variable:
        extend_advances(font, hvar)
    font["OS/2"].recalcAvgCharWidth(font)
    table = font["GSUB"].table
    index, = [i for i, r in enumerate(table.FeatureList.FeatureRecord) if r.FeatureTag == "tnum"]
    feature = table.FeatureList.FeatureRecord[index].Feature
    feature.LookupListIndex.append(len(table.LookupList.Lookup))
    feature.LookupCount = len(feature.LookupListIndex)
    table.LookupList.Lookup.append(buildLookup([buildSingleSubstSubtable(mapping)]))
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    scripts = {s for _, _, tags, *_ in SCRIPTS.values() for s in tags}
    for record in table.ScriptList.ScriptRecord:
        if record.ScriptTag not in scripts:
            continue
        script = record.Script
        for lang in [script.DefaultLangSys] + [rec.LangSys for rec in script.LangSysRecord]:
            if lang and index not in lang.FeatureIndex:
                lang.FeatureIndex.append(index)
                lang.FeatureIndex.sort()
                lang.FeatureCount = len(lang.FeatureIndex)
