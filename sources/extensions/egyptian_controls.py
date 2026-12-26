"""Unencoded rotations and the signs of Egyptian Hieroglyph Format Controls."""

from copy import copy
from math import cos, radians, sin

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates

from .egyptian_variants import ROTATIONS


def rotated(drawing, degrees):
    """Rotate the upright skeleton about its center before applying the italic."""
    glyph, masters, advance = drawing
    a, b = cos(radians(degrees)), sin(radians(degrees))
    rotated_masters = []
    for coords in masters:
        coords = GlyphCoordinates(coords)
        coords.translate((-advance / 2, -365))
        coords.transform(((a, -b), (b, a)))
        rotated_masters.append(coords)
    xmin, ymin, xmax, ymax = rotated_masters[2].calcBounds()
    factor = min(1, 1100 / (xmax - xmin), 828 / (ymax - ymin))
    width = round((xmax - xmin) * factor) + 150
    for coords in rotated_masters:
        coords.translate((-(xmax + xmin) / 2, -(ymax + ymin) / 2))
        coords.scale((factor, factor))
        coords.translate((width / 2, 365))
        coords.toInt()
    return copy(glyph), rotated_masters, width


def alternates():
    angles = {}
    for selector, degrees, signs in ROTATIONS:
        for cp in signs:
            angles.setdefault(cp, []).append((selector, degrees))
    return angles


def control(cp, expanded=False):
    """Return a drawing and advance for a control, blank or lacuna."""
    if cp <= 0x13440:
        return Glyph(), 0
    pen = TTGlyphPen(None)
    if cp <= 0x13446:
        w, h = [(740, 740), (370, 370), (740, 740), (370, 370),
                (370, 740), (740, 370)][cp - 0x13441]
        if cp >= 0x13443:
            # Lost signs are solid rectangles. Expanded variants fill the gap
            # between adjacent lacunae, including the interline space.
            inset = 0 if expanded else 38
            y0, y1 = (365 - h // 2 + inset, 365 + h // 2 - inset)
            if expanded and h == 740:
                y0, y1 = -290, 970
            pen.moveTo((inset, y0))
            pen.lineTo((inset, y1))
            pen.lineTo((w - inset, y1))
            pen.lineTo((w - inset, y0))
            pen.closePath()
        return pen.glyph(), w
    # Bits in the damaged-mark block enumerate top and bottom of the start
    # side, then top and bottom of the end side. Hatch each quarter separately.
    for bit in range(4):
        if not (cp - 0x13446) & (1 << bit):
            continue
        x, y = -370 + 370 * (bit // 2), 365 - 370 * (bit % 2)
        for d in range(-288, 289, 72):
            x0, y0 = x + max(0, d), y + max(0, -d)
            length = 370 - abs(d) - 13
            pen.moveTo((x0, y0 + 13))
            pen.lineTo((x0 + length, y0 + length + 13))
            pen.lineTo((x0 + length + 13, y0 + length))
            pen.lineTo((x0 + 13, y0))
            pen.closePath()
    return pen.glyph(), 0
