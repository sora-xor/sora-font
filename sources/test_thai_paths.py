"""Compare Thai descenders across static outline backends."""

import unittest

from check_thai import baseline_paths


class ThaiPathTest(unittest.TestCase):
    def test_light_ru_baseline_split(self):
        # U+0E24 in Sora Light crosses the baseline on the right stem.
        for start, end in ((-198, 306), (306, -198)):
            line = [("moveTo", ((468, start),)), ("lineTo", ((468, end),))]
            split = [line[0], ("lineTo", ((468, 0),)), line[1]]
            self.assertEqual(baseline_paths(split), line)
            self.assertEqual(baseline_paths(line), line)

    def test_preserve_real_segments(self):
        for mid, end in (((469, 0), (468, 306)), ((468, 0), (469, 306)),
                         ((468, 0), (468, -10)), ((468, 1), (468, 306))):
            line = [("moveTo", ((468, -198),)), ("lineTo", (mid,)), ("lineTo", (end,))]
            self.assertEqual(baseline_paths(line), line)

    def test_preserve_curves_and_contour_boundaries(self):
        commands = [("moveTo", ((468, -198),)), ("qCurveTo", ((470, -40), (468, 0))),
                    ("lineTo", ((468, 306),)), ("closePath", ()),
                    ("moveTo", ((468, 0),)), ("lineTo", ((468, -198),))]
        self.assertEqual(baseline_paths(commands), commands)


if __name__ == "__main__":
    unittest.main()
