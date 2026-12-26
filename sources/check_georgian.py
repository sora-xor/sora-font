"""Check modern Georgian, including mixed text and tabular lari amounts."""

import argparse
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen

from check_spacing import check_weight
from metadata import WEIGHTS

MKHEDRULI = "".join(map(chr, range(0x10D0, 0x10F1)))
MTAVRULI = "".join(map(chr, range(0x1C90, 0x1CB1)))
CHARACTERS = MKHEDRULI + MTAVRULI + "჻₾"
GEORGIAN = set(map(ord, CHARACTERS))
SAMPLES = ("ქართული ენა", "გამარჯობა, თბილისო!", "საქართველო".upper(), "ცა ჻ Sky", "Sora ქართული 125 ₾")
PAIRS = [a + b for alphabet in (MKHEDRULI, MTAVRULI) for a in alphabet for b in alphabet]


def shape(font, text, *, script="Geor", **features):
    buf = hb.Buffer()
    buf.add_str(text)
    if script:
        buf.script = script
    buf.direction, buf.language = "ltr", "ka"
    hb.shape(font, buf, features)
    return [(g.codepoint, p.x_advance) for g, p in zip(buf.glyph_infos, buf.glyph_positions)]


def check_georgian(font):
    if "geor" not in font.face.get_table_script_tags("GSUB"):
        raise ValueError("Missing Georgian script in GSUB")
    run = shape(font, CHARACTERS)
    boxes = {}
    line = font.get_font_extents("ltr")
    for char, (gid, advance) in zip(CHARACTERS, run, strict=True):
        box = font.get_glyph_extents(gid)
        if not gid or not box or box.width <= 0 or box.height >= 0 or advance <= 0:
            raise ValueError(f"Missing or blank Georgian {char} U+{ord(char):04X}")
        if box.y_bearing > line.ascender or box.y_bearing + box.height < line.descender:
            raise ValueError(f"Georgian {char} exceeds line metrics")
        boxes[char] = box
    if len({gid for gid, _ in run}) != len(CHARACTERS):
        raise ValueError("Expected distinct Mkhedruli and Mtavruli glyphs")

    # Compare round tops at the current weight, allowing optical overshoot.
    for char, latin in (("ი", "o"), ("Ი", "O")):
        reference = font.get_glyph_extents(font.get_nominal_glyph(ord(latin)))
        if abs(boxes[char].y_bearing - reference.y_bearing) > 40:
            raise ValueError(f"Georgian {char} does not align with Latin {latin}")

    # The long left stem of san should be vertical after removing the
    # font's declared slant. Allow for rounding during interpolation.
    stem = pathops.Path()
    font.draw_glyph_with_pen(font.get_nominal_glyph(ord("ს")), stem.getPen())
    skew = font.get_style_value(hb.StyleTag.SLANT_RATIO)
    points = [(x - skew * y, y) for x, y in stem.points]
    left = min(x for x, y in points)
    edge = [y for x, y in points if x <= left + 3]
    if max(edge) - min(edge) < 200:
        raise ValueError("Georgian ს does not follow the font's italic angle")

    figures = shape(font, "0123456789₾", tnum=True)
    lari = figures[-1][0]
    box = font.get_glyph_extents(lari)
    if (len({gid for gid, _ in figures if gid}) != 11 or {adv for _, adv in figures} != {676}
            or lari == run[-1][0] or not box or box.width <= 0 or box.height >= 0):
        raise ValueError("Expected a separate tabular lari aligned with Latin digits")
    # A price alone has no strong script. Mixed English text can assign
    # the same characters to a Latin run.
    for script in (None, "Latn"):
        if shape(font, "0123456789₾", script=script, tnum=True) != figures:
            raise ValueError(f"Inconsistent tabular lari in {script or 'default'} shaping")
    check_weight(font, SAMPLES, "Georgian")


def check_georgian_variation(font):
    # Check the ink itself so that a change in advance alone cannot pass.
    probe = hb.Font(font.face)
    glyphs = shape(probe, CHARACTERS) + shape(probe, "₾", tnum=True)
    areas = {}
    for weight in sorted([*WEIGHTS, 375, 625]):
        probe.set_variations({"wght": weight})
        for char, (gid, _) in zip(CHARACTERS + "₾", glyphs, strict=True):
            pen = AreaPen()
            probe.draw_glyph_with_pen(gid, pen)
            if abs(pen.value) <= areas.get(gid, 0):
                raise ValueError(f"Expected heavier Georgian {char} at weight {weight}")
            areas[gid] = abs(pen.value)


def expected_contours(char):
    letter = char.lower()
    return 3 if letter in "ზ჻" else 2 if letter in "ბგდთმნტფშჩძწჭხ" else 1


def check_stroke_ends(path, char):
    """Look for coincident caps before merging the strokes hides them."""
    lines = set()
    for verb, points in path:
        if verb == pathops.PathVerb.MOVE:
            start = previous = points[0]
            continue
        end = start if verb == pathops.PathVerb.CLOSE else points[-1]
        if verb in (pathops.PathVerb.LINE, pathops.PathVerb.CLOSE) and previous != end:
            edge = tuple(sorted((previous, end)))
            if edge in lines:
                raise ValueError(f"Coincident stroke ends in {char} at {edge}")
            lines.add(edge)
        previous = end


def check_contours(font, reference=None):
    # A closed counter disappearing or a detached stroke changes the number
    # of contours after union. Check both forms of the currency sign.
    glyphs = shape(font, CHARACTERS) + shape(font, "₾", tnum=True)
    if reference:
        expected_run = shape(reference, CHARACTERS) + shape(reference, "₾", tnum=True)
    for index, (char, (gid, advance)) in enumerate(zip(CHARACTERS + "₾", glyphs, strict=True)):
        path = pathops.Path()
        font.draw_glyph_with_pen(gid, path.getPen())
        if font.face.axis_infos:
            check_stroke_ends(path, char)
        path.simplify()
        expected = expected_contours(char)
        count = len(list(path.contours))
        if count != expected:
            raise ValueError(f"{char} has {count} contours, expected {expected}")
        if reference:
            # Glyph IDs change in the multilingual build. Compare the actual
            # drawing and advance at this weight, including the tabular form.
            ref_gid, ref_advance = expected_run[index]
            actual, original = RecordingPen(), RecordingPen()
            font.draw_glyph_with_pen(gid, actual)
            reference.draw_glyph_with_pen(ref_gid, original)
            if advance != ref_advance or actual.value != original.value:
                raise ValueError(f"Outline or advance differs from reference for {char}")


def check_file(path, reference=None):
    from check import load_font

    font = load_font(path)
    original = load_font(reference) if reference else None
    if original and font.face.axis_infos != original.face.axis_infos:
        raise ValueError(f"Incompatible reference {reference} for {path}")
    # The joins in ჩ and Დ are particularly sensitive at 640 and 725.
    for weight in [*WEIGHTS, 375, 625, 640, 725] if font.face.axis_infos else [None]:
        if weight:
            font.set_variations({"wght": weight})
            if original:
                original.set_variations({"wght": weight})
        try:
            check_georgian(font)
            check_contours(font, original)
            check_weight(font, PAIRS, "Georgian")
        except ValueError as error:
            raise ValueError(f"{path} at {weight}: {error}") from error
    if font.face.axis_infos:
        check_georgian_variation(font)


if __name__ == "__main__":
    from check import ROOT, files

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts", help="font file or build directory")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--reference", type=Path, help="compare drawings and advances with a compact Georgian build")
    args = parser.parse_args()
    paths = [args.fonts] if args.fonts.is_file() else [args.fonts / rel for rel, _, _ in files(args.variable_only)]
    for path in paths:
        reference = args.reference / path.parent.name / path.name if args.reference else None
        check_file(path, reference)
    print(f"Checked Georgian outlines, weights, lari and {len(PAIRS)} letter pairs in {len(paths)} fonts.")
