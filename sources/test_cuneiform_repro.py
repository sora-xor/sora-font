"""Small regression cases for platform-dependent cuneiform build choices."""

import unittest

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple
from ufoLib2 import Font

from extensions.cuneiform import _compound, _draw, _ENDPOINT_CLEARANCES, _read
from extensions.static_order import _clean_dje, _order_paths, OrderCFFContours


def draw_paths(pen, paths):
    for path in paths:
        pen.moveTo(path[0])
        for point in path[1:]:
            pen.lineTo(point)
        pen.closePath()


def truetype(paths):
    pen = TTGlyphPen(None)
    draw_paths(pen, paths)
    glyph = pen.glyph()
    glyph.flags[0] |= flagOverlapSimple
    return glyph


class BuildTests(unittest.TestCase):
    marks = [[(200, 210), (300, 210), (200, 310)],
             [(0, 20), (20, 20), (20, 40), (0, 40)]]

    def test_endpoint_clearances(self):
        for edge, offset in _ENDPOINT_CLEARANCES:
            along = (offset * edge.conjugate()).real
            self.assertIn(along, (0, edge.real**2 + edge.imag**2))

        # Both ends of an edge, including a repeated component in U+12042.
        coordinates = dict(_read("cuneiform.txt"))
        for cp, master, italic, expected in [
            (0x12238, 0, False, (1109, 731)), (0x12238, 0, True, (1167, 731)),
            (0x12324, 2, True, (1209, 204)), (0x12042, 0, False, (353, 15)),
        ]:
            with self.subTest(cp=hex(cp), italic=italic):
                font = Font()
                _draw(font, cp, _compound(coordinates[cp])[master], master, italic)
                glyph = font[f"u{cp:05X}"]
                self.assertIn(expected, {(p.x, p.y) for contour in glyph for p in contour})

    def test_ttf_path_order(self):
        a, b = truetype(self.marks), truetype(self.marks[::-1])
        for glyph in (a, b):
            _order_paths(glyph)
            self.assertEqual(glyph.endPtsOfContours, [3, 6])
            self.assertEqual([i for i, flag in enumerate(glyph.flags) if flag & flagOverlapSimple], [0])
        self.assertEqual(a.coordinates, b.coordinates)
        self.assertEqual(a.flags, b.flags)

    def test_cff_path_order(self):
        order = OrderCFFContours()
        for cp in (0x12550, 0x25CC):
            glyph = Font().newGlyph(f"u{cp:05X}")
            glyph.unicodes = [cp]
            draw_paths(glyph.getPen(), self.marks)
            self.assertTrue(order.filter(glyph))
            self.assertFalse(order.filter(glyph))
            self.assertEqual([len(c) for c in glyph], [4, 3])

    def test_only_redundant_baseline_point_removed(self):
        for x, ends in [(535, [3, 6]), (536, [4, 7])]:
            glyph = truetype([[(535, 310), (x, 0), (535, -20), (550, -25), (550, 310)],
                              [(720, 0), (750, 30), (750, 0)]])
            _clean_dje(glyph)
            self.assertEqual(glyph.endPtsOfContours, ends)
            self.assertEqual(len(glyph.flags), len(glyph.coordinates))
            self.assertEqual(len(glyph.flags), ends[-1] + 1)


if __name__ == "__main__":
    unittest.main()
