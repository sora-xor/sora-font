"""Sora phonetic letters and symbols for Big5 and the Hong Kong supplement."""

from math import radians, tan

from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple


CHARACTERS = "ɐɔɛɪɵʃʊˍ‾∼"
_BASES = {"ɐ": "a", "ɔ": "c", "ɛ": "з", "ɵ": "ө"}


def _esh(pen, width, top, bottom, stem, bar):
    """Join the hooks of an f and a descending j around a continuous stem."""
    left, right = (width - stem) / 2, (width + stem) / 2
    outer, inner = 176, 176 - (stem + bar) * .40
    pen.moveTo((left, top - outer))
    pen.qCurveTo((left, top), (left + outer, top))
    pen.lineTo((width - 20, top))
    pen.lineTo((width - 20, top - bar))
    pen.lineTo((right + inner, top - bar))
    pen.qCurveTo((right, top - bar), (right, top - bar - inner))
    pen.lineTo((right, bottom + outer))
    pen.qCurveTo((right, bottom), (right - outer, bottom))
    pen.lineTo((20, bottom))
    pen.lineTo((20, bottom + bar))
    pen.lineTo((left - inner, bottom + bar))
    pen.qCurveTo((left, bottom + bar), (left, bottom + bar + inner))
    pen.closePath()


def _upsilon(pen, width, height, stem, bar, side, over):
    """An open horseshoe with level cuts and a bowl matching lowercase o."""
    mid = width / 2
    shoulder = height - bar
    base, center = -over, height * .43
    # Keep a clear opening between the bars even in ExtraBold.
    spur = mid - 126 + stem * .25
    join = spur - (stem * .78 + 11)

    pen.moveTo((mid, base))
    pen.qCurveTo((side, base), (side, center))
    pen.qCurveTo((side, center + 97), (join, shoulder))
    pen.lineTo((side, shoulder))
    pen.lineTo((side, height))
    pen.lineTo((spur, height))
    pen.lineTo((spur, shoulder))
    pen.qCurveTo((side + stem, center + 98), (side + stem, center))
    pen.qCurveTo((side + stem, base + bar), (mid, base + bar))
    pen.qCurveTo((width - side - stem, base + bar), (width - side - stem, center))
    pen.qCurveTo((width - side - stem, center + 98), (width - spur, shoulder))
    pen.lineTo((width - spur, height))
    pen.lineTo((width - side, height))
    pen.lineTo((width - side, shoulder))
    pen.lineTo((width - join, shoulder))
    pen.qCurveTo((width - side, center + 97), (width - side, center))
    pen.qCurveTo((width - side, base), (mid, base))
    pen.closePath()


def draw(char, weight, glyphset, latin, italic):
    """Return a simple TrueType outline and its advance at one Sora master."""
    index = (100, 400, 800).index(weight)
    height = (520, 534, 552)[index]
    stem, bar = (32, 96, 182)[index], (30, 86, 152)[index]
    slant = tan(radians(9)) if italic else 0
    pen = TTGlyphPen(None)
    upright = TransformPen(pen, (1, 0, slant, 1, -slant * height / 2, 0))

    if char in _BASES:
        source = glyphset[latin[ord(_BASES[char])]]
        width = source.width
        if char == "ɐ":
            source.draw(TransformPen(pen, (-1, 0, 0, -1, width, height)))
        elif char in "ɔɛ":
            # Reflect in the upright drawing space, then restore the italic.
            source.draw(TransformPen(ReverseContourPen(pen),
                                     (-1, 0, 2 * slant, 1, width - slant * height, 0)))
        else:
            source.draw(pen)
    elif char == "ɪ":
        # Shorten Sora's alternate I at the stem, keeping its bar weights.
        source = glyphset["I.salt"]
        width = source.width
        source.draw(pen)
        pen.points = [(x + slant * (height - 730) * (.5 if y > 365 else -.5),
                       y + (height - 730 if y > 365 else 0)) for x, y in pen.points]
    elif char == "ʃ":
        width = (386, 420, 474)[index]
        _esh(upright, width, (730, 734, 742)[index], (-202, -204, -206)[index], stem, bar)
    elif char == "ʊ":
        width = glyphset[latin[ord("o")]].width
        _upsilon(upright, width, height, stem, bar, (62, 52, 34)[index], (16, 18, 20)[index])
    elif char == "∼":
        width = glyphset[latin[ord("+")]].width
        wave = glyphset[latin[ord("~")]]
        wave.draw(TransformPen(pen, (1, 0, 0, 1, (width - wave.width) / 2, 23)))
    elif char in "ˍ‾":
        if char == "ˍ":
            edge, bottom, top = 32, (-100, -132, -184)[index], (-72, -60, -48)[index]
            width = (226, 278, 360)[index] + 2 * edge
        else:
            edge, bottom, top = 0, (680, 666, 642)[index], (708, 735, 768)[index]
            width = glyphset[latin[ord("_")]].width
        upright.moveTo((edge, bottom))
        upright.lineTo((edge, top))
        upright.lineTo((width - edge, top))
        upright.lineTo((width - edge, bottom))
        upright.closePath()
    else:
        raise ValueError(f"No Sora TC symbol for {char!r}")
    glyph = pen.glyph()
    if glyph.numberOfContours > 1:
        glyph.flags[0] |= flagOverlapSimple
    return glyph, round(width)
