"""Check that adapted scripts have finished outlines in every static font.

The ten adapted scripts and their tabular figures use overlapping strokes in
the variable fonts. Each static glyph must be the plain silhouette of the
variable drawing at the same weight. Two tests cover this.

1. Uniting the parts of a static glyph must not remove any covered area.
2. Drawn large without hinting, it must fill the same pixels as the variable
   glyph. The raster test is independent of the library that merges outlines.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
import json
from pathlib import Path

import freetype
import pathops
from PIL import Image, ImageChops
from fontTools.ttLib import TTFont

from build_coverage import KIT
from check import files, require
from extensions.script_sources import SCRIPTS
from metadata import variable_name

# One pixel is eight units at this size. Rounding to whole units moves an edge
# by an eighth of a pixel, far below the change of 60% that counts as lost or
# added ink. FreeType oversamples variable glyphs, so larger sizes are slow.
SIZE = 125
CHANGED = 153
# Unmerged outlines hide thousands of square units in a typical letter.
HIDDEN = 60
LOAD = freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_RENDER


def outline(glyphs, name):
    path = pathops.Path()
    glyphs[name].draw(path.getPen(glyphSet=glyphs))
    return path


def signed_area(path):
    return abs(sum(c.area * (1 if c.clockwise else -1) for c in path.contours))


def hidden_area(path):
    covered = pathops.Path(path)
    covered.simplify(fix_winding=True)
    return abs(signed_area(path) - signed_area(covered))


def adapted(font):
    prefixes = tuple(tag + "." for tag in SCRIPTS)
    order = font.getGlyphOrder()
    first = next(i for i, name in enumerate(order) if name.startswith(prefixes))
    # Tabular figures for these scripts follow the merged glyphs.
    return [name for name in order[first:] if name.startswith(prefixes) or name.endswith(".tnum")]


def face(path):
    result = freetype.Face(BytesIO(path.read_bytes()))
    result.set_pixel_sizes(0, SIZE)
    return result


def picture(face, gid):
    face.load_glyph(gid, LOAD)
    slot = face.glyph
    bitmap = slot.bitmap
    if not bitmap.width:
        return None, (0, 0, 0, 0)
    image = Image.frombytes("L", (bitmap.width, bitmap.rows), bytes(bitmap.buffer), "raw", "L", bitmap.pitch)
    left, top = slot.bitmap_left, -slot.bitmap_top
    return image, (left, top, left + bitmap.width, top + bitmap.rows)


def changed_pixels(a, b):
    (first, p), (second, q) = a, b
    if first is None or second is None:
        return 0 if first is second else 10 ** 6
    left, top = min(p[0], q[0]), min(p[1], q[1])
    size = max(p[2], q[2]) - left, max(p[3], q[3]) - top
    layers = []
    for image, box in (a, b):
        layer = Image.new("L", size)
        layer.paste(image, (box[0] - left, box[1] - top))
        layers.append(layer)
    return sum(ImageChops.difference(*layers).histogram()[CHANGED:])


def check_font(fonts, rel, italic, weight):
    master = fonts / "variable" / (variable_name(italic) + ".ttf")
    with TTFont(fonts / rel, lazy=True) as font, TTFont(master, lazy=True) as variable:
        names = adapted(font)
        require(names == adapted(variable), f"Different adapted glyphs in {rel}")
        glyphs, moving = font.getGlyphSet(), variable.getGlyphSet(location={"wght": weight})
        static, reference = face(fonts / rel), face(master)
        reference.set_var_design_coords([weight])
        problems = []
        most = 0
        for name in names:
            require(abs(glyphs[name].width - moving[name].width) <= 1, f"{rel} {name} changed width")
            hidden = hidden_area(outline(glyphs, name))
            if hidden > HIDDEN:
                problems.append(f"{name} hides {hidden:.0f} square units")
            pixels = changed_pixels(picture(static, font.getGlyphID(name)),
                                    picture(reference, variable.getGlyphID(name)))
            most = max(most, pixels)
            if pixels:
                problems.append(f"{name} has {pixels} changed pixels")
        require(not problems, f"{rel} has {len(problems)} outline problems. " + ". ".join(problems[:12]))
    return dict(file=rel.as_posix(), glyphs=len(names), changed_pixels=most)


def check_web(fonts, rel):
    """A web font must hold exactly the points of the TrueType checked above."""
    source = Path("ttf") / rel.with_suffix(".ttf").name
    with TTFont(fonts / rel, lazy=True) as web, TTFont(fonts / source, lazy=True) as font:
        names = adapted(font)
        require(names == adapted(web), f"Different adapted glyphs in {rel}")
        for name in names:
            a, b = (tt["glyf"][name] for tt in (web, font))
            require(a.numberOfContours == b.numberOfContours, f"{rel} {name} changed contours")
            if a.numberOfContours > 0:
                require(a.coordinates == b.coordinates and a.endPtsOfContours == b.endPtsOfContours
                        and all(x & 1 == y & 1 for x, y in zip(a.flags, b.flags, strict=True)),
                        f"{rel} {name} differs from {source}")
            require(web["hmtx"][name][0] == font["hmtx"][name][0], f"{rel} {name} changed width")
    return dict(file=rel.as_posix(), glyphs=len(names), same_points_as=source.as_posix())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=KIT / "fonts")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    static = [(rel, italic, weight) for rel, italic, weight in files() if "[wght]" not in rel.name]
    require(len(static) == 48, "Expected 16 static fonts in three formats")
    with ProcessPoolExecutor(args.jobs) as pool:
        jobs = [pool.submit(check_web, args.fonts, row[0]) if row[0].suffix == ".woff2"
                else pool.submit(check_font, args.fonts, *row) for row in static]
        rows = [job.result() for job in jobs]
    for row in rows:
        print(f"{row['file']} passed for {row['glyphs']} glyphs.")
    if args.report:
        args.report.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
