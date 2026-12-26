"""Verify the Text edition against its parent files, including native group layout."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from zipfile import ZipFile

import egyptian_subset
import ots
import uharfbuzz as hb
from check_egyptian import check_variants
from check_egyptian_freetype import LEGACY
from check_egyptian_package import shaped
from egyptian_subset import LIMIT, SIGNS, build, select, sequences
from fontTools.ttLib import TTFont
from package_egyptian_text import editions, text_files


class TextTests(TestCase):
    def test_selection(self):
        self.assertEqual(select("Sora 𓀀𓐰𓉐𓀀𓑠\n"), {0x13000, 0x13250, 0x13460})
        for text in ("Sora", "𓑀", "𓀀\U00013456", "𓀀\U000143FB"):
            with self.assertRaises(ValueError):
                select(text)

    def test_pages(self):
        covered = set()
        for label, signs in editions(True):
            self.assertFalse(covered & signs)
            self.assertTrue(all(f"{cp:X}".startswith(label) for cp in signs))
            covered.update(signs)
        self.assertEqual(covered, SIGNS)
        self.assertEqual(len(next(editions(False))[1]), 200)

    def test_ranges(self):
        with ZipFile(self.output / "Sora-Egyptian-Ranges.zip") as z:
            self.assertIsNone(z.testzip())
            for source, _ in text_files(self.source):
                a = hb.Font(hb.Face(source.read_bytes()))
                with TTFont(source, lazy=True) as full:
                    codes = set(full.getBestCmap())
                    variants = sequences(full, SIGNS)
                for label, signs in editions(True):
                    prefix = f"Sora Egyptian Ranges/{label}/"
                    self.assertEqual(select(z.read(prefix + "Signs.txt").decode()), signs)
                    name = dict(text_files(self.source, label))[source]
                    path = self.output / label / source.parent.name / name
                    with self.subTest(name=name):
                        data = path.read_bytes()
                        self.assertEqual(data, z.read(prefix + source.parent.name.title() + "/" + name))
                        self.assertLess(len(data), LIMIT)
                        ots.sanitize(str(path), check=True, capture_output=True)
                        with TTFont(path, lazy=True) as page:
                            self.assertEqual(set(page.getBestCmap()), (codes - SIGNS) | signs)
                            self.assertEqual(sequences(page, SIGNS),
                                             {(cp, v) for cp, v in variants if cp not in SIGNS or cp in signs})
                            self.assertEqual(page["post"].formatType, 2)
                            self.assertTrue(page["name"].getDebugName(1).endswith(" " + label))
                        b = hb.Font(hb.Face(data))
                        letters = "".join(map(chr, sorted(signs)))
                        texts = (letters, " ".join(c + "𓑀𓐰" + c for c in letters),
                                 " ".join(chr(cp) + chr(v) for cp, v in sorted(variants)
                                          if cp in signs or cp not in SIGNS))
                        for w in ((100, 400, 800) if a.face.axis_infos else (400,)):
                            for font in (a, b):
                                font.set_variations({"wght": w})
                            for direction in ("ltr", "rtl"):
                                for text in texts:
                                    self.assertEqual(shaped(a, text, direction), shaped(b, text, direction))

    def test_cli(self):
        font = next(text_files(self.source))[0]
        with TemporaryDirectory() as folder:
            path = Path(folder)
            text = path / "text.txt"
            output = path / "article.ttf"
            text.write_text("𓀀𓐰𓉐 𓒴", encoding="utf-8")
            with patch("sys.argv", ["egyptian_subset", str(font), str(text), "-o", str(output)]):
                egyptian_subset.main()
            with TTFont(output) as actual:
                self.assertEqual(SIGNS.intersection(actual.getBestCmap()), select(text.read_text()))
            with (
                patch.object(egyptian_subset, "LIMIT", 1),
                self.assertRaisesRegex(ValueError, "full font"),
            ):
                build(font, select(text.read_text()))

    def test_package(self):
        with ZipFile(self.output / "Sora-Egyptian-Text.zip") as z:
            self.assertIsNone(z.testzip())
            prefix = "Sora Egyptian Text/"
            signs = select(z.read(prefix + "Signs.txt").decode("utf-8"))
            self.assertEqual(len(signs), 200)
            self.assertTrue(set(LEGACY) <= signs)
            for source, name in text_files(self.source):
                with self.subTest(name=name):
                    dest = self.output / source.parent.name / name
                    data = dest.read_bytes()
                    self.assertEqual(data, z.read(prefix + source.parent.name.title() + "/" + name))
                    self.assertLess(len(data), LIMIT)
                    ots.sanitize(str(dest), check=True, capture_output=True)
                    with TTFont(source) as full, TTFont(dest) as small:
                        self.assertEqual(set(small.getBestCmap()), (set(full.getBestCmap()) - SIGNS) | signs)
                        self.assertEqual(sequences(small, SIGNS), sequences(full, SIGNS))
                        self.assertEqual(len(sequences(small, SIGNS)), 146)
                        self.assertEqual(small["post"].formatType, 2)
                        self.assertNotEqual(small["name"].getDebugName(6), full["name"].getDebugName(6))
                    a, b = (hb.Font(hb.Face(p)) for p in (source.read_bytes(), data))
                    check_variants(b)
                    for weight in ((100, 400, 800) if a.face.axis_infos else (400,)):
                        for font in (a, b):
                            font.set_variations({"wght": weight})
                        for direction in ("ltr", "rtl"):
                            for cp in sorted(signs):
                                text = chr(cp) + "𓑀𓐰𓉐 " + chr(cp) + "𓐱𓅓"
                                self.assertEqual(shaped(a, text, direction), shaped(b, text, direction),
                                                 (name, weight, direction, text))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    TextTests.source, TextTests.output = args.source, args.output
    main(argv=["check_egyptian_text"])
