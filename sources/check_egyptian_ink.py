"""Raster-test all Egyptian signs at the eight named weights of each variable TTF."""

import argparse
from itertools import combinations, pairwise
from math import ceil, floor
from pathlib import Path

import uharfbuzz as hb
from check_egyptian import MIRROR, SIGNS, shape

PPEM = 256
WEIGHTS = tuple(range(100, 801, 100))
# A pixel starting at least half covered and ending under one eighth covered
# has lost ink. Allow a little movement from rounding and optical corrections.
DARK = bytes(int(a >= 128) for a in range(256))
CLEAR = bytes(int(a < 32) for a in range(256))
MAX_LOSS = .02


def check_sign(fonts, cp, *, mirrored=False):
    """Compare coverage in a shared em coordinate system, including bearings."""
    if mirrored:
        glyphs = [(font, shape(font, chr(cp) + MIRROR)[0][0]) for font in fonts]
    else:
        glyphs = [(font, font.get_nominal_glyph(cp)) for font in fonts]
    if any(not gid for _, gid in glyphs):
        raise ValueError(f"Missing U+{cp:05X}")
    boxes = [font.get_glyph_extents(gid) for font, gid in glyphs]
    scale = fonts[0].face.upem / PPEM
    left = floor(min(b.x_bearing for b in boxes) / scale) - 1
    bottom = floor(min(b.y_bearing + b.height for b in boxes) / scale) - 1
    width = ceil(max(b.x_bearing + b.width for b in boxes) / scale) + 1 - left
    height = ceil(max(b.y_bearing for b in boxes) / scale) + 1 - bottom
    draw = hb.RasterDraw()
    draw.scale_factor = (scale, scale)
    extents = hb.RasterExtents(left, bottom, width, height, (width + 3) & ~3)
    masks = []
    for font, gid in glyphs:
        draw.extents = extents
        draw.draw_glyph(font, gid)
        pixels = draw.render().buffer
        # Keep one bit per byte. A bitwise intersection counts individual
        # disappearing strokes even when a different part grows much heavier.
        dark = int.from_bytes(pixels.translate(DARK), "little")
        clear = int.from_bytes(pixels.translate(CLEAR), "little")
        masks.append((dark, clear))
    counts = [dark.bit_count() for dark, _ in masks]
    if not counts[0] or any(a >= b for a, b in pairwise(counts)):
        raise ValueError(f"U+{cp:05X} fails stroke growth at {WEIGHTS}: {counts}")
    return max((masks[i][0] & masks[j][1]).bit_count() / counts[i]
               for i, j in combinations(range(len(masks)), 2))


def check_font(path):
    """Reject regional weight reversal between any two named weights."""
    face = hb.Face(path.read_bytes())
    if not any(axis.tag == "wght" for axis in face.axis_infos):
        raise ValueError(f"Expected a variable TrueType font: {path}")
    fonts = []
    for weight in WEIGHTS:
        font = hb.Font(face)
        font.set_variations({"wght": weight})
        fonts.append(font)
    for mirrored in (False, True):
        label = path.name + (" mirrored" if mirrored else "")
        results = [(check_sign(fonts, cp, mirrored=mirrored), cp) for cp in SIGNS]
        failures = [f"U+{cp:05X} ({lost:.2%})" for lost, cp in results if lost > MAX_LOSS]
        if failures:
            raise ValueError(f"{label} loses strokes in {len(failures)} signs: {', '.join(failures)}")
        loss, sign = max(results)
        print(f"Passed {label} ({len(SIGNS):,} signs, maximum loss {loss:.2%} at U+{sign:05X})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, nargs="+")
    for path in parser.parse_args().fonts:
        check_font(path)
