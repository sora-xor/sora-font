"""Exercise the SVG compositor on the Unicode §11.4 examples and packaged faces."""

import argparse
import unittest
from pathlib import Path
from xml.etree import ElementTree

from egyptian_typeset import (
    ANCHORS,
    CELL,
    END_CAPS,
    START_CAPS,
    WALL_END,
    WALL_START,
    Line,
    Typeface,
    cap,
    default_font,
    typeset,
)
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont


def bounds(part):
    pen = BoundsPen(None)
    part.outline.replay(TransformPen(pen, part.matrix))
    return pen.bounds


def svg_boxes(svg, skew=0):
    """Measure the final SVG independently of the layout tree."""
    boxes = []
    for path in ElementTree.fromstring(svg).findall("{*}path"):
        pen = BoundsPen(None)
        parse_path(path.attrib["d"], TransformPen(pen, (1, 0, skew, 1, 0, 0)))
        boxes.append(pen.bounds)
    return boxes


def area(svg):
    pen = AreaPen(None)
    for path in ElementTree.fromstring(svg).findall("{*}path"):
        parse_path(path.attrib["d"], pen)
    return pen.value


class LayoutChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.font = TTFont(cls.path)
        cls.addClassCleanup(cls.font.close)
        cls.face = Typeface(cls.font)

    def layout(self, text):
        return Line(text, self.face).sequence()

    def test_stack_keeps_logical_order(self):
        for rtl in (False, True):
            glyphs = svg_boxes(typeset("𓀀𓐰𓉐𓅓", self.font, rtl=rtl))
            figure, house, owl = glyphs
            self.assertLess(figure[3], house[1])
            if rtl:
                self.assertLess(owl[2], min(figure[0], house[0]))
            else:
                self.assertGreater(owl[0], max(figure[2], house[2]))
        rows = [bounds(p) for p in self.layout("𓈖𓐰𓈖𓐰𓈖").parts]
        self.assertEqual(len(rows), 3)
        self.assertTrue(rows[0][3] < rows[1][1] < rows[1][3] < rows[2][1])

    def test_dense_rotated_and_mirrored_damage(self):
        # A long run with selectors and two marks per base can switch to
        # fallback fonts on macOS. The outline exporter must keep all nine.
        row = "𓐱".join(["𓂑︀𓑀𓑇"] * 3)
        text = "𓐰".join([row] * 3)
        for rtl in (False, True):
            # Undo the final shear before measuring the quarters.
            parts = svg_boxes(typeset(text, self.font, rtl=rtl), self.face.skew)
            self.assertEqual(len(parts), 18)
            for (x0, y0, x1, y1), hatch in zip(parts[::2], parts[1::2]):
                mid = (x0 + x1) / 2
                expected = (mid if rtl else x0, y0, x1 if rtl else mid, (y0 + y1) / 2)
                for actual, target in zip(hatch, expected):
                    self.assertAlmostEqual(actual, target, places=3)

    def test_joins_and_precedence(self):
        a, b, c, d = [bounds(p) for p in self.layout("𓇓𓐱𓆤𓐰𓏏𓐱𓏏").parts]
        self.assertLess(a[2], b[0])
        self.assertLess(c[2], d[0])
        self.assertLess(max(a[3], b[3]), min(c[1], d[1]))
        a, b = [bounds(p) for p in self.layout("𓂝𓐶𓎛").parts]
        for i in (0, 1):
            self.assertAlmostEqual(a[i]+a[i+2], b[i]+b[i+2])
        for text, count in (
            ("𓆑𓐰𓈖𓐰𓄓𓐳𓀀", 4), ("𓅊𓐴𓐷𓈌𓐰𓈌𓐸", 3),
            ("𓐝𓐰𓏶𓐱𓐷𓁷𓐱𓐷𓂋𓐰𓏏𓐸𓐰𓈉𓐸", 6),
            ("𓆓𓐳𓆓𓐶𓌉", 3), ("𓉗𓐶𓐷𓏏𓐰𓉻𓐸", 3),
        ):
            self.assertEqual(len(self.layout(text).parts), count)

    def test_insertions(self):
        for text in ("𓄂𓐲𓏏", "𓆓𓐳𓀀", "𓂇𓐴𓏏", "𓅜𓐵𓏏", "𓈙𓐹𓊃", "𓂓𓐺𓐍", "𓂘𓐻𓎛"):
            with self.subTest(text=text):
                box = self.layout(text)
                outer, inner = map(bounds, box.parts)
                for i, anchor in enumerate(ANCHORS[ord(text[1])]):
                    self.assertLess(outer[i], inner[i])
                    self.assertGreater(outer[i+2], inner[i+2])
                    center = (inner[i] + inner[i+2] - 2*outer[i]) / (2*(outer[i+2] - outer[i]))
                    self.assertLess(abs(center - anchor), .5)

    def test_damage_and_continuous_loss(self):
        self.assertEqual(self.layout("𓑁").width, 2 * self.layout("𓑂").width)
        for cp in range(0x13443, 0x13447):
            c = chr(cp)
            lost = self.layout(c)
            self.assertTrue(lost.parts[0].shaded)
            self.assertGreater(self.layout(c+c).width, 2*lost.width)
            self.assertEqual(self.layout((c+"\ufe00")*2).width, 2*lost.width)
            self.assertEqual(self.layout(c+"\ufe00𓐰"+c+"\ufe00").height, CELL)
        for mask in range(1, 16):
            damage = self.layout("𓋹" + chr(0x13446 + mask))
            bits = [1 << (2*round(bounds(p)[0]*2/damage.width) +
                          round(bounds(p)[1]*2/damage.height))
                    for p in damage.parts if p.shaded]
            self.assertEqual(sum(bits), mask)

    def test_continuous_loss_across_compound_groups(self):
        for cp in range(0x13443, 0x13447):
            lost = chr(cp) + "\ufe00"
            column = lost + "𓐰" + lost
            row = lost + "𓐱" + lost
            for text in (column * 2, "𓐷" + column + "𓐸𓐱𓐷" + column + "𓐸", row + "𓐰" + row):
                with self.subTest(text=text):
                    box = self.layout(text)
                    self.assertEqual(len(box.parts), 4)
                    # Rectangles in a continuous 2×2 loss tile the whole group.
                    left, right = (0, box.width / 2), (box.width / 2, box.width)
                    top, bottom = (0, box.height / 2), (box.height / 2, box.height)
                    quadrants = sorted((l, t, r, b) for l, r in (left, right) for t, b in (top, bottom))
                    for actual, expected in zip(sorted(map(bounds, box.parts)), quadrants):
                        for a, e in zip(actual, expected):
                            self.assertAlmostEqual(a, e)

        # Compare the final SVG coordinates after direction and italic skew.
        text = "𓑃\ufe00𓐰𓑃\ufe00" * 2
        for rtl in (False, True):
            a, b, c, d = svg_boxes(typeset(text, self.font, rtl=rtl))
            self.assertAlmostEqual(a[3], b[1])
            self.assertAlmostEqual(c[3], d[1])
            self.assertEqual(a[0] > c[0], rtl)
            self.assertAlmostEqual(abs(a[0] - c[0]), CELL / 2, places=3)

    def test_ordinary_spacing_at_mixed_group_edges(self):
        ordinary = "𓑃"
        expanded = ordinary + "\ufe00"
        row = "𓐷" + expanded + "𓐱" + ordinary + "𓐸"
        for reflected in (False, True):
            group = row + ("𓑀" if reflected else "")
            parts = self.layout(ordinary + group + ordinary).parts
            a, b, c, d = sorted(map(bounds, parts))
            self.assertEqual((b[0] - a[2], d[0] - c[2]), (120, 0) if reflected else (0, 120))
        column = "𓐷" + ordinary + "𓐰" + expanded + "𓐸"
        a, b, c, d = map(bounds, self.layout(ordinary + "𓐰" + column + "𓐰" + ordinary).parts)
        self.assertGreater(b[1], a[3])
        self.assertAlmostEqual(c[3], d[1])
        # A mixed column still needs a gap on either side of its ordinary row.
        a, b, c, d = map(bounds, self.layout(ordinary + column + ordinary).parts)
        self.assertEqual((b[0] - a[2], d[0] - c[2]), (120, 120))
        # An interior expanded loss must not erase either ordinary outer gap.
        row = f"{ordinary}𓐱{expanded}𓐱{ordinary}"
        a, b, _, c, d = map(bounds, self.layout(ordinary + row + ordinary).parts)
        self.assertEqual((b[0] - a[2], d[0] - c[2]), (120, 120))

    def test_caps_and_open_enclosures(self):
        weights = (100, 400, 700, 800) if "fvar" in self.font else (None,)
        for weight in weights:
            face = Typeface(self.font, weight)
            for cp in START_CAPS | END_CAPS | WALL_START | WALL_END:
                with self.subTest(cp=hex(cp), weight=weight):
                    box = face.glyph(cp).fit(float("inf"), CELL)
                    _, rails = cap(box, cp in START_CAPS | WALL_START)
                    self.assertLess(rails[3], CELL/4)
                    self.assertGreater(rails[4], 3*CELL/4)
            for text in ("𓍹𓐼𓋹𓅓𓇳𓐽𓍺", "𓊈𓐾𓋹𓅓𓇳𓐿𓊉", "𓊆𓐾𓋹𓅓𓇳𓐿𓊇", "𓐼𓋹𓐽", "𓍹𓐼𓇳𓐽"):
                tree = Line(text, face).sequence()
                self.assertGreaterEqual(len(tree.parts), 5)
                self.assertEqual(tree.height, CELL)
        self.assertEqual(len(self.layout("𓍹𓋹𓍺").parts), 3)

    def test_variant_outlines_and_reflection(self):
        rotations = [(c, v) for (c, v) in self.face.variants
                     if 0x13000 <= c <= 0x143FA and not 0x13443 <= c <= 0x13446]
        self.assertEqual(len(rotations), 142)
        for cp, vs in rotations:
            self.assertGreater(self.layout(chr(cp)+chr(vs)).width, 0)
        rotated = "𓂑\ufe00"
        base = area(typeset(rotated, self.font))
        self.assertNotEqual(base, 0)
        for mirror in (False, True):
            for rtl in (False, True):
                variant = typeset(rotated + ("𓑀" if mirror else ""), self.font, rtl=rtl)
                self.assertAlmostEqual(area(variant) / base, -1 if mirror != rtl else 1, places=4)

    def test_critical_marks_and_lines(self):
        text = "𓆣[𓂋𓐰𓏏𓐱[𓏥𓐷𓎟𓐰𓏏𓐸]\n⸢𓅓⸣ ⟨𓋹⟩ ⟦𓂋⟧ {𓇳}"
        svg = typeset(text, self.font)
        self.assertEqual(ElementTree.fromstring(svg).findtext("{*}title"), text)
        self.assertEqual(len(svg_boxes(svg)), 21)
        self.assertNotIn("<text", svg)
        self.assertNotIn("href=", svg)

    def test_bad_inputs(self):
        for text in ("", "𓑀", "𓀀𓐲", "𓀀𓐱𓐱𓂋", "𓂋𓐰", "𓐾𓀀𓐽", "𓐼𓐽",
                     "𓐷𓂋", "𓇳𓐸", "𓋹\x0b𓀀", "𓅓\ufe0f", "𓐷" * 33 + "𓂋" + "𓐸" * 33, "A"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                typeset(text, self.font)
        with self.assertRaises(ValueError):
            typeset("𓋹", self.font, weight=900)
        with self.assertRaises(ValueError):
            typeset("𓋹", self.font, size=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", nargs="*", type=Path)
    ok = True
    for path in parser.parse_args().fonts or [default_font(False), default_font(True)]:
        print(path, flush=True)
        LayoutChecks.path = path
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(LayoutChecks)
        ok &= unittest.TextTestRunner().run(suite).wasSuccessful()
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
