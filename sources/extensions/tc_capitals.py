"""Case partners for the phonetic letters in Traditional Chinese text."""

from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple

from .japanese import SLANT, WEIGHTS, variations
from .tc_symbols import _upsilon

CHARACTERS = "ƆƐꞮƟƩƱⱯⱭꞬ"


def _round(pen, index, stem, bar, side, over, descending):
    """Open the stem of the alpha into the descending hook of script G."""
    width = (854, 850, 864)[index]
    right = width - (126, 100, 72)[index]
    inner = right - stem
    edge = right - stem * .18
    mid = (side + edge) / 2
    base = (32 if descending else 0) - over
    top = 730 + over
    waist = (base + top) / 2

    def bowl(target, left, outer, low, high):
        # Match the curvature of the counter to the exterior at every weight.
        x0, x1 = mid - (mid - left) * .45, mid + (outer - mid) * .45
        y0, y1 = waist - (waist - low) * .45, waist + (high - waist) * .45
        target.moveTo((mid, low))
        target.qCurveTo((x0, low), (left, y0), (left, waist))
        target.qCurveTo((left, y1), (x0, high), (mid, high))
        target.qCurveTo((x1, high), (outer, y1), (outer, waist))
        target.qCurveTo((outer, y0), (x1, low), (mid, low))
        target.closePath()

    bowl(pen, side, edge, base, top)
    bowl(ReverseContourPen(pen), side + stem, inner - 2, base + bar, top - bar)
    pen.moveTo((inner, 730))
    pen.lineTo((right, 730))
    if descending:
        foot = (-206, -210, -222)[index]
        end = side + (125, 93, 65)[index]
        pen.lineTo((right, 108))
        pen.qCurveTo((right, foot), (mid, foot))
        pen.qCurveTo((end + 75, foot), (end, foot + 14))
        pen.lineTo((end, foot + bar + 14))
        pen.qCurveTo((end + 75, foot + bar), (mid, foot + bar))
        pen.qCurveTo((inner, foot + bar), (inner, 104))
    else:
        pen.lineTo((right, 0))
        pen.lineTo((inner, 0))
    pen.closePath()
    return width


def _draw(char, index, glyphs, names, slant):
    pen = TTGlyphPen(None)
    if char in names:
        source = glyphs[names[char]]
        width = source.width
        target = pen
        if char in "ƆƐ":
            # Undo the italic before reflecting the cap and restoring its angle.
            target = TransformPen(ReverseContourPen(pen), (-1, 0, 2*slant, 1, width - 730*slant, 0))
        elif char == "Ɐ":
            pad = (4, 12, 24)[index]
            target = TransformPen(pen, (-1, 0, 0, -1, width + pad, 730))
            width += 2 * pad
        source.draw(target)
    else:
        target = TransformPen(pen, (1, 0, slant, 1, -365*slant, 0))
        stem, bar = (32, 98, 186)[index], (30, 88, 162)[index]
        side, over = (70, 56, 38)[index], (16, 18, 20)[index]
        if char == "Ʊ":
            width = (810, 824, 842)[index]
            _upsilon(target, width, 730, stem, bar, side, over)
        elif char == "Ʃ":
            width = (637, 662, 696)[index]
            outer, inner = (334, 296, 237)[index], (375, 417, 463)[index]
            top = 730 - bar
            cut = side + (49, 136, 214)[index]
            target.moveTo((side, 0))
            for p in ((side, bar*.8), (outer, 365), (side, 730 - bar*.8), (side, 730),
                      (width - side - 16, 730), (width - side - 16, top), (cut, top),
                      (inner, 365), (cut, bar), (width - side, bar), (width - side, 0)):
                target.lineTo(p)
            target.closePath()
        else:
            width = _round(target, index, stem, bar, side, over, char == "Ɡ")
    glyph = pen.glyph()
    if glyph.numberOfContours > 1:
        glyph.flags[0] |= flagOverlapSimple
    return glyph, round(width)


def add(font, cmap, italic):
    """Append compatible phonetic capitals and their variable advance widths."""
    glyphs = [font.getGlyphSet(location={"wght": w}) for w in WEIGHTS]
    names = {char: cmap[ord(src)] for char, src in zip("ƆƐƟⱯ", "CЗӨA", strict=True)}
    # post format 3 discards glyph names. Resolve the barred I via its feature.
    table = font["GSUB"].table
    feature = next(r.Feature for r in table.FeatureList.FeatureRecord if r.FeatureTag == "ss01")
    for i in feature.LookupListIndex:
        for sub in table.LookupList.Lookup[i].SubTable:
            mapping = getattr(getattr(sub, "ExtSubTable", sub), "mapping", {})
            if cmap[ord("I")] in mapping:
                names["Ɪ"] = mapping[cmap[ord("I")]]
    if "Ɪ" not in names:
        raise ValueError("Sora ss01 alternate I is missing")

    glyf = font["glyf"]
    for char in CHARACTERS:
        if ord(char) in cmap:
            continue
        (thin, lo), (regular, width), (bold, hi) = [
            _draw(char, i, g, names, SLANT if italic else 0) for i, g in enumerate(glyphs)]
        for other in (thin, bold):
            if other.flags != regular.flags or other.endPtsOfContours != regular.endPtsOfContours:
                raise ValueError(f"Incompatible phonetic capital masters for {char}")
        changes = variations(regular, thin.coordinates, bold.coordinates)
        for change, advance in zip(changes, (lo, hi), strict=True):
            change.coordinates[-3] = (advance - width, 0)
        name = f"tc.uni{ord(char):04X}"
        regular.recalcBounds(glyf)
        glyf[name] = regular
        font["hmtx"][name] = width, regular.xMin
        font["gvar"].variations[name] = changes
        cmap[ord(char)] = name
