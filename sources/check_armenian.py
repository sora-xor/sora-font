"""Check Armenian text, letter proportions and spacing in compiled Sora fonts."""

import argparse
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from check_spacing import check_weight
from metadata import WEIGHTS

# Unicode 18 Armenian, including U+0558, U+058B, U+058C and the five ligatures.
# Keep this independent of the drawing source and Python's Unicode version.
REQUIRED = set(range(0x0531, 0x0557)) | set(range(0x0558, 0x0590)) | set(range(0xFB13, 0xFB18))
SAMPLES = (
    "Հայերեն", "ՀԱՅԱՍՏԱՆ", "Երևան", "Բարե՛վ, աշխարհ։", "Ինչպե՞ս ես։",
    "Հրա՜շք", "«Հայոց այբուբեն»", "Գինը՝ 1 500 ֏", "հայ֊անգլերեն",
    "Երկինք և երկիր", "մն մե մի վն մխ", "ﬓ ﬔ ﬕ ﬖ ﬗ", "Սորա / Sora",
    "Սա ի՞նչ է։", "է՞", "մի՛ գնա", "մե՞կ", "ﬕ՛ գնա", "ﬔ՞կ",
)
LETTERS = "".join(map(chr, (*range(0x0531, 0x0557), *range(0x0560, 0x0589))))
KERN_PAIRS = ("ա՞", "ե՛", "ի՞", "ո՜", "ւ՟", "Հա", "ԼՈ", "Րօ", "Բյ", "ղյ")


def outline(font, gid):
    path = pathops.Path()
    font.draw_glyph_with_pen(gid, path.getPen())
    path.simplify()
    return path


def glyph_run(font, text, *, script=None, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = "hy"
    if script:
        buf.script = script
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    if not buf.glyph_infos or any(not info.codepoint for info in buf.glyph_infos):
        raise ValueError(f"Missing glyph in {text!r}")
    return zip(buf.glyph_infos, buf.glyph_positions)


def shape(font, text, **features):
    return [(info.codepoint, pos.x_advance) for info, pos in glyph_run(font, text, **features)]


def left_stem(path):
    """Return the width and slope of a full-height, flat-ended left stem."""
    _, bottom, _, top = path.bounds
    left, right = sorted(x for x, y in path.points if y == bottom)[:2]
    end = min(x for x, y in path.points if y == top)
    return right - left, (end - left) / (top - bottom)


def check_raised_signs(font):
    """Check placement after GSUB and when the user types a presentation form."""
    def adjustment(pair):
        plain = shape(font, pair, kern=False)
        positioned = shape(font, pair)
        if len(plain) != 2 or len(positioned) != 2:
            raise ValueError(f"Expected two glyphs for {pair}")
        return positioned[0][1] - plain[0][1]

    for mark in "՛՜՞՟":
        for target, source, spelling in (("է", "ե", None), ("ﬔ", "ե", "մե"), ("ﬕ", "ի", "մի")):
            expected = adjustment(source + mark)
            if expected >= 0 or adjustment(target + mark) != expected:
                raise ValueError(f"Raised sign in {target + mark} must match {source + mark}")
            if spelling and shape(font, spelling + mark, dlig=True) != shape(font, target + mark):
                raise ValueError(f"Armenian dlig changed the position of {mark} in {spelling + mark}")


def check_armenian(font):
    # A DFLT fallback can mask missing Armenian language systems in one
    # of the two tables when another script adds layout rules to Sora.
    for table, expected in (("GSUB", {"dlig", "tnum"}), ("GPOS", {"kern"})):
        scripts = font.face.get_table_script_tags(table)
        if "armn" not in scripts:
            raise ValueError(f"Missing Armenian script in {table}")
        features = font.face.get_language_feature_tags(table, scripts.index("armn"))
        if not expected.issubset(features):
            raise ValueError(f"Missing Armenian {table} features: {sorted(expected.difference(features))}")

    glyphs = {}
    line = font.get_font_extents("ltr")
    for cp in sorted(REQUIRED):
        gid = font.get_nominal_glyph(cp)
        box = font.get_glyph_extents(gid) if gid else None
        if not box or box.width <= 0 or box.height >= 0 or font.get_glyph_h_advance(gid) <= 0:
            raise ValueError(f"Missing, empty or nonspacing Armenian U+{cp:04X}")
        if box.y_bearing > line.ascender or box.y_bearing + box.height < line.descender:
            raise ValueError(f"Armenian U+{cp:04X} exceeds line metrics")
        glyphs[chr(cp)] = gid
    if len(set(glyphs.values())) != len(glyphs):
        raise ValueError("Expected distinct Armenian characters")

    # Ini extends above and below the lowercase and shares the lean of H.
    ini = outline(font, glyphs["ի"])
    oh = outline(font, glyphs["օ"])
    if ini.bounds[3] <= oh.bounds[3] or ini.bounds[1] >= oh.bounds[1]:
        raise ValueError("Missing ascender or descender on Armenian ի")
    width, slope = left_stem(ini)
    latin_width, latin_slope = left_stem(outline(font, font.get_nominal_glyph(ord("H"))))
    if abs(width - latin_width) > 10 or abs(slope - latin_slope) > .01:
        raise ValueError("Armenian ի and Latin H differ in stem weight or slant")

    # A detached hook on մ adds a contour. Filling in գ or զ removes one.
    for expected, chars in ((1, "աբիմնպփ֏ﬓﬔﬕﬖﬗ"), (2, "գզձճ։"), (9, "֍֎")):
        for char in chars:
            count = len(list(outline(font, glyphs[char]).contours))
            if count != expected:
                raise ValueError(f"Broken join or counter on Armenian {char} ({count} contours)")

    # Compare each round letter to the corresponding Latin bowl in this style.
    # Allow optical corrections and rounding in the static and italic cuts.
    for char, latin in (("Օ", "O"), ("օ", "o")):
        path = outline(font, glyphs[char])
        reference = outline(font, font.get_nominal_glyph(ord(latin)))
        left, low, right, high = path.bounds
        if len(list(path.contours)) != 2 or path.contains(((left + right) / 2, (low + high) / 2)):
            raise ValueError(f"Broken counter on {char}")
        if any(abs(path.bounds[i] - reference.bounds[i]) > 30 for i in (1, 3)):
            raise ValueError(f"Misaligned Armenian {char} and Latin {latin}")
        if not 0.8 <= path.area / reference.area <= 1.2:
            raise ValueError(f"Uneven stroke weight between {char} and {latin}")

    word = "Հայաստան"
    if [gid for gid, _ in shape(font, word)] != [glyphs[c] for c in word]:
        raise ValueError(f"Incorrect left-to-right shaping in {word}")
    for pair, ligature in zip(("մն", "մե", "մի", "վն", "մխ"), "ﬓﬔﬕﬖﬗ"):
        if (len(shape(font, pair)) != 2
                or shape(font, pair, dlig=True) != shape(font, ligature)):
            raise ValueError(f"Invalid discretionary ligature for {pair}")
    for text in SAMPLES:
        shape(font, text)
    for pair in KERN_PAIRS:
        if shape(font, pair) == shape(font, pair, kern=False):
            raise ValueError(f"Missing Armenian kerning in {pair}")
    check_raised_signs(font)
    for script in (None, "Armn"):
        figures = shape(font, "0123456789֏", script=script, tnum=True)
        if ({width for _, width in figures} != {676} or len({gid for gid, _ in figures}) != 11
                or figures[-1][0] == glyphs["֏"] or not outline(font, figures[-1][0]).area):
            raise ValueError(f"Invalid tabular Armenian dram ({script or 'default'})")
    check_weight(font, SAMPLES, "Armenian")


def check_armenian_variation(font):
    # Measure the union of the strokes so this also detects frozen components.
    areas = {}
    for weight in (100, 400, 800):
        font.set_variations({"wght": weight})
        for char in LETTERS + "֏":
            area = outline(font, font.get_nominal_glyph(ord(char))).area
            if area <= areas.get(char, 0):
                raise ValueError(f"Expected heavier Armenian {char} at weight {weight}")
            areas[char] = area


def compare_armenian(font, reference):
    """Compare across glyph orders and family names at the current weight."""
    def drawing(face, gid):
        pen = RecordingPen()
        face.draw_glyph_with_pen(gid, pen)
        return face.get_glyph_h_advance(gid), pen.value

    for cp in sorted(REQUIRED):
        gid, other = font.get_nominal_glyph(cp), reference.get_nominal_glyph(cp)
        if not other or drawing(font, gid) != drawing(reference, other):
            raise ValueError(f"Armenian outline or advance differs for {chr(cp)} U+{cp:04X}")

    def positions(face, text, **features):
        return [(i.cluster, p.x_advance, p.x_offset, p.y_offset)
                for i, p in glyph_run(face, text, **features)]

    # Compare both settings so a changed advance cannot hide a lost pair.
    for pair in KERN_PAIRS:
        for kern in (False, True):
            if positions(font, pair, kern=kern) != positions(reference, pair, kern=kern):
                raise ValueError(f"Armenian positioning differs in {pair} with kern={kern}")
    for text, features in (("մն մե մի վն մխ մի՛ գնա մե՞կ է՞", {"dlig": True}), ("0123456789֏", {"tnum": True})):
        if positions(font, text, **features) != positions(reference, text, **features):
            raise ValueError(f"Armenian shaping differs in {text} with {features}")
    dram = shape(font, "֏", tnum=True)[0][0]
    other = shape(reference, "֏", tnum=True)[0][0]
    if drawing(font, dram) != drawing(reference, other):
        raise ValueError("Tabular Armenian dram differs from the reference")


def check_file(path, reference_path=None, *, all_weights=False):
    from check import load_font

    # OTS strips meta while unpacking webfonts. Read it from the original.
    with TTFont(path, lazy=True) as tt:
        scripts = tt["meta"].data.get("slng", "") if "meta" in tt else ""
        if "Armn" not in scripts.replace(",", " ").split() or 10 not in tt["OS/2"].getUnicodeRanges():
            raise ValueError(f"Missing Armenian script metadata in {path}")
    font = load_font(path)
    reference = load_font(reference_path) if reference_path else None
    if reference and (font.face.upem != reference.face.upem
                      or bool(font.face.axis_infos) != bool(reference.face.axis_infos)):
        raise ValueError(f"Incompatible Armenian reference {reference_path} for {path}")
    if all_weights and not reference:
        raise ValueError("The full weight comparison needs a reference font")
    # Keep the collision sweep separate from the finer interpolation check.
    samples = {*WEIGHTS, 375, 625}
    weights = sorted(samples) if reference else range(100, 801, 10)
    if all_weights:
        weights = range(100, 801)
    for weight in weights if font.face.axis_infos else (None,):
        if weight:
            font.set_variations({"wght": weight})
            if reference:
                reference.set_variations({"wght": weight})
        try:
            if not all_weights or weight is None or weight in samples:
                check_armenian(font)
            if reference:
                compare_armenian(font, reference)
            elif weight is None or weight % 100 == 0:
                pairs = (a + b for a in LETTERS for b in LETTERS)
                check_weight(font, pairs, path.name)
        except ValueError as error:
            raise ValueError(f"{path} at {weight}: {error}") from error
    if font.face.axis_infos:
        check_armenian_variation(font)


if __name__ == "__main__":
    from check import ROOT, files

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts", help="Sora font file or build directory")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--reference", type=Path,
                        help="Compare outlines and shaping to a matching build or file instead of sweeping pairs")
    parser.add_argument("--all-weights", action="store_true",
                        help="Compare every integer weight from 100 to 800 in variable fonts")
    args = parser.parse_args()
    if args.all_weights and not args.reference:
        parser.error("--all-weights requires --reference")
    paths = [args.fonts] if args.fonts.is_file() else [args.fonts / path for path, _, _ in files(args.variable_only)]
    if args.reference and args.reference.is_file() and len(paths) != 1:
        parser.error("A single reference file requires a single input font")
    for path in paths:
        reference = args.reference
        if reference and reference.is_dir():
            reference = reference / path.parent.name / path.name
        check_file(path, reference, all_weights=args.all_weights)
    print(f"Passed Armenian coverage, shaping, weight and spacing checks in {len(paths)} font"
          f"{'s' if len(paths) != 1 else ''}.")
    if args.reference:
        print(f"Armenian outlines, advances and positioning match {args.reference}.")
