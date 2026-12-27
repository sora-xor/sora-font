"""Complete the optional figure grid in the main Sora exports."""

from copy import deepcopy
from math import radians, tan

from fontTools.misc.roundTools import otRound
from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib.tables.TupleVariation import TupleVariation


# Bengali rupee mark, ganda, North Indic rupee mark, Shan and Tai Laing.
_CODES = (0x09F2, 0x09FB, 0xA838, *range(0x1090, 0x109A), *range(0xA9F0, 0xA9FA))


def _fit(points, width, lean):
    # Match the Burmese figures' minimum 32 units per side. Measure before
    # applying the italic lean so fitting even the wide Tai Laing nine
    # preserves the original stem angle, height, baseline and descenders.
    xs = [x - lean * (y - 365) for x, y in points]
    left, right = min(xs), max(xs)
    factor = min(1, (width - 64) / (right - left))
    return Transform(factor, 0, lean * (1 - factor), 1,
                     (width - (left + right) * factor) / 2 - 365 * lean * (1 - factor), 0)


def _quadratic(font, source, target, width, lean):
    glyf = font["glyf"]
    original = glyf[source]
    if original.isComposite():
        raise ValueError(f"Expected a simple Sora figure for {source}")
    glyph = deepcopy(original)
    glyph.removeHinting()
    points = original.coordinates
    fit = _fit(points, width, lean)
    for i, point in enumerate(points):
        glyph.coordinates[i] = (otRound(fit.transformPoint(point)[0]), point[1])
    glyph.recalcBounds(glyf)
    glyf[target] = glyph
    if "gvar" in font:
        # Sora has three masters. Fit each independently, preserving every
        # contour point and keeping both horizontal phantom deltas zero.
        variations = []
        for variation in font["gvar"].variations[source]:
            v = deepcopy(variation)
            if None in v.coordinates:
                coords, controls = glyf._getCoordinatesAndControls(source, font["hmtx"].metrics)
                v.calcInferredDeltas(coords, controls.endPts)
            master = [(x + dx, y + dy) for (x, y), (dx, dy) in zip(points, v.coordinates)]
            fit = _fit(master, width, lean)
            deltas = [(otRound(fit.transformPoint(pt)[0]) - x, pt[1] - y)
                      for pt, (x, y) in zip(master, glyph.coordinates)]
            variations.append(TupleVariation(v.axes, deltas + [(0, 0)] * 4))
        font["gvar"].variations[target] = variations
    return glyph.xMin


def _cubic(font, source, target, width, lean):
    top = font["CFF "].cff.topDictIndex[0]
    chars = top.CharStrings
    char = chars[source]
    bounds = BoundsPen(None)
    char.draw(TransformPen(bounds, Transform(1, 0, -lean, 1, lean * 365, 0)))
    left, _, right, _ = bounds.bounds
    fit = _fit(((left, 365), (right, 365)), width, lean)
    advance = None if width == top.Private.defaultWidthX else width - top.Private.nominalWidthX
    pen = T2CharStringPen(advance, None)
    char.draw(TransformPen(pen, fit))
    alternate = pen.getCharString(private=top.Private, globalSubrs=top.GlobalSubrs)
    if chars.charStringsAreIndexed:
        chars.charStrings[target] = len(chars.charStringsIndex)
        chars.charStringsIndex.append(alternate)
    else:
        chars[target] = alternate
    top.charset.append(target)
    top.numGlyphs = len(top.charset)
    bounds = BoundsPen(None)
    alternate.draw(bounds)
    return otRound(bounds.bounds[0])


def apply(font):
    """Append unencoded alternates, retaining original GIDs and default spacing."""
    cmap = font.getBestCmap()
    if not all(cp in cmap for cp in _CODES):
        return False
    table = font["GSUB"].table
    indices = {i for r in table.FeatureList.FeatureRecord if r.FeatureTag == "tnum"
               for i in r.Feature.LookupListIndex}
    mapping, = (st.mapping for i in indices for sub in table.LookupList.Lookup[i].SubTable
                if cmap[0x1040] in getattr(st := getattr(sub, "ExtSubTable", sub), "mapping", {}))
    pending = [cmap[cp] for cp in _CODES if cmap[cp] not in mapping]
    if not pending:
        return False
    order = list(font.getGlyphOrder())
    new = [name + ".tnum" for name in pending]
    if set(new).intersection(order):
        raise ValueError("Unmapped tabular glyph already exists")
    zero = mapping[cmap[0x1040]]
    width = font["hmtx"][zero][0]
    lean = tan(radians(-font["post"].italicAngle))
    draw = _quadratic if "glyf" in font else _cubic
    # Read the old maps before appending the first glyph.
    hvar = font["HVAR"].table.AdvWidthMap.mapping if "HVAR" in font else None
    if "gvar" in font:
        font["gvar"].variations[pending[0]]
    for source, target in zip(pending, new, strict=True):
        bearing = draw(font, source, target, width, lean)
        font["hmtx"][target] = (width, bearing)
        if hvar is not None:
            hvar[target] = hvar[zero]
        mapping[source] = target
    font.setGlyphOrder(order + new)
    font["maxp"].numGlyphs = len(order) + len(new)
    font["OS/2"].recalcAvgCharWidth(font)
    return True
