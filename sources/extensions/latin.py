"""Shared corrections applied to master UFOs before interpolation."""

import unicodedata
from math import cos, sin, tau

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from ufo2ft.filters.dottedCircle import DottedCircleFilter, circle

from ufoLib2.objects import Component
from ufo2ft.filters.decomposeTransformedComponents import DecomposeTransformedComponentsFilter


def marks(font, weight, italic):
    # Space the five modifier letters separately from zero-width combining marks.
    for code, name in ((0x2C7, "caron"), (0x2D8, "breve"), (0x2D9, "dotaccent"),
                       (0x2DB, "ogonek"), (0x2DD, "hungarumlaut")):
        base = name + "comb"
        bounds = font[base].getBounds(font)
        glyph = font.newGlyph(name)
        glyph.unicodes = [code]
        glyph.width = max(300, round(bounds.xMax - bounds.xMin + 64))
        offset = round((glyph.width - bounds.xMax - bounds.xMin) / 2)
        glyph.components.append(Component(base, (1, 0, 0, 1, offset, 0)))

    # A visible base for isolated combining marks, with matching anchors.
    dotted = font.newGlyph("uni25CC")
    dotted.unicodes = [0x25CC]
    dotted.width = font["o"].width
    middle = font.info.xHeight / 2
    dot = {100: 19, 400: 32, 800: 43}[weight]
    radius = middle - dot
    pen = ReverseContourPen(dotted.getPen())
    for index in range(12):
        angle = tau * index / 12
        x, y = radius * cos(angle), radius * sin(angle)
        circle(pen, (dotted.width / 2 + x + (0.158 * y if italic else 0), middle + y), dot)
    DottedCircleFilter()(font)
    for anchor in dotted.anchors:
        if anchor.name in ("top", "bottom", "center", "ogonek"):
            ref = next(a for a in font["o"].anchors if a.name == anchor.name)
            anchor.x, anchor.y = ref.x, ref.y


def extend(masters, italic):
    for weight, font in masters.items():
        marks(font, weight, italic)
        # Some italic composites retained the upright sidebearings after the
        # underlying letters were optically respaced. Keep the accent placement.
        if italic:
            for glyph in font:
                if not glyph.unicodes or len(glyph.components) != 2:
                    continue
                base = glyph.components[0]
                text = unicodedata.normalize("NFD", chr(glyph.unicodes[0]))
                if len(text) > 1 and ord(text[0]) in font[base.baseGlyph].unicodes:
                    base.transformation = (1, 0, 0, 1, 0, 0)
                    glyph.width = font[base.baseGlyph].width

        # Lowercase counterpart of Ǻ. Place a cap acute above the lowercase ring.
        glyph = font.newGlyph("aringacute")
        glyph.unicodes = [0x01FB]
        glyph.width = font["aring"].width
        glyph.components.append(Component("aring"))
        ring = font["aring"].components[1]
        top = next(a for a in font[ring.baseGlyph].anchors if a.name == "top")
        attach = next(a for a in font["acutecomb.case"].anchors if a.name == "_top")
        x, y = ring.transformation.transformPoint((top.x, top.y))
        glyph.components.append(Component("acutecomb.case", (1, 0, 0, 1, x - attach.x, y - attach.y)))
        for members in font.groups.values():
            if "aring" in members:
                members.append(glyph.name)

        # Keep the operators centred on one advance across the entire weight axis.
        # Their original widths agree at Regular but diverge at the two extremes.
        for name in ("equal", "logicalnot", "plusminus", "lessequal", "greaterequal",
                     "greater", "less", "multiply", "divide", "minus"):
            glyph = font[name]
            width = font["plus"].width
            glyph.move((round((width - glyph.width) / 2), 0))
            glyph.width = width

        # Nonbreaking and numeric spacing used for grouped monetary amounts.
        for code, width in ((0x2007, font["zero.tnum"].width), (0x2009, 166), (0x202F, 166)):
            space = font.newGlyph(f"uni{code:04X}")
            space.unicodes = [code]
            space.width = width
        DecomposeTransformedComponentsFilter()(font)
        # Both diagonal strokes need the same positive winding in UFO space.
        for name in ("multiply", "multiply.tnum"):
            for contour in font[name].contours:
                area = AreaPen(font)
                contour.draw(area)
                if area.value < 0:
                    contour.points.reverse()

        # The rotated spokes now live in the asterisk outline.
        if not font["asterisk"].components:
            del font["asterisk.part"]
            font.glyphOrder = [name for name in font.glyphOrder if name != "asterisk.part"]
