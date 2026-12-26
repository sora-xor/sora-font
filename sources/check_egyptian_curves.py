"""Exercise the Egyptian curve fitter, mirror winding, and sparse weight deltas."""

import unittest

from build_egyptian import instance, name_glyphs, original, reflected
from extensions.egyptian_curves import select_points, simplify
from extensions.egyptian_deltas import sparsify
from fontTools.agl import toUnicode
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates, flagOverlapSimple
from fontTools.varLib.iup import iup_delta


def outline(points):
    pen = TTGlyphPen(None)
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()
    return pen.glyph()


def signed_area(glyph):
    pen = AreaPen()
    glyph.draw(pen, None)
    return pen.value


class FittingTests(unittest.TestCase):
    def test_postscript(self):
        font = TTFont()
        font["post"] = newTable("post")
        names = [".notdef", "A", "u13000", "u13000.mirror", "u13000.half",
                 "u13000.mirror.third", "u13000.vs1.mirror.row"]
        font.setGlyphOrder(names)
        name_glyphs(font)
        ps = font["post"]
        self.assertEqual(ps.formatType, 2)
        result = [ps.mapping.get(name, name) for name in names]
        self.assertEqual(result, [".notdef", "A", "u13000", "u13000.m", "u13000.h",
                                  "u13000.T", "u13000.vs1.R"])
        self.assertTrue(all(toUnicode(name) == "𓀀" for name in result[2:]))

    def test_invalid_native_inputs(self):
        points = [(0, 0), (0, 30), (40, 0)]
        glyph = outline(points)
        masters = [points] * 3
        for invalid in (masters[:2], masters + [points], [points[:2], points, points]):
            with self.assertRaises(ValueError):
                select_points(glyph, invalid, 3.5)
        with self.assertRaises(ValueError):
            simplify(glyph, [0j, 30j])
        for tolerance in (0, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                select_points(glyph, masters, tolerance)
        for ends in ([], [-1, 2], [0, 0, 2], [1], [3]):
            glyph.endPtsOfContours = ends
            with self.assertRaises(ValueError):
                select_points(glyph, masters, 3.5)
            with self.assertRaises(ValueError):
                simplify(glyph, [0j, 30j, 40])

    def test_bar(self):
        # A nearly straight segment with a cluster of points at its end
        # must not be replaced by a curve that bows out in the middle.
        points = [(0, 0), (0, 22), (5, 23), (10, 22), (991, 23), (996, 22),
                  (1000, 22), (1000, 0), (995, -1), (990, 0), (3, 0)]
        glyph = outline(points)
        area = signed_area(glyph)
        result = simplify(glyph, [complex(*p) for p in points])
        self.assertLess(len(result), len(points))
        self.assertTrue(all(-5 <= z.imag <= 27 for z in result))
        self.assertAlmostEqual(signed_area(glyph) / area, 1, delta=.1)
        self.assertEqual(glyph.endPtsOfContours, [len(result) - 1])

    def test_mirror(self):
        drawing = original(0x13153)
        for variant in (drawing, reflected(drawing)):
            glyph, masters, width = variant
            self.assertEqual(width, drawing[2])
            glyph.coordinates = masters[1]
            self.assertAlmostEqual(signed_area(glyph), signed_area(drawing[0]))
        twice = reflected(reflected(drawing))
        self.assertEqual(twice[1], drawing[1])
        self.assertEqual(twice[0].flags, drawing[0].flags)

    def test_shared_points(self):
        points = [(0, i) for i in range(0, 801, 20)] + [(200, i) for i in range(800, -1, -20)]
        glyph = outline(points)
        masters = [GlyphCoordinates((x + (d if x else -d), y) for x, y in points)
                   for d in (-15, 0, 20)]
        new, touched = sparsify(glyph, masters)
        self.assertIsNotNone(touched)
        self.assertLess(len(touched), len(points) // 2)
        self.assertEqual(new, masters)
        glyph, _, changes = instance((glyph, masters, 400), False, 400, True, False)
        self.assertFalse(glyph.flags[0] & flagOverlapSimple)
        for change, index in zip(changes, (0, 2)):
            self.assertIn(None, change.coordinates)
            delta = iup_delta(change.coordinates, points + [(0, 0)] * 4, glyph.endPtsOfContours)
            self.assertEqual(masters[1] + GlyphCoordinates(delta[:-4]), masters[index])
        static, _, _ = instance((glyph, masters, 400), False, 700, False, False)
        self.assertEqual(static.coordinates[0], (-15, 0))

    def test_short_contour(self):
        points = [(0, 0), (0, 30), (40, 0)]
        glyph = outline(points)
        self.assertEqual(simplify(glyph, [complex(*p) for p in points]),
                         [complex(*p) for p in points])
        masters = [GlyphCoordinates(points)] * 3
        self.assertIsNone(sparsify(glyph, masters)[1])


if __name__ == "__main__":
    unittest.main()
