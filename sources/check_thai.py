"""Check Thai shaping and positioned outlines in compiled Sora fonts."""

import argparse
from pathlib import Path
from unicodedata import category

import pathops
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen

from metadata import WEIGHTS

# All assigned Thai characters, including the baht sign and both end marks.
REQUIRED = set(range(0x0E01, 0x0E3B)) | set(range(0x0E3F, 0x0E5C))
MARKS = {cp for cp in REQUIRED if category(chr(cp)) == "Mn"}
BELOW = "ฺุู"


def stacks(base):
    for mark in sorted(MARKS):
        yield base + chr(mark)
    for vowel in "ัิีึืุูํ":
        for tone in "่้๊๋์":
            yield base + vowel + tone


def shape(font, text, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = "th"
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    run = [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
           for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    invalid = {0, font.get_nominal_glyph(0x25CC)}
    if not run or any(gid in invalid for gid, *_ in run):
        raise ValueError(f"Missing glyph or unexpected dotted circle in {text!r}")
    return run


def check_text(font, text, outlines):
    # The probes use decomposed sara am and require one glyph per character.
    run = shape(font, text)
    if len(run) != len(text):
        raise ValueError(f"Unexpected Thai substitution in {text!r}")
    slant = font.get_style_value(hb.StyleTag.SLANT_RATIO)
    ascent = font.get_metric_position(hb.OTMetricsTag.HORIZONTAL_CLIPPING_ASCENT)
    descent = font.get_metric_position(hb.OTMetricsTag.HORIZONTAL_CLIPPING_DESCENT)
    x_height = font.get_metric_position(hb.OTMetricsTag.X_HEIGHT)
    previous = []
    start = x = 0
    for index, (char, (gid, advance, dx, dy)) in enumerate(zip(text, run)):
        if gid not in outlines:
            outlines[gid] = pathops.Path()
            font.draw_glyph_with_pen(gid, outlines[gid].getPen())
        path = outlines[gid].transform(translateX=x + dx, translateY=dy)
        left, low, right, high = path.bounds
        if not path or high > ascent or low < -descent:
            raise ValueError(f"Blank or clipped Thai glyph in {text!r}")
        if ord(char) not in MARKS:
            if advance <= 0:
                raise ValueError(f"Missing advance in {text!r}")
            if char in "ญฐ" and index + 1 < len(text) and text[index + 1] in BELOW:
                if gid == font.get_nominal_glyph(ord(char)):
                    raise ValueError(f"Descender retained before lower vowel in {text!r}")
            start = x
            x += advance
            level = x_height
        else:
            # Undo Sora's italic slant around the middle of the cap height.
            y = (low + high) / 2
            center = (left + right) / 2 - slant * (y - 365)
            if advance or not start < center < x:
                raise ValueError(f"Detached Thai mark in {text!r}")
            if char in BELOW:
                if high >= 0:
                    raise ValueError(f"Misplaced lower mark in {text!r}")
            elif y <= level:
                raise ValueError(f"Incorrect upper mark order in {text!r}")
            else:
                level = y

        # Tall consonants can stand beside an upper mark. Intersect their
        # actual ink only when the positioned bounds overlap.
        for other in previous:
            x0, y0, x1, y1 = other.bounds
            if right > x0 and high > y0 and left < x1 and low < y1:
                if abs(pathops.op(path, other, pathops.PathOp.INTERSECTION).area) > 1:
                    raise ValueError(f"Overlapping Thai glyphs in {text!r}")
        previous.append(path)


def check_bowl(font):
    # At either end of a flat terminal the italic shear is identical, so
    # measuring along its top edge gives the same thickness in both styles.
    def stems(char):
        path = pathops.Path()
        font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)), path.getPen())
        top = path.bounds[3]
        xs = sorted({x for x, y in path.points if y == top})
        if len(xs) != 4:
            raise ValueError(f"Expected two flat terminals on {char}")
        return top, (xs[1] - xs[0], xs[3] - xs[2])

    height, thai = stems("บ")
    _, latin = stems("U")
    if abs(height - font.get_metric_position(hb.OTMetricsTag.X_HEIGHT)) > 1:
        raise ValueError("Thai บ does not align with the Latin x-height")
    if any(abs(a - b) > 2 for a, b in zip(thai, latin)):
        raise ValueError(f"Thai บ stems {thai} do not match Latin U {latin}")


def check_thai(font, *, extended=False):
    for table, required in (("GSUB", {"ccmp", "liga", "tnum"}), ("GPOS", {"kern", "mark", "mkmk"})):
        scripts = font.face.get_table_script_tags(table)
        if "thai" not in scripts:
            raise ValueError(f"Missing Thai script in {table}")
        features = font.face.get_language_feature_tags(table, scripts.index("thai"))
        if missing := required.difference(features):
            raise ValueError(f"Missing Thai {table} features {missing}")

    seen = set()
    for cp in sorted(REQUIRED):
        gid = font.get_nominal_glyph(cp)
        box = font.get_glyph_extents(gid) if gid else None
        if gid in seen or not box or not box.width or not box.height:
            raise ValueError(f"Missing, repeated or blank Thai U+{cp:04X}")
        seen.add(gid)
        advance = font.get_glyph_h_advance(gid)
        if (cp in MARKS and advance != 0) or (cp not in MARKS and advance <= 0):
            raise ValueError(f"Invalid advance for Thai U+{cp:04X}")
        if cp in MARKS and font.face.get_layout_glyph_class(gid) != 3:
            raise ValueError(f"Unclassified Thai mark U+{cp:04X}")

    check_bowl(font)
    outlines = {}  # Reuse the same drawings only within this weight.
    if extended:
        # Stress the anchors on all 44 consonants plus ฤ and ฦ.
        for cp in range(0x0E01, 0x0E2F):
            for text in stacks(chr(cp)):
                check_text(font, text, outlines)
    else:
        for cp in sorted(MARKS):
            check_text(font, "ก" + chr(cp), outlines)
        for base in "ญฐฎฏ":
            for mark in BELOW:
                check_text(font, base + mark, outlines)
    # Include the upper mark beside a tall leading vowel on both sides.
    for text in ("สวัสดี", "ภาษาไทย", "กรุงเทพฯ", "เก้า", "กี่", "กุ้ง", "ปั๊ม", "ฝั่ง", "ฟื้น", "ผู้ใช้",
                 "โป๊", "สวิตช์ไฟ", "ป์", "ปู์", "ป๎", "ฝ๎", "กัปิ", "ญี่ปุ่น", "ปู่ปลูกต้นไม้",
                 "โโ", "โใ", "โไ", "ไไ"):
        check_text(font, text, outlines)

    # Sara am splits into nikhahit above the base and spacing sara aa.
    # With a tone mark, nikhahit must move underneath it in the stack.
    for text, split in (("คำ", "ค\u0E4Dา"), ("น้ำ", "น\u0E4D้า"), ("ป้ำ", "ป\u0E4D้า")):
        if shape(font, text) != shape(font, split):
            raise ValueError(f"Inconsistent Thai sara am shaping in {text!r}")
        check_text(font, split, outlines)

    for text in ("ฤๅ", "ฦๅ"):
        joined = shape(font, text)
        if (len(joined) != 1 or font.face.get_layout_glyph_class(joined[0][0]) != 2
                or len(shape(font, text, liga=False)) != 2):
            raise ValueError(f"Incorrect Thai ligature in {text!r}")

    figures = shape(font, "฿๐๑๒๓๔๕๖๗๘๙", tnum=True)
    width = shape(font, "0", tnum=True)[0][1]
    if len({gid for gid, *_ in figures}) != 11 or {g[1] for g in figures} != {width}:
        raise ValueError("Thai tabular digits or baht do not match Latin figures")


def check_thai_variation(font):
    areas = {}
    for weight in (100, 400, 800):
        font.set_variations({"wght": weight})
        for cp in sorted(REQUIRED):
            pen = AreaPen()
            font.draw_glyph_with_pen(font.get_nominal_glyph(cp), pen)
            if abs(pen.value) <= areas.get(cp, 0):
                raise ValueError(f"Expected heavier Thai U+{cp:04X} at weight {weight}")
            areas[cp] = abs(pen.value)


def baseline_paths(commands):
    """Compare the exact lines even when union splits a stem at the baseline."""
    # As with Cyrillic dje in static_order, overlap removal can leave an
    # extra on-curve point at y=0, e.g. on the descender of Thai ฤ.
    # Require a straight vertical crossing. Keep corners and retraced lines.
    result = []
    for op, args in commands:
        if (op == "lineTo" and len(result) >= 2 and result[-1][0] == "lineTo"
                and result[-2][0] in ("moveTo", "lineTo")):
            x0, y0 = result[-2][1][0]
            x1, y1 = result[-1][1][0]
            x2, y2 = args[0]
            if x0 == x1 == x2 and y1 == 0 and y0 * y2 < 0:
                result.pop()
        result.append((op, args))
    return result


def compare_thai(font, reference):
    """Compare paths and positioning independently of glyph order or names."""
    compared = set()

    def drawing(face, gid):
        pen = RecordingPen()
        face.draw_glyph_with_pen(gid, pen)
        return face.get_glyph_h_advance(gid), baseline_paths(pen.value)

    def compare_glyph(gid, other, label):
        if (gid, other) in compared:
            return
        if not gid or not other or drawing(font, gid) != drawing(reference, other):
            raise ValueError(f"Thai outline or advance differs for {label}")
        compared.add((gid, other))

    for cp in sorted(REQUIRED):
        compare_glyph(font.get_nominal_glyph(cp), reference.get_nominal_glyph(cp), f"U+{cp:04X} {chr(cp)}")

    def compare_run(text, **features):
        a, b = shape(font, text, **features), shape(reference, text, **features)
        if len(a) != len(b):
            raise ValueError(f"Thai substitution differs for {text!r}")
        for index, (left, right) in enumerate(zip(a, b)):
            if left[1:] != right[1:]:
                raise ValueError(f"Thai positioning differs at glyph {index} in {text!r}")
            compare_glyph(left[0], right[0], f"glyph {index} in {text!r}")

    # Include substituted consonants, mark variants, ligatures and figures.
    for cp in range(0x0E01, 0x0E2F):
        compare_run(" ".join(stacks(chr(cp))))
    compare_run("ฐ ฐุ ๏ ๕ ฤๅ ฦๅ คำ น้ำ ป้ำ เก้า สวัสดีค่ะ ปู่ปลูกต้นไม้ โโ โใ โไ ไไ")
    compare_run("฿๐๑๒๓๔๕๖๗๘๙", tnum=True)


def check_file(path, *, extended=False, reference_path=None):
    from check import load_font

    font = load_font(path)
    reference = load_font(reference_path) if reference_path else None
    if reference and (font.face.upem != reference.face.upem
                      or bool(font.face.axis_infos) != bool(reference.face.axis_infos)):
        raise ValueError(f"Incompatible Thai reference {reference_path} for {path}")
    for weight in [*WEIGHTS, 375, 625] if font.face.axis_infos else [None]:
        if weight:
            font.set_variations({"wght": weight})
            if reference:
                reference.set_variations({"wght": weight})
        try:
            check_thai(font, extended=extended)
            if reference:
                compare_thai(font, reference)
        except ValueError as error:
            raise ValueError(f"{path} (wght={weight}): {error}") from error
    if font.face.axis_infos:
        check_thai_variation(font)


if __name__ == "__main__":
    from check import ROOT, files

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts", help="Sora font file or build directory")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--reference", type=Path, help="compare Thai drawings and shaping with a matching build or file")
    parser.add_argument("--extended", action="store_true",
                        help="check 2,576 vowel, mark and tone combinations at each test weight")
    args = parser.parse_args()
    if args.fonts.is_dir():
        if args.reference and not args.reference.is_dir():
            parser.error("A build directory requires a matching reference directory")
        paths = [(args.fonts / rel, args.reference / rel if args.reference else None)
                 for rel, _, _ in files(args.variable_only)]
    else:
        paths = [(args.fonts, args.reference)]
    for path, reference in paths:
        check_file(path, extended=args.extended, reference_path=reference)
    checks = "coverage, shaping and reference" if args.reference else "coverage and shaping"
    print(f"Passed Thai {checks} checks for {len(paths)} font{'s' if len(paths) != 1 else ''}.")
