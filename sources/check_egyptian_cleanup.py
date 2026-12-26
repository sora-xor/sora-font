"""Regression tests for Egyptian outline cleanup and weight interpolation."""

import unittest

from extensions import egyptian_cleanup as cleanup
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates, flagOverlapSimple
from fontTools.varLib.iup import iup_delta


def outline(flags, ends):
    glyph = Glyph()
    glyph.numberOfContours = len(ends)
    glyph.endPtsOfContours = ends
    glyph.flags = bytearray(flags)
    return glyph


def fixed(points):
    return [GlyphCoordinates(points) for _ in range(3)]


def area(glyph, points):
    glyph.coordinates = points
    pen = AreaPen()
    glyph.draw(pen, None)
    return pen.value


class GridTests(unittest.TestCase):
    def assert_unique(self, glyph, layers):
        for row in cleanup._proofs(layers):
            seen = set()
            start = 0
            for end in glyph.endPtsOfContours:
                flags = glyph.flags[start : end + 1]
                contour = row[start : end + 1]
                for _, a, b in cleanup._edges(flags, contour):
                    key = cleanup._key(a, b)
                    self.assertNotIn(key, seen)
                    seen.add(key)
                start = end + 1

    def test_curved_lens(self):
        # Distinct arcs return to the same pair of endpoints. The split
        # should preserve the exact area when controls lie on the grid.
        for flags, points in [
            ([1, 0, 1, 0], [(0, 0), (40, 24), (0, 48), (-40, 24)]),
            ([1, 0, 1], [(0, 0), (40, 24), (0, 48)]),
            ([0, 1, 0], [(40, 24), (0, 48), (-40, 24)]),
        ]:
            with self.subTest(flags=flags):
                glyph = outline(flags, [len(flags) - 1])
                original = area(glyph, GlyphCoordinates(points))
                self.assertAlmostEqual(cleanup._area(flags, points), original)
                layers, mask = cleanup.clean(glyph, fixed(points), None)
                self.assertIsNone(mask)
                self.assertAlmostEqual(area(glyph, layers[1]), original)
                self.assertEqual(glyph.numberOfContours, 1)
                self.assert_unique(glyph, layers)

    def test_sparse_indices(self):
        # A split in the first contour shifts indices in the next contour.
        glyph = outline([1, 0, 1, 0, 1, 1, 1, 1], [3, 7])
        glyph.flags[0] |= flagOverlapSimple
        shape = [(0, 0), (40, 24), (0, 48), (-40, 24), (100, 0), (140, 0), (140, 40), (100, 40)]
        layers = [GlyphCoordinates((x + dx, y) for x, y in shape) for dx in (-4, 0, 6)]
        result, mask = cleanup.clean(glyph, layers, {0, 4})
        self.assertTrue(glyph.flags[0] & flagOverlapSimple)
        self.assertEqual(glyph.endPtsOfContours, [4, 8])
        self.assertEqual(mask, set(range(6)))
        for index in (0, 2):
            values = [d if i in mask else None for i, d in enumerate(result[index] - result[1])]
            deltas = iup_delta(
                values + [None] * 4, list(result[1]) + [(0, 0)] * 4, glyph.endPtsOfContours
            )
            self.assertEqual(result[index], result[1] + GlyphCoordinates(deltas[:-4]))

    def test_remove_collapsed_outline(self):
        glyph = outline([1] * 6, [2, 5])
        points = [(0, 0), (0, 0), (0, 0), (20, 0), (20, 40), (80, 0)]
        layers, mask = cleanup.clean(glyph, fixed(points), {0, 3})
        self.assertEqual(mask, {0})
        self.assertEqual(glyph.numberOfContours, 1)
        self.assertEqual(glyph.endPtsOfContours, [2])
        self.assertEqual(list(layers[1]), points[3:])
        with self.assertRaisesRegex(ValueError, "No drawable contour"):
            cleanup.clean(outline([1, 1, 1], [2]), fixed(points[:3]), None)

    def test_shared_edge_after_rounding(self):
        glyph = outline([1] * 6, [2, 5])
        first = [(0, 0), (0, 48), (48, 0)]
        # The endpoints coincide only in the rounded 700 instance.
        layers = [GlyphCoordinates(first + [(x, 48), (x, 0), (x - 48, 0)]) for x in (-3, -2, 1)]
        self.assertEqual(cleanup._proofs(layers)[1][3:5], first[:2][::-1])
        result, _ = cleanup.clean(glyph, layers, None)
        self.assert_unique(glyph, result)
        self.assertEqual(list(result[1])[:3], first)
        for p, q in zip(result[1], layers[1]):
            self.assertLessEqual(max(abs(a - b) for a, b in zip(p, q)), 1)

    def test_winding_inversion(self):
        glyph = outline([1] * 3, [2])
        layers = [GlyphCoordinates([(0, 0), (12, 0), (6, y)]) for y in (6, 3, -1)]
        result, _ = cleanup.clean(glyph, layers, None)
        self.assertTrue(all(area(glyph, row) > 0 for row in result))
        self.assertEqual(layers[1], result[1])
        self.assert_unique(glyph, result)

    def test_pinching_counter(self):
        # A tight fold in U+13247 pinched halfway between the endpoint masters.
        flags = [1, 0, 0, 1, 1, 0, 1, 0, 0]
        rows = [
            [
                (393, 398),
                (396, 409),
                (402, 432),
                (406, 444),
                (404, 445),
                (401, 446),
                (401, 446),
                (401, 438),
                (395, 412),
            ],
            [
                (392, 397),
                (395, 408),
                (401, 431),
                (405, 443),
                (401, 440),
                (395, 436),
                (406, 445),
                (400, 437),
                (394, 411),
            ],
            [
                (391, 397),
                (394, 407),
                (400, 431),
                (404, 443),
                (398, 436),
                (390, 427),
                (411, 444),
                (399, 437),
                (393, 410),
            ],
        ]
        self.assertTrue(cleanup._unstable(flags, rows))
        glyph = outline(flags, [8])
        result, _ = cleanup.clean(glyph, [GlyphCoordinates(r) for r in rows], set(range(9)))
        self.assertFalse(cleanup._unstable(flags, [list(r) for r in result]))
        self.assertEqual(list(result[1]), rows[1])
        self.assert_unique(glyph, result)


if __name__ == "__main__":
    unittest.main()
