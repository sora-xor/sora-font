"""Check Divehi coverage, RTL order and Thaana mark attachment in built Sora fonts."""

import argparse
from io import BytesIO
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from metadata import WEIGHTS

LETTERS = (*range(0x0780, 0x07A6), 0x07B1)  # Include historical naa (naviyani).
MARKS = range(0x07A6, 0x07B1)
BELOW = {0x07A8, 0x07A9}  # Ibifili and eebeefili.
PUNCTUATION = "،؛؟٪٫٬٭`‘’“”«»"


def shape(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = "dv"
    buf.guess_segment_properties()
    hb.shape(font, buf)
    return [(i.codepoint, p) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def check_contours(font, gid, cp):
    # Count loops and detached dots after uniting the strokes. This catches
    # a broken vaavu in Thin or a dot touching its letter in ExtraBold.
    path = pathops.Path()
    font.draw_glyph_with_pen(gid, path.getPen())
    # CFF extents reported by HarfBuzz include off-curve control points.
    # Measure the true extrema of the curves for clearance and clipping.
    bounds = path.bounds
    path.simplify()
    char = chr(cp)
    if char in "ބޓޠޡޤޥ":
        expected = 3
    elif char in "ވތޗޕޙޚޛޜޞޟޢޣޱ" or cp in (0x07A7, 0x07A9, 0x07AB, 0x07AD, 0x07B0):
        expected = 2
    else:
        expected = {0x0798: 5, 0x079D: 4}.get(cp, 1)
    if len(list(path.contours)) != expected:
        raise ValueError(f"Unexpected loop or dot count for Thaana U+{cp:04X}")
    return bounds


def check_neighbors(font, placements):
    """Compare the actual ink of adjacent syllables, including italic overhang."""
    # High vowels on italic faafu, paviyani and qaafu can extend over a
    # spacing grave. Include it alongside ordinary punctuation.
    for label in PUNCTUATION:
        gid = font.get_nominal_glyph(ord(label))
        placements.append((label, gid, 0, 0, font.get_glyph_h_advance(gid)))
    outlines = {}
    items = []
    for label, gid, x, y, advance in placements:
        if gid not in outlines:
            path = pathops.Path()
            font.draw_glyph_with_pen(gid, path.getPen())
            outlines[gid] = path
        positioned = outlines[gid].transform(translateX=x, translateY=y)
        items.append((positioned.bounds, positioned, advance, label))
    # Each base is shared by eleven syllables. Sorting by left edge lets
    # us rule out disjoint pairs without intersecting every combination.
    items.sort(key=lambda item: item[0][0])
    for (_, bottom, right, top), path, advance, label in items:
        for (left, low, _, high), other, _, neighbor in items:
            if left + advance >= right:
                break
            if low >= top or high <= bottom:
                continue
            if label in PUNCTUATION and neighbor in PUNCTUATION:
                continue
            shifted = other.transform(translateX=advance)
            if pathops.op(path, shifted, pathops.PathOp.INTERSECTION).area:
                raise ValueError(f"Adjacent Thaana glyphs collide in {neighbor + label!r}")


def compare_outlines(font, reference):
    """Compare unhinted ink and advances by character. Glyph IDs differ by build."""
    for cp in (*LETTERS, *MARKS, 0x25CC, *range(0x0660, 0x066A), *map(ord, PUNCTUATION)):
        drawings = []
        for face in (font, reference):
            gid = face.get_nominal_glyph(cp)
            if not gid:
                raise ValueError(f"Missing shared glyph U+{cp:04X}")
            pen = RecordingPen()
            face.draw_glyph_with_pen(gid, pen)
            drawings.append((face.get_glyph_h_advance(gid), pen.value))
        if drawings[0] != drawings[1]:
            raise ValueError(f"Outline or width differs from the Divehi edition for U+{cp:04X}")


def check_language(face):
    """Both default and explicit Divehi shaping need the mark feature."""
    scripts = face.get_table_script_tags("GPOS")
    if "thaa" not in scripts:
        raise ValueError("Missing Thaana script in GPOS")
    script = scripts.index("thaa")
    languages = face.get_script_language_tags("GPOS", script)
    if "DIV " not in languages:
        raise ValueError("Missing Divehi language system in GPOS")
    if ("mark" not in face.get_language_feature_tags("GPOS", script)
            or "mark" not in face.get_language_feature_tags("GPOS", script, languages.index("DIV "))):
        raise ValueError("Missing Thaana GPOS mark feature")


def check_thaana(font, *, neighbors=False, reference=None):
    """Exercise all 39 letters with each of the ten vowels and sukun."""
    if reference is not None:
        compare_outlines(font, reference)
    glyphs, bounds = {}, {}
    for cp in (*LETTERS, *MARKS):
        gid = font.get_nominal_glyph(cp)
        box = font.get_glyph_extents(gid) if gid else None
        if not box or box.width <= 0 or box.height >= 0:
            raise ValueError(f"Missing or blank Thaana U+{cp:04X}")
        advance = font.get_glyph_h_advance(gid)
        if (cp in MARKS and advance != 0) or (cp in LETTERS and advance <= 0):
            raise ValueError(f"Invalid advance {advance} for Thaana U+{cp:04X}")
        if font.face.get_layout_glyph_class(gid) != (3 if cp in MARKS else 1):
            raise ValueError(f"Incorrect GDEF class for Thaana U+{cp:04X}")
        bounds[cp] = check_contours(font, gid, cp)
        glyphs[cp] = gid
    if len(set(glyphs.values())) != len(glyphs):
        raise ValueError("Expected a distinct glyph for each Thaana character")

    check_language(font.face)

    for char in PUNCTUATION + "٠١٢٣٤٥٦٧٨٩":
        if not font.get_nominal_glyph(ord(char)):
            raise ValueError(f"Missing Divehi punctuation or figure {char!r}")
    for cp in range(0x200C, 0x2010):
        gid = font.get_nominal_glyph(cp)
        if not gid or font.get_glyph_h_advance(gid):
            raise ValueError(f"Expected zero-width control U+{cp:04X}")
    for word in ("ދިވެހި", "މާލެ", "ރާއްޖެ"):
        if [gid for gid, _ in shape(font, word)] != [glyphs[ord(c)] for c in reversed(word)]:
            raise ValueError(f"Incorrect right-to-left order for {word!r}")

    digits = hb.Buffer()
    digits.add_str("٠١٢٣٤٥٦٧٨٩")
    digits.language, digits.script, digits.direction = "dv", "Thaa", "ltr"
    hb.shape(font, digits, {"tnum": True})
    if (len({g.codepoint for g in digits.glyph_infos if g.codepoint}) != 10
            or {p.x_advance for p in digits.glyph_positions} != {676}):
        raise ValueError("Invalid Divehi tabular figures")

    line = font.get_font_extents("rtl")
    placements = []
    for letter in LETTERS:
        left, bottom, right, top = bounds[letter]
        advance = font.get_glyph_h_advance(glyphs[letter])
        for mark in MARKS:
            pair = chr(letter) + chr(mark)
            run = shape(font, pair)
            if [(gid, p.x_advance) for gid, p in run] != [(glyphs[mark], 0), (glyphs[letter], advance)]:
                raise ValueError(f"Incorrect glyphs or advances for {pair!r}")
            # In RTL visual order the zero-width mark and its base share a pen origin.
            (_, m), (_, b) = run
            if reference is not None:
                expected = [(p.x_offset, p.y_offset, p.x_advance) for _, p in shape(reference, pair)]
                actual = [(p.x_offset, p.y_offset, p.x_advance) for _, p in run]
                if actual != expected:
                    raise ValueError(f"Positioning differs from the Divehi edition for {pair!r}: "
                                     f"{actual} vs {expected}")
            if neighbors:
                if b.x_offset or b.y_offset:
                    raise ValueError(f"Unexpected base movement in {pair!r}")
                if mark == MARKS.start:
                    placements.append((chr(letter), glyphs[letter], 0, 0, advance))
                placements.append((pair, glyphs[mark], m.x_offset, m.y_offset, advance))
            x0, y0, x1, y1 = bounds[mark]
            center = m.x_offset - b.x_offset + (x0 + x1) / 2
            low, high = m.y_offset + y0, m.y_offset + y1
            if not left < center < right:
                raise ValueError(f"Misplaced Thaana mark in {pair!r}")
            gap = b.y_offset + bottom - high if mark in BELOW else low - b.y_offset - top
            if gap < 20:
                raise ValueError(f"Insufficient clearance for Thaana mark in {pair!r}")
            # Allow two design units for interpolation and outline rounding.
            if high > line.ascender + 2 or low < line.descender - 2:
                raise ValueError(
                    f"Thaana mark exceeds line metrics in {pair!r} "
                    f"({low:g}..{high:g} outside {line.descender}..{line.ascender})"
                )
    if neighbors:
        check_neighbors(font, placements)


def load_font(path):
    if path.suffix == ".woff2":
        # HarfBuzz accepts TTF and CFF directly, but needs unpacked webfonts.
        with TTFont(path, lazy=True, recalcBBoxes=False, recalcTimestamp=False) as source:
            source.flavor = None
            data = BytesIO()
            source.save(data)
            binary = data.getvalue()
    else:
        binary = path.read_bytes()
    return hb.Font(hb.Face(binary))


def check_file(path, *, extended=False, reference=None):
    font = load_font(path)
    baseline = load_font(reference) if reference is not None else None
    if baseline is not None and (font.face.upem != baseline.face.upem
                                 or font.face.axis_infos != baseline.face.axis_infos):
        raise ValueError(f"Incompatible Divehi reference for {path}")
    # Italic qaafu with a long u used to touch a spacing grave at 445.
    weights = [*WEIGHTS, 375, 445, 625]
    if extended:
        # A crossing can exist for a single weight between two clean
        # instances. Sweep every integer in each TrueType variable font.
        weights = sorted({445, *range(100, 801, 1 if path.suffix == ".ttf" else 10)})
    for weight in weights if font.face.axis_infos else [None]:
        if weight:
            font.set_variations({"wght": weight})
            if baseline is not None:
                baseline.set_variations({"wght": weight})
        try:
            neighbors = weight == 445 or (extended and (weight is None or weight % 10 == 0))
            check_thaana(font, neighbors=neighbors, reference=baseline)
        except ValueError as error:
            raise ValueError(f"{path} (wght={weight}): {error}") from error


def main():
    from check import ROOT, files

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts", help="Sora font file or build directory")
    parser.add_argument("--reference", type=Path,
                        help="compare Thaana outlines, advances and mark positions with a compact Divehi build")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--extended", action="store_true",
                        help="sweep integer weights in variable TTFs and test adjacent syllables every ten units")
    args = parser.parse_args()
    paths = [args.fonts]
    if args.fonts.is_dir():
        paths = [args.fonts / path for path, _, _ in files(args.variable_only)]
    for path in paths:
        reference = args.reference
        if reference is not None and args.fonts.is_dir():
            reference = reference / path.relative_to(args.fonts)
        check_file(path, extended=args.extended, reference=reference)
    checks = "coverage, shaping and reference" if args.reference is not None else "coverage and shaping"
    print(f"Passed Thaana {checks} checks for {len(paths)} font{'s' if len(paths) != 1 else ''}.")


if __name__ == "__main__":
    main()
