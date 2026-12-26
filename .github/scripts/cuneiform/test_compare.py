"""Regression tests for the clean-rebuild comparison."""

import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from compare import LABELS, MANIFEST, compare


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.release, self.builds, self.report = (Path(temp.name) / n for n in ("release", "builds", "report"))
        self.release.mkdir()
        self.report.mkdir()
        self.full = self.release / "Sora-Cuneiform.zip"
        self.small = self.release / "Sora-Cuneiform-Variable.zip"
        self.fonts = {}
        for face in ("Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold"):
            for style in (face, (face + "Italic").replace("RegularItalic", "Italic")):
                for ext in ("otf", "ttf", "woff2"):
                    name = f"fonts/{ext}/Sora-{style}.{ext}"
                    self.fonts[name] = name.encode()
        self.variables = {}
        for stem in ("Sora", "Sora-Italic"):
            name = stem + "[wght].ttf"
            self.variables[name] = self.fonts["fonts/variable/" + name] = name.encode()
            self.fonts[f"fonts/woff2/{stem}[wght].woff2"] = stem.encode()
        self.write_zip(self.full, self.fonts)
        self.write_zip(self.small, self.variables)
        for label in LABELS:
            for name, data in self.fonts.items():
                path = self.builds / label / "out" / name.removeprefix("fonts/")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)

    @staticmethod
    def write_zip(path, entries):
        with ZipFile(path, "w") as archive:
            archive.writestr("README.md", "Sora")
            for name, data in entries.items():
                archive.writestr(name, data)

    def verify(self):
        compare(self.release, self.builds, self.report)

    def test_exact_reports_with_and_without_published_manifest(self):
        manifest = ""
        detail = "file\tbuilt_sha256\tpublished_sha256\tbytes\tidentical\n"
        summary = ("file\tbytes\trelease_sha256\tLinux-zip_sha256\tLinux-tar.gz_sha256\t"
                   "macOS-zip_sha256\tmacOS-tar.gz_sha256\tbyte_comparisons_passed\n")
        for name, data in sorted(self.fonts.items()):
            digest = sha256(data).hexdigest()
            manifest += f"{digest}  {name}\n"
            detail += f"{name}\t{digest}\t{digest}\t{len(data)}\tTrue\n"
            summary += f"{name}\t{len(data)}" + ("\t" + digest) * 5 + "\t4\n"
        with ZipFile(self.full, "a") as archive:
            archive.writestr("docs/fonts/Sora[wght].woff2", b"Sora")
        for supplied in (False, True):
            if supplied:
                (self.release / MANIFEST).write_bytes(manifest.encode())
            self.verify()
            self.assertEqual((self.report / MANIFEST).read_bytes(), manifest.encode())
            self.assertEqual((self.report / "font-comparison.tsv").read_bytes(), summary.encode())
            for label in LABELS:
                self.assertEqual((self.report / label / "comparison.tsv").read_bytes(), detail.encode())
                self.assertEqual((self.report / label / "built.sha256").read_bytes(), manifest.encode())

    def test_noncanonical_manifest(self):
        self.verify()
        manifest = (self.report / MANIFEST).read_bytes()
        for changed in (manifest[:-1], manifest + manifest, b"0" * 64 + manifest[64:]):
            (self.release / MANIFEST).write_bytes(changed)
            with self.assertRaisesRegex(ValueError, "fonts.sha256"):
                self.verify()

    def test_comparison_uses_bytes_even_if_hashes_match(self):
        label = "macOS-tar.gz"
        path = self.builds / label / "out/otf/Sora-Italic.otf"
        path.write_bytes(b"x" * path.stat().st_size)
        with patch("compare.sha256", return_value=sha256(b"constant")):
            with self.assertRaisesRegex(ValueError, label + "/fonts/otf/Sora-Italic.otf"):
                self.verify()
        self.assertFalse((self.report / "font-comparison.tsv").exists())

    def test_build_inventory(self):
        out = self.builds / "Linux-tar.gz/out"
        (out / "ttf/Sora-Regular.ttf").unlink()
        (out / "ttf/Sora-Other.ttf").touch()
        with self.assertRaisesRegex(ValueError, "Linux-tar.gz.*Sora-Regular.ttf.*Sora-Other.ttf"):
            self.verify()

    def test_zip_inventory(self):
        for path, entries in ((self.full, self.fonts), (self.small, self.variables)):
            name = next(iter(entries))
            self.write_zip(path, {k: v for k, v in entries.items() if k != name})
            with self.assertRaisesRegex(ValueError, "missing fonts"):
                self.verify()
            self.write_zip(path, {**entries, "extra.TTF": b"extra"})
            with self.assertRaisesRegex(ValueError, "extra.TTF"):
                self.verify()
            self.write_zip(path, entries)
            with ZipFile(path, "a") as archive, self.assertWarns(UserWarning):
                archive.writestr(name, entries[name])
            with self.assertRaisesRegex(ValueError, "duplicate fonts"):
                self.verify()
            self.write_zip(path, entries)

    def test_variable_zip_mismatch(self):
        self.write_zip(self.small, {**self.variables, "Sora-Italic[wght].ttf": b"wrong"})
        with self.assertRaisesRegex(ValueError, "Variable.zip.*Sora-Italic"):
            self.verify()

    def test_stale_webfont(self):
        self.write_zip(self.full, {**self.fonts, "docs/fonts/Sora[wght].woff2": b"wrong"})
        with self.assertRaisesRegex(ValueError, "docs/fonts/Sora"):
            self.verify()
