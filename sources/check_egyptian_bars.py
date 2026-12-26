"""Exercise scanline fitting and native FreeType poster rasterization."""

import unittest
from ctypes import byref, c_short, c_ubyte
from types import SimpleNamespace

import freetype as ft
from extensions.egyptian_bars import align
from extensions.egyptian_deltas import sparsify
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates


class BarTests(unittest.TestCase):
    def render(self, glyph, points):
        """Use the full native 4096 ppem grayscale raster, including every row."""
        scale = 4096 / 1000
        vectors = [ft.FT_Vector(round(x * scale * 64), round(y * scale * 64)) for x, y in points]
        n, count = len(points), len(glyph.endPtsOfContours)
        outline = ft.FT_Outline(count, n, (ft.FT_Vector * n)(*vectors),
                                (c_ubyte * n)(*glyph.flags),
                                (c_short * count)(*glyph.endPtsOfContours), 0)
        width, rows = 4096, 256
        pixels = (c_ubyte * (width * rows))()
        bitmap = ft.FT_Bitmap(rows, width, width, pixels, 256, ft.FT_PIXEL_MODE_GRAY)
        error = ft.FT_Outline_Get_Bitmap(ft.get_handle(), byref(outline), byref(bitmap))
        self.assertEqual(error, 0)
        self.assertIn(255, bytes(pixels))

    def test_level_ends_survive_sparse_interpolation(self):
        # A one-unit rise along a wide bar used to exhaust the raster pool.
        masters = []
        for rise in (0, 1, -1):
            left = [(10, y) for y in range(10, 40)]
            right = [(990, y + rise) for y in reversed(range(10, 40))]
            masters.append(GlyphCoordinates(left + right))
        glyph = SimpleNamespace(flags=bytearray([1] * 60), endPtsOfContours=[59])
        required = align(glyph, masters)
        self.assertEqual(required, {0, 29, 30, 59})
        actual, touched = sparsify(glyph, masters, required=required)
        self.assertIsNotNone(touched)
        self.assertTrue(required <= touched)
        for row in actual:
            self.assertEqual(row[0][1], row[59][1])
            self.assertEqual(row[29][1], row[30][1])
            self.render(glyph, row)

    def test_shared_vertex_at_seam(self):
        glyph = SimpleNamespace(flags=bytearray([1] * 5), endPtsOfContours=[4])
        masters = [GlyphCoordinates([(500, y), (985, 42), (985, 10), (15, 10), (15, 40)])
                   for y in (39, 40, 41)]
        align(glyph, masters)
        for row in masters:
            for i, j in ((4, 0), (0, 1)):
                self.assertNotEqual(abs(row[i][1] - row[j][1]), 1)
            self.render(glyph, row)

    def test_parallel_bars(self):
        glyph = SimpleNamespace(flags=bytearray([1] * 16), endPtsOfContours=[3, 7, 11, 15])
        points = []
        for x in (0, 245, 490, 735):
            points.extend([(x, 10), (x, 41), (x + 210, 42), (x + 210, 10)])
        masters = [GlyphCoordinates(points) for _ in range(3)]
        align(glyph, masters)
        self.render(glyph, masters[1])

    def test_closed_triangle(self):
        # Every edge is nearly horizontal. There is no natural seam.
        glyph = SimpleNamespace(flags=bytearray([1] * 3), endPtsOfContours=[2])
        masters = [GlyphCoordinates([(607, y), (130, 21), (732, 22)]) for y in (25, 24, 24)]
        align(glyph, masters)
        for row in masters:
            self.assertEqual(row[1][1], row[2][1])
            self.assertGreater(row[0][1], row[1][1])
            self.render(glyph, row)

    def test_short_strokes_at_intermediate_weight(self):
        glyph = SimpleNamespace(flags=bytearray([1] * 20), endPtsOfContours=[3, 7, 11, 15, 19])
        masters = []
        for level, tilt in ((30, 0), (38, 1), (45, 1)):
            row = []
            for x, span in zip((30, 200, 360, 490, 650), (109, 113, 59, 57, 165)):
                row.extend([(x, 5), (x, level), (x + span, level + (tilt if span < 120 else 0)),
                            (x + span, 5)])
            masters.append(GlyphCoordinates(row))
        required = align(glyph, masters)
        self.assertTrue({1, 2, 5, 6} <= required)
        for i in (1, 5):
            self.assertEqual(masters[0][i + 1][1] - masters[0][i][1], 1)
        thin, regular, _ = masters
        self.render(glyph, thin + (regular - thin) * (1 / 3))

    def test_optical_corrections(self):
        # U+13A23 has two parallel edges with the same default y. Their
        # inclinations must not cross as the weight approaches Regular.
        for mirrored in (False, True):
            glyph = SimpleNamespace(flags=bytearray([1] * 4), endPtsOfContours=[3])
            masters = []
            for a, b in ((301, 297), (302, 302), (303, 307)):
                points = [(10, 275), (10, a), (110, b), (110, 275)]
                masters.append(GlyphCoordinates(points[::-1] if mirrored else points))
            required = align(glyph, masters, codepoint=0x13A23)
            self.assertTrue({1, 2} <= required)
            for master, y in zip(masters, (299, 302, 305)):
                self.assertEqual((master[1][1], master[2][1]), (y, y))

    def test_explicit_variation_points(self):
        # Keep the shallow bowl in U+13810 even when no point moves.
        glyph = SimpleNamespace(flags=bytearray([1, 1, 0, 1]), endPtsOfContours=[3])
        masters = [GlyphCoordinates([(15, 500), (10, a), (65, b), (110, c)])
                   for a, b, c in ((538, 545, 539), (534, 537, 538), (531, 531, 536))]
        before = [list(m) for m in masters]
        required = align(glyph, masters, codepoint=0x13810)
        self.assertTrue({1, 2, 3} <= required)
        self.assertEqual([list(m) for m in masters], before)

    def test_short_parallel_rows_preserve_the_regular_drawing(self):
        glyph = SimpleNamespace(flags=bytearray([1] * 8), endPtsOfContours=[3, 7])
        masters = []
        for level, rise in ((34, 0), (38, 1), (42, -1)):
            row = []
            for x in (100, 300):
                row.extend([(x, 8), (x, level), (x + 100, level + rise), (x + 100, 8)])
            masters.append(GlyphCoordinates(row))
        original = list(masters[1])
        required = align(glyph, masters)
        self.assertEqual(list(masters[1]), original)
        self.assertTrue({1, 2, 5, 6} <= required)
        for master in masters:
            for index in (1, 5):
                self.assertEqual(master[index + 1][1] - master[index][1], 1)
        self.render(glyph, masters[0] + (masters[1] - masters[0]) * (1 / 30))

    def test_shallow_quadratic(self):
        for span, rise in ((400, 2), (994, 16)):
            glyph = SimpleNamespace(flags=bytearray([1, 1, 0, 1, 1]), endPtsOfContours=[4])
            points = [(0, 4), (0, 35), (span // 2, 35 + rise), (span, 35), (span, 4)]
            masters = [GlyphCoordinates(points) for _ in range(3)]
            required = align(glyph, masters)
            self.assertTrue({1, 2, 3} <= required)
            self.render(glyph, masters[1])

    def test_implicit_quadratic_join(self):
        glyph = SimpleNamespace(flags=bytearray([1, 1, 0, 0, 1, 1]), endPtsOfContours=[5])
        masters = [GlyphCoordinates([(0, 4), (0, 40), (94, y), (277, y + 1),
                                     (371, 41), (371, 4)]) for y in (40, 29, 19)]
        required = align(glyph, masters)
        self.assertTrue({1, 2, 3, 4} <= required)
        self.assertEqual(glyph.flags[2:4], bytearray([0, 0]))
        self.assertEqual(masters[0][2], (94, 36))
        self.render(glyph, masters[0])

    def test_almost_coincident_control(self):
        glyph = SimpleNamespace(flags=bytearray([1, 1, 0, 1, 1]), endPtsOfContours=[4])
        points = [(0, 4), (0, 40), (8, 42), (790, 41), (790, 4)]
        masters = [GlyphCoordinates(points) for _ in range(3)]
        align(glyph, masters)
        self.assertEqual(glyph.flags[2], 1)
        self.assertEqual(masters[1][2][1], masters[1][3][1])
        self.render(glyph, masters[1])

    def test_genuine_curve_unchanged(self):
        glyph = SimpleNamespace(flags=bytearray([1, 1, 0, 1, 1]), endPtsOfContours=[4])
        points = [(0, 4), (0, 20), (495, 54), (990, 20), (990, 4)]
        masters = [GlyphCoordinates(points) for _ in range(3)]
        align(glyph, masters)
        self.assertEqual(glyph.flags[2], 0)
        self.assertEqual(list(masters[1]), points)


if __name__ == "__main__":
    unittest.main()
