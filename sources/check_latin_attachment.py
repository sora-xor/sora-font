"""Test Latin top-mark attachment in compiled multilingual Sora faces."""

import argparse
from pathlib import Path

import pathops

from check import ROOT, files, glyph_positions, load_font, require


BASES = "BFMPVXbfpqvxÆæÞþŊŒœẞßð"
TOP_MARKS = "\u0300\u0301\u0302\u0303\u0304\u0306\u0307\u0308\u030a\u030b\u030c\u0312"


def _ink(font, glyph, pen, x):
    outline = pathops.Path()
    font.draw_glyph_with_pen(glyph.codepoint, outline.getPen())
    return outline.transform(translateX=x + pen.x_offset, translateY=pen.y_offset)


def check_latin_attachment(font, marks=TOP_MARKS):
    """A mark must stay over its own letter and clear the following ascender."""
    for char in BASES:
        for mark in marks:
            text = char + mark + "l"
            run = list(glyph_positions(font, text, language="en"))
            require(all(g.codepoint for g, _ in run), f"Missing glyph in {text!r}")
            if len(run) == 2:
                # A canonically composed pair has no separate combining glyph.
                require(run[0][0].codepoint != font.get_nominal_glyph(ord(char)),
                        f"Lost accent in {text!r}")
                continue
            require(len(run) == 3, f"Unexpected glyph count for {text!r}")
            (base, bp), (accent, ap), (following, fp) = run
            b = font.get_glyph_extents(base.codepoint)
            a = font.get_glyph_extents(accent.codepoint)
            f = font.get_glyph_extents(following.codepoint)
            left = bp.x_advance + ap.x_offset + a.x_bearing
            center = left + a.width / 2
            bottom = ap.y_offset + a.y_bearing + a.height
            start = bp.x_offset + b.x_bearing
            # Sloped accents can extend past the stem. The dot itself and
            # the acute must be centred inside the base's ink span.
            require(ap.x_advance == 0 and left < start + b.width and start < left + a.width,
                    f"Unattached accent in {text!r}")
            if mark in ("\u0307", "\u0301"):
                require(start < center < start + b.width, f"Misplaced accent in {text!r}")
            # Italic bounding boxes alone can overstate the overlap.
            for glyph, pen, ext, x in ((base, bp, b, 0), (following, fp, f, bp.x_advance)):
                if bottom > pen.y_offset + ext.y_bearing or left + a.width < x + pen.x_offset + ext.x_bearing:
                    continue
                first = _ink(font, accent, ap, bp.x_advance)
                second = _ink(font, glyph, pen, x)
                area = abs(pathops.op(first, second, pathops.PathOp.INTERSECTION).area)
                require(area < 0.1, f"Accent collision in {text!r}, area {area}")


def check_file(path, all_weights=False):
    font = load_font(path)
    weights = [None]
    if font.face.axis_infos:
        weights = range(100, 801) if all_weights else range(100, 801, 100)
    for weight in weights:
        if weight is not None:
            font.set_variations({"wght": weight})
        try:
            check_latin_attachment(font)
        except ValueError as error:
            raise ValueError(f"{path} at {weight}: {error}") from error
    print(f"Passed {path} at {len(weights)} weight(s)", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--all-weights", action="store_true")
    args = parser.parse_args()
    if args.fonts.is_file():
        check_file(args.fonts, args.all_weights)
    else:
        for rel, _, _ in files():
            check_file(args.fonts / rel, args.all_weights)
