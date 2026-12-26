"""Verify grayscale coverage and poster exports independently of native FreeType QA."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

import egyptian_raster as raster
import freetype as ft
from check_egyptian_freetype import LEGACY
from PIL import Image


class RasterTests(TestCase):
    def setUp(self):
        self.face = ft.Face(str(self.path))
        self.face.set_pixel_sizes(0, 256)

    def test_clipping(self):
        """A tiled outline must retain the bearings, ink and original coordinates."""
        for cp in LEGACY:
            gid = self.face.get_char_index(cp)
            native = raster.rasterize(self.face, gid)
            self.face.load_glyph(gid, ft.FT_LOAD_NO_HINTING)
            outline = self.face.glyph.outline
            points = outline.points
            strips = raster._strips(outline)
            self.assertEqual(points, outline.points)
            self.assertEqual(native[:4], strips[:4])
            self.assertEqual(len(native.pixels), len(strips.pixels))
            error = sum(abs(a - b) for a, b in zip(native.pixels, strips.pixels))
            self.assertLess(error, .001 * sum(native.pixels), f"U+{cp:X}")

    def test_errors(self):
        with self.assertRaises(ValueError):
            raster.rasterize(self.face, 0)
        gid = self.face.get_char_index(0x134B4)
        with patch.object(ft.GlyphSlot, "render", side_effect=ft.FT_Exception(0x162)):
            self.assertTrue(any(raster.rasterize(self.face, gid).pixels))
        with (
            patch.object(ft.GlyphSlot, "render", side_effect=ft.FT_Exception(0x40)),
            self.assertRaises(ft.FT_Exception),
        ):
            raster.rasterize(self.face, gid)

    def test_poster_sizes(self):
        weights = (100, 400, 800) if self.face.has_multiple_masters else (None,)
        for size in (768, 1024, 2048, 4096):
            self.face.set_pixel_sizes(0, size)
            for weight in weights:
                if weight is not None:
                    self.face.set_var_design_coords((weight,))
                for cp in LEGACY:
                    mask = raster.rasterize(self.face, self.face.get_char_index(cp))
                    self.assertEqual(len(mask.pixels), mask.width * mask.height)
                    self.assertTrue(any(mask.pixels), f"U+{cp:X} at {size}, weight {weight}")

    def test_export(self):
        if not self.face.has_multiple_masters:
            self.skipTest("The CLI uses variable faces")
        with TemporaryDirectory() as folder:
            output = Path(folder) / "sign.png"
            with patch("egyptian_typeset.default_font", return_value=self.path), patch(
                    "sys.argv", ["egyptian_raster.py", "𓒴", "-o", str(output)]):
                raster.main()
                with Image.open(output) as image:
                    self.assertEqual(image.mode, "LA")
                    self.assertEqual(image.getchannel("A").getextrema(), (0, 255))
                empty = raster.Mask(0, 0, 1, 1, bytes(1))
                with (
                    patch.object(raster, "rasterize", return_value=empty),
                    patch("sys.stderr"),
                    self.assertRaises(SystemExit),
                ):
                    raster.main()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, nargs="+")
    for path in parser.parse_args().fonts:
        RasterTests.path = path
        print(path, "FreeType", ".".join(map(str, ft.version())), flush=True)
        if not main(argv=["check_egyptian_raster"], exit=False).result.wasSuccessful():
            raise SystemExit(1)
