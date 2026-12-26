"""Verify the nine contour-count advisories against Sora's actual ink.

Count the closed contours after uniting overlapping strokes, independently of
the source outline format. Compare each static drawing with its corresponding
variable instance so a missing counter cannot pass on contour count alone.
"""

import argparse
from ctypes import string_at
from pathlib import Path

import freetype
import pathops
import uharfbuzz as hb
from PIL import Image, ImageChops, ImageStat

from check import ROOT, files, require
from check_multilingual_fontbakery import REVIEWED_CONTOURS
from metadata import variable_name


def outline(font, codepoint, expected, label):
    name = f"{label} U+{codepoint:04X}"
    glyph = font.get_nominal_glyph(codepoint)
    require(glyph, f"Missing glyph in {name}")
    path = pathops.Path()
    font.draw_glyph_with_pen(glyph, path.getPen())
    path.simplify()
    contours = list(path.contours)
    require(len(contours) == expected, f"Unexpected visible contours in {name}")
    require(path.area and all(c.area for c in contours), f"Collapsed contour in {name}")


def rendered(face, cp):
    face.load_char(cp, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_RENDER)
    glyph = face.glyph
    bitmap = glyph.bitmap
    require(bitmap.pitch > 0 and bitmap.pixel_mode == freetype.FT_PIXEL_MODE_GRAY, "Need a grayscale bitmap")
    data = string_at(bitmap._FT_Bitmap.buffer, bitmap.pitch * bitmap.rows)
    ink = Image.frombytes("L", (bitmap.width, bitmap.rows), data, "raw", "L", bitmap.pitch)
    return ink, glyph.bitmap_left, -glyph.bitmap_top


def ink_difference(reference, comparison, cp):
    # Align by the glyph origin, not the bounding box. Raster comparison
    # avoids unstable path intersections between nearly coincident curves.
    pair = [rendered(face, cp) for face in (reference, comparison)]
    left, top = min(x for _, x, _ in pair), min(y for _, _, y in pair)
    width = max(x + im.width for im, x, _ in pair) - left
    height = max(y + im.height for im, _, y in pair) - top
    aligned = []
    for ink, x, y in pair:
        frame = Image.new("L", (width, height))
        frame.paste(ink, (x - left, y - top))
        aligned.append(frame)
    return ImageStat.Stat(ImageChops.difference(*aligned)).sum[0] / ImageStat.Stat(pair[0][0]).sum[0]


def verify(fonts):
    variable_count = static_count = 0
    largest = 0
    for italic in (False, True):
        name = variable_name(italic)
        variable = hb.Font(hb.Face((fonts / "variable" / (name + ".ttf")).read_bytes()))
        reference = freetype.Face(str(fonts / "variable" / (name + ".ttf")))
        reference.set_pixel_sizes(0, 1000)
        for weight in range(100, 801):
            variable.set_variations({"wght": weight})
            for cp, expected in REVIEWED_CONTOURS.values():
                outline(variable, cp, expected, f"{name} {weight}")
                variable_count += 1
        for rel, slant, weight in files():
            if slant != italic or rel.parent.name not in ("otf", "ttf"):
                continue
            static = hb.Font(hb.Face((fonts / rel).read_bytes()))
            reference.set_var_design_coords((weight,))
            comparison = freetype.Face(str(fonts / rel))
            comparison.set_pixel_sizes(0, 1000)
            for cp, expected in REVIEWED_CONTOURS.values():
                outline(static, cp, expected, rel.name)
                difference = ink_difference(reference, comparison, cp)
                # CFF cubics and integer TrueType quadratics differ slightly,
                # especially in Thin. Compare the whole filled shape.
                require(difference < .02, f"{rel.name} U+{cp:04X} differs by {difference:.2%}")
                largest = max(largest, difference)
                static_count += 1
    print(f"{variable_count:,} variable outlines and {static_count} static comparisons passed. "
          f"Largest ink difference {largest:.3%}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    verify(parser.parse_args().fonts)
