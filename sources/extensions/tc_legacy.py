"""Complete the legacy Western repertoire in both Traditional Chinese faces."""

from copy import deepcopy

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates, flagOverlapSimple

from .japanese import SLANT, WEIGHTS, variations


def _outline(source):
    pen = TTGlyphPen(None)
    source.draw(pen)
    return pen.glyph()


def _hooked(source, descender, slant, pad):
    """Join the stem of F or f to the curves and terminal of Sora's j."""
    glyph = _outline(source)
    stem = glyph.endPtsOfContours[0]
    end = descender.endPtsOfContours[0]
    if stem not in (3, 11) or end not in (11, 12):
        raise ValueError("Unexpected Sora stem or descender")

    body = glyph.coordinates[:]
    hook = descender.coordinates[:end + 1]
    # Align each side independently. The stem widths differ slightly in Bold.
    left = body[0][0] - hook[5][0] + round(slant * hook[5][1])
    right = body[stem][0] - hook[8][0] + round(slant * hook[8][1])
    points = ([(x + left, y) for x, y in hook[:6]] + body[1:stem]
              + [(x + right, y) for x, y in hook[8:]] + body[stem + 1:])
    glyph.coordinates = GlyphCoordinates((x + pad, y) for x, y in points)
    glyph.flags = (descender.flags[:6] + glyph.flags[1:stem] + descender.flags[8:end + 1]
                   + glyph.flags[stem + 1:])
    glyph.flags[0] |= flagOverlapSimple
    glyph.endPtsOfContours = [i + len(points) - len(body) for i in glyph.endPtsOfContours]
    # Without f's ligatures, give the crossbar room before the next letter.
    extra = 20 if stem == 11 else 0
    return glyph, round(source.width) + pad + extra


def add(font, cmap, italic):
    """Append separate soft hyphen and hooked F/f glyphs before layout setup."""
    glyf, metrics, gvar = font["glyf"], font["hmtx"], font["gvar"].variations
    if 0xAD not in cmap:
        hyphen = cmap[ord("-")]
        name = "tc.uni00AD"
        glyf[name] = deepcopy(glyf[hyphen])
        metrics[name] = metrics[hyphen]
        gvar[name] = deepcopy(gvar[hyphen])
        cmap[0xAD] = name

    sets = [font.getGlyphSet(location={"wght": w}) for w in WEIGHTS]
    hooks = [_outline(g[cmap[ord("j")]]) for g in sets]
    for char, base in (("Ƒ", "F"), ("ƒ", "f")):
        if ord(char) in cmap:
            continue
        (thin, lo), (regular, width), (bold, hi) = [
            _hooked(g[cmap[ord(base)]], hook, SLANT if italic else 0, pad)
            for g, hook, pad in zip(sets, hooks, (66, 72, 72), strict=True)]
        for other in (thin, bold):
            if other.flags != regular.flags or other.endPtsOfContours != regular.endPtsOfContours:
                raise ValueError(f"Incompatible hooked letter masters for {char}")
        changes = variations(regular, thin.coordinates, bold.coordinates)
        for change, advance in zip(changes, (lo, hi), strict=True):
            change.coordinates[-3] = (advance - width, 0)
        name = f"tc.uni{ord(char):04X}"
        regular.recalcBounds(glyf)
        glyf[name] = regular
        metrics[name] = width, regular.xMin
        gvar[name] = changes
        cmap[ord(char)] = name
