"""Check Amharic text, Ethiopic numerals and mark placement in compiled Sora fonts."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
import pathops
import uharfbuzz as hb
from fontTools import unicodedata
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.statisticsPen import StatisticsPen

from check_spacing import check_weight
from metadata import WEIGHTS

# Read assigned characters independently of the outline sources, including
# Ethiopic Supplement and Extended, Extended-A and Extended-B.
BLOCKS = ((0x1200, 0x13A0), (0x2D80, 0x2DE0), (0xAB00, 0xAB30), (0x1E7E0, 0x1E800))
REQUIRED = {cp for start, end in BLOCKS for cp in range(start, end)
            if unicodedata.script(chr(cp)) == "Ethi"}
MARKS = range(0x135D, 0x1360)
NUMBER = "፻፳፫"
WORDS = ("ሰላም፣", "ዓለም።", "አማርኛ፡ቋንቋ", "ኢትዮጵያ", "አዲስ", "አበባ",
         "ሰማያዊ", "ሰማይ", "እንዴት", "ብርሃን", "ምድር", "ጨረቃ", "ሀሁሂሃሄህሆ")


def shape(font, text, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.direction, buf.script, buf.language = "ltr", "Ethi", "am"
    hb.shape(font, buf, features)
    return [(g.codepoint, p) for g, p in zip(buf.glyph_infos, buf.glyph_positions)]


def check_marks(font, glyphs):
    scripts = font.face.get_table_script_tags("GPOS")
    if "ethi" not in scripts or "mark" not in font.face.get_language_feature_tags("GPOS", scripts.index("ethi")):
        raise ValueError("Missing Ethiopic mark positioning")

    # Exercise the three above-base marks on every syllable. Account for
    # both the base's advance and the attachment offsets.
    ascender = font.get_font_extents("ltr").ascender
    for cp, gid in glyphs.items():
        if unicodedata.category(chr(cp)) != "Lo":
            continue
        body = font.get_glyph_extents(gid)
        for mark in MARKS:
            text = chr(cp) + chr(mark)
            run = shape(font, text)
            if [g for g, _ in run] != [gid, glyphs[mark]]:
                raise ValueError(f"Unexpected glyph sequence in {text!r}")
            (_, base), (accent, pos) = run
            if pos.x_advance or base.x_advance != font.get_glyph_h_advance(gid):
                raise ValueError(f"Mark changes the advance in {text!r}")
            box = font.get_glyph_extents(accent)
            center = base.x_advance + pos.x_offset + box.x_bearing + box.width / 2
            left = base.x_offset + body.x_bearing
            bottom = pos.y_offset + box.y_bearing + box.height
            if not left < center < left + body.width or bottom <= base.y_offset + body.y_bearing:
                raise ValueError(f"Detached or overlapping mark in {text!r}")
            if pos.y_offset + box.y_bearing > ascender + 1:
                raise ValueError(f"Mark above line ascender in {text!r}")


def check_number(font):
    # All twenty numerals must work in every position. The bars change
    # shape, but toggling contextual alternates must not reflow the line.
    for cp in range(0x1369, 0x137D):
        char = chr(cp)
        single = font.get_nominal_glyph(cp)
        forms = shape(font, char * 3)
        ids = {gid for gid, _ in forms}
        if (len(forms) != 3 or len(ids) != 3 or single in ids or 0 in ids
                or any(p.x_advance != font.get_glyph_h_advance(single) for _, p in forms)):
            raise ValueError(f"Incorrect contextual forms or advances for {char}")
    # All three positions need contextual forms, with continuous bars
    # above and below the number even between the named weights.
    run = shape(font, NUMBER)
    plain = shape(font, NUMBER, calt=False)
    if len(run) != len(NUMBER) or [g for g, _ in plain] != [font.get_nominal_glyph(ord(c)) for c in NUMBER]:
        raise ValueError(f"Invalid numeral sequence for {NUMBER!r}")
    ink = pathops.Path()
    x = 0
    for (gid, pos), (original, _) in zip(run, plain):
        if not gid or gid == original or pos.x_advance <= 0:
            raise ValueError(f"Missing contextual numeral in {NUMBER!r}")
        path = pathops.Path()
        font.draw_glyph_with_pen(gid, path.getPen())
        ink.addPath(path.transform(translateX=x + pos.x_offset, translateY=pos.y_offset))
        x += pos.x_advance
    ink.simplify()
    if sum(c.bounds[2] - c.bounds[0] > x * .8 for c in ink.contours) != 2:
        raise ValueError(f"Broken upper or lower bar in {NUMBER!r}")

    # In a mixed price list, tabular figures align the decimal column.
    # The Ethiopic number keeps its joined forms and its original width.
    mixed = shape(font, NUMBER + " 0123456789 ብር", tnum=True)
    if [(g, p.x_advance) for g, p in mixed[:3]] != [(g, p.x_advance) for g, p in run]:
        raise ValueError("Tabular figures changed an Ethiopic number")
    digits = mixed[4:14]
    if (len({g for g, _ in digits if g}) != 10
            or len({p.x_advance for _, p in digits}) != 1 or digits[0][1].x_advance <= 0):
        raise ValueError("Tabular decimal figures unavailable in Amharic text")


def check_kerning(font):
    # When layout tables from several scripts are merged, the letters can
    # survive even if the Ethiopic kerning lookup is no longer reachable.
    for pair, direction in (("ማይ", -1), ("ኢት", -1), ("ርሃ", 1), ("ጨረ", 1)):
        normal = sum(p.x_advance for _, p in shape(font, pair))
        unkerned = sum(p.x_advance for _, p in shape(font, pair, kern=False))
        if direction * (normal - unkerned) <= 0:
            raise ValueError(f"Missing or reversed Ethiopic kerning for {pair}")


def stem_widths(font, char, y):
    # A collapsed stem can retain its full bounding box. Measure the ink
    # inside an eight-unit horizontal strip clear of the curved shoulders.
    # Dividing by the strip height also works on the slanted stems.
    path = pathops.Path()
    font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)), path.getPen())
    left, _, right, _ = path.bounds
    strip = pathops.Path()
    strip.moveTo(left - 1, y - 4)
    strip.lineTo(right + 1, y - 4)
    strip.lineTo(right + 1, y + 4)
    strip.lineTo(left - 1, y + 4)
    strip.close()
    ink = pathops.op(path, strip, pathops.PathOp.INTERSECTION)
    stems = sorted(ink.contours, key=lambda c: c.bounds[0])
    if len(stems) != 2:
        raise ValueError(f"Expected two distinct stems in {char} at y={y}")
    return [abs(c.area) / 8 for c in stems]


def check_static_edges(font, cp, gid):
    # Union and grid rounding once left a one-unit out-and-back in ሤ at
    # Medium. Inspect the raw drawing, since path simplification erases it.
    pen = RecordingPen()
    font.draw_glyph_with_pen(gid, pen)
    edges = set()
    for op, points in pen.value:
        if op == "moveTo":
            start = previous = points[0]
            continue
        end = start if op == "closePath" else points[-1]
        if op in ("lineTo", "closePath") and previous != end:
            if (end, previous) in edges:
                raise ValueError(f"Retraced line in {chr(cp)} U+{cp:04X} at {previous} to {end}")
            edges.add((previous, end))
        previous = end


def check_amharic(font):
    """Test an upright or italic HarfBuzz font at its current weight."""
    glyphs = {}
    static = not font.face.axis_infos
    for cp in sorted(REQUIRED):
        gid = font.get_nominal_glyph(cp)
        box = font.get_glyph_extents(gid) if gid else None
        if not box or box.width <= 0 or box.height >= 0:
            raise ValueError(f"Missing or blank Ethiopic glyph U+{cp:04X} {chr(cp)}")
        advance = font.get_glyph_h_advance(gid)
        if advance < 0 or (advance == 0) != (cp in MARKS):
            raise ValueError(f"Incorrect advance {advance} for U+{cp:04X}")
        if static:
            check_static_edges(font, cp, gid)
        glyphs[cp] = gid
    if len(set(glyphs.values())) != len(REQUIRED):
        raise ValueError("Expected distinct Ethiopic glyphs")

    for text in (*WORDS, "ሰላም፣ ዓለም።", "አዲስ አበባ", "ሰማይ · Sora"):
        run = shape(font, text)
        if ([g for g, _ in run] != [font.get_nominal_glyph(ord(c)) for c in text]
                or any(not gid or pos.x_advance <= 0 for gid, pos in run)):
            raise ValueError(f"Incorrect glyphs, advances or order for {text!r}")

    # Compare actual slants, so an upright drawing in a file flagged
    # italic cannot pass on metadata alone.
    def slant(char):
        pen = StatisticsPen()
        font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)), pen)
        return pen.slant

    latin = slant("U")
    for char in "ሀበ":
        if abs(slant(char) - latin) > .04:
            raise ValueError(f"Slant of {char} does not match Sora U")
    reference = stem_widths(font, "U", 500)
    for char, y in (("ሀ", 500), ("በ", 150), ("ሰ", 150)):
        widths = stem_widths(font, char, y)
        if any(abs(w - u) > u * .2 for w, u in zip(widths, reference)):
            raise ValueError(f"Stem widths {widths} of {char} differ too much from Sora U {reference}")
    for char, count in (("፡", 2), ("።", 4), ("፝", 3), ("፞", 1), ("፟", 2)):
        path = pathops.Path()
        font.draw_glyph_with_pen(glyphs[ord(char)], path.getPen())
        path.simplify()
        if len(list(path.contours)) != count:
            raise ValueError(f"Expected {count} separate dots in {char}")
    check_marks(font, glyphs)
    check_number(font)
    check_kerning(font)
    check_weight(font, WORDS, "Amharic")


def check_amharic_variation(font):
    probe = hb.Font(font.face)
    # Include the alternate glyphs used in multi-character numbers.
    for gid, _ in shape(probe, "ሀበአመ፡።ሰ፟" + NUMBER):
        previous = 0
        for weight in sorted([*WEIGHTS, 375, 625]):
            probe.set_variations({"wght": weight})
            pen = AreaPen()
            probe.draw_glyph_with_pen(gid, pen)
            if abs(pen.value) <= previous:
                raise ValueError(f"Expected heavier Ethiopic ink in glyph {gid} at weight {weight}")
            previous = abs(pen.value)


def check_file(path):
    with TemporaryDirectory() as temp:
        sfnt = Path(temp) / "font.ttf"
        ots.sanitize(str(path), str(sfnt), capture_output=True, check=True)
        font = hb.Font(hb.Face(sfnt.read_bytes()))
    for weight in [*WEIGHTS, 375, 625] if font.face.axis_infos else [None]:
        if weight:
            font.set_variations({"wght": weight})
        try:
            check_amharic(font)
        except ValueError as error:
            raise ValueError(f"{path} (wght={weight}): {error}") from error
    if font.face.axis_infos:
        check_amharic_variation(font)


def main():
    from check import ROOT, files

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts", help="Sora font file or build directory")
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    paths = [args.fonts]
    if args.fonts.is_dir():
        paths = [args.fonts / path for path, _, _ in files(args.variable_only)]
    for path in paths:
        check_file(path)
    print(f"Passed Amharic shaping and {len(REQUIRED)} Ethiopic character checks in {len(paths)} fonts.")


if __name__ == "__main__":
    main()
