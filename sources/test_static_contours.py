"""Regression tests for whole-unit rounding in static TrueType outlines."""

import unittest

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates, flagOverlapSimple

from extensions.static_contours import clean_joins, merge_overlaps


def glyph(points):
    outline = Glyph()
    outline.numberOfContours = 1
    outline.coordinates = GlyphCoordinates(pt for pt, _ in points)
    outline.flags = bytearray(flag for _, flag in points)
    outline.flags[0] |= flagOverlapSimple
    outline.endPtsOfContours = [len(points) - 1]
    return outline


class RoundedJoins(unittest.TestCase):
    # Light Italic ss_ttabeng.noflag rounded to a one-unit out-and-back.
    spur = [((179, 546), 1), ((180, 546), 0), ((180, 546), 1),
            ((179, 546), 0), ((179, 546), 1)]
    rest = [((139, 545), 0), ((101, 545), 1), ((140, 519), 0)]

    def test_retraced_quadratics_and_wraparound(self):
        points = self.spur + self.rest
        for offset in range(len(points)):
            with self.subTest(offset=offset):
                g = glyph(points[offset:] + points[:offset])
                clean_joins(g)
                self.assertEqual(g.endPtsOfContours, [3])
                self.assertCountEqual(g.coordinates, [pt for pt, _ in self.rest + self.spur[:1]])
                self.assertTrue(g.flags[0] & flagOverlapSimple)
                self.assertEqual(sum(flag & 1 for flag in g.flags), 2)

    def test_preserve_real_curves(self):
        for index in (1, 3):
            points = self.spur + self.rest
            points[index] = ((180, 547), 0)
            g = glyph(points)
            clean_joins(g)
            self.assertEqual(list(g.coordinates), [pt for pt, _ in points])

    def test_control_at_start_does_not_mask_curvature(self):
        points = [self.spur[0], ((179, 546), 0), self.spur[2],
                  ((180, 547), 0), self.spur[4]] + self.rest
        g = glyph(points)
        clean_joins(g)
        self.assertEqual(len(g.coordinates), len(points))


def boxes(*rects):
    pen = TTGlyphPen(None)
    for left, bottom, right, top in rects:
        pen.moveTo((left, bottom))
        for point in ((left, top), (right, top), (right, bottom)):
            pen.lineTo(point)
        pen.closePath()
    return pen.glyph()


class MergedStrokes(unittest.TestCase):
    def test_crossing_strokes_become_one_silhouette(self):
        merged = merge_overlaps(boxes((0, 40, 100, 60), (40, 0, 60, 100)))
        self.assertEqual(merged.numberOfContours, 1)
        self.assertEqual(len(merged.coordinates), 12)
        self.assertEqual((merged.xMin, merged.yMin, merged.xMax, merged.yMax), (0, 0, 100, 100))

    def test_separate_parts_stay_separate(self):
        self.assertEqual(merge_overlaps(boxes((0, 0, 10, 10), (20, 0, 30, 10))).numberOfContours, 2)

    def test_counter_between_strokes_survives(self):
        frame = boxes((0, 0, 100, 20), (0, 80, 100, 100), (0, 0, 20, 100), (80, 0, 100, 100))
        self.assertEqual(merge_overlaps(frame).numberOfContours, 2)

    def test_blank_glyph_is_untouched(self):
        blank = Glyph()
        blank.numberOfContours = 0
        self.assertIs(merge_overlaps(blank), blank)


if __name__ == "__main__":
    unittest.main()
