"""Check Khmer coverage, shaping and weight in the compiled family."""

import argparse
import unicodedata
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
import pathops
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen


# Assigned characters in Khmer and Khmer Symbols, independent of the drawing source.
REQUIRED = (set(range(0x1780, 0x17DE)) | set(range(0x17E0, 0x17EA))
            | set(range(0x17F0, 0x17FA)) | set(range(0x19E0, 0x1A00)))


def shape(font, text, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.direction, buf.script, buf.language = "ltr", "Khmr", "km"
    hb.shape(font, buf, features)
    run = [(i.codepoint, p) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    # In these well-formed words coeng must have produced a subscript form.
    invalid = {0, font.get_nominal_glyph(0x17D2), font.get_nominal_glyph(0x25CC)}
    if not run or any(gid in invalid for gid, _ in run):
        raise ValueError(f"Missing glyph, dotted circle or unformed coeng in {text!r}")
    return run


def check_stack(font, text, above, below, base_text=None):
    # Inspect positioned ink, including GPOS offsets and italic overhangs.
    base, *marks = shape(font, text)
    width = base[1].x_advance
    box = font.get_glyph_extents(base[0])
    top = base[1].y_offset + box.y_bearing
    bottom = top + box.height
    if width != sum(p.x_advance for _, p in shape(font, base_text or text[0])):
        raise ValueError(f"Unexpected Khmer base advance in {text!r}")
    for gid, pos in marks:
        ink = font.get_glyph_extents(gid)
        if not ink or not ink.width or not ink.height:
            raise ValueError(f"Empty Khmer mark in {text!r}")
        center = width + pos.x_offset + ink.x_bearing + ink.width / 2
        high = pos.y_offset + ink.y_bearing
        low = high + ink.height
        if pos.x_advance or not 0 < center < width:
            raise ValueError(f"Detached Khmer mark in {text!r}")
        if low > top:
            above -= 1
            top = high
        elif high < bottom:
            below -= 1
            bottom = low
        else:
            raise ValueError(f"Overlapping Khmer stack in {text!r}")
    if above or below:
        raise ValueError(f"Misplaced Khmer marks in {text!r}")
    if top > 1220 or bottom < -640:
        raise ValueError(f"Khmer stack outside Windows metrics in {text!r}")


def check_khmer(font):
    for table in ("GSUB", "GPOS"):
        if "khmr" not in font.face.get_table_script_tags(table):
            raise ValueError(f"Missing Khmer script in {table}")
    for cp in sorted(REQUIRED):
        gid = font.get_nominal_glyph(cp)
        if not gid:
            raise ValueError(f"Missing Khmer U+{cp:04X}")
        if cp in (0x17B4, 0x17B5, 0x17D2):  # Inherent vowels and coeng
            continue
        box = font.get_glyph_extents(gid)
        if not box or not box.width or not box.height:
            raise ValueError(f"Blank Khmer U+{cp:04X}")
        if not unicodedata.category(chr(cp)).startswith("M") and font.get_glyph_h_advance(gid) <= 0:
            raise ValueError(f"Missing Khmer advance for U+{cp:04X}")

    for text in ("សួស្តី", "ភាសាខ្មែរ", "ភ្នំពេញ", "កម្ពុជា", "ស្ត្រី", "អក្សរ", "ច្រើន", "ប្រាក់"):
        shape(font, text)
    for cp in range(0x1780, 0x17A3):
        shape(font, "ក្" + chr(cp))
    check_stack(font, "កុំ", above=1, below=1)
    check_stack(font, "ខ្ម", above=0, below=1)
    check_stack(font, "ខ្ញុំ", above=1, below=2)
    check_stack(font, "ស៊ី", above=1, below=1)
    check_stack(font, "ញ៊ាំ", above=1, below=1, base_text="ញា")

    # Pre-base E and subscript RO must precede KA. OO adds both vowel halves.
    ka = font.get_nominal_glyph(0x1780)
    for text in ("កេ", "ក្រ"):
        run = shape(font, text)
        if run[-1][0] != ka or not any(p.x_advance > 0 for _, p in run[:-1]):
            raise ValueError(f"Missing Khmer reordering in {text!r}")
    widths = [sum(pos.x_advance for _, pos in shape(font, text)) for text in ("កេ", "កា", "កោ")]
    if widths[-1] <= max(widths[:2]):
        raise ValueError("Missing part of the Khmer split vowel in កោ")

    figures = shape(font, "០១២៣៤៥៦៧៨៩៛", tnum=True)
    if len({gid for gid, _ in figures}) != 11 or {p.x_advance for _, p in figures} != {676}:
        raise ValueError("Invalid Khmer tabular digits or riel")
    check_ink(font)


def check_khmer_variation(font):
    # Ink area also catches frozen components in composite glyphs.
    for char in "កខមសអិុ០១᧡":
        area = 0
        for weight in (100, 400, 800):
            font.set_variations({"wght": weight})
            pen = AreaPen()
            font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)), pen)
            if abs(pen.value) <= area:
                raise ValueError(f"Expected heavier Khmer U+{ord(char):04X} at weight {weight}")
            area = abs(pen.value)


# Count contours after taking the union. A broken join introduces an extra
# outline, while a closed counter removes one. AU adds one stroke above AA.
JOINS = {
    "ក": 2, "ខ": 1, "គ": 2, "ង": 2, "ច": 2, "ញ": 3, "ញ្ក": 2,
    "ឌ": 1, "ណ": 2, "ទ": 1, "ន": 1, "ព": 2, "ឝ": 2, "ហ": 1,
}
SPLIT_VOWELS = ("រ្មឿ", "រ្ភឿ", "រ្មៀ", "រ្ភៀ", "វ្មឿ", "វ្ភឿ", "វ្មៀ", "វ្ភៀ")
PROBES = (
    "ទ្រួសត្រាយ", "ទ្រូ", "ខ្រួ", "ខ្រូ", "សេរីនៃ", "សេរី\u200bនៃ",
    "វិរិយៈ", "វិរីយភាព", "វិវិ", "រិរិ", "រីនែ", "ឲ្យ", "ញ្រ", "ឡ្ឡ",
    "ញ្ឡ", "ញ្ឞ", "ឡ្ប", "ឡ្យ", "ឡ្ស", "ខ្ញុំ", "ញ៊ាំ",
    "(សេរី)", "(រី)", "(រឺ)", "(វី)", "“រ៊”", "(រ៏)", "{រឺ}", ",ភ្នំពេញ", ";ភាសា",
) + SPLIT_VOWELS


def check_ink(font, *, all_pairs=False):
    # Work on the final outlines with the actual GSUB and GPOS results.
    # The bounds alone overlap even when curved strokes have ample clearance.
    def draw(gid):
        path = pathops.Path()
        font.draw_glyph_with_pen(gid, path.getPen())
        return path

    for base, expected in JOINS.items():
        for above, vowel in enumerate("ាៅ"):
            text = base + vowel
            run = shape(font, text, liga=False)
            # NYO with a subscript uses a different base. Its subscript
            # follows the joined glyph, after the reordered vowel prefix.
            if len(run) != 1 + above + ("្" in base):
                raise ValueError(f"Missing Khmer vowel ligature in {text}")
            path = draw(run[above][0])
            path.simplify()
            if len(list(path.contours)) != expected + above:
                raise ValueError(f"Broken vowel join or closed counter in {text}")

    # Lighter weights can lose the dist lookup without a visible collision.
    # The right vowel needs extra advance as well as a matching shift so
    # it keeps the same space before the following syllable.
    for text in SPLIT_VOWELS:
        _, placed = shape(font, text)[-1]
        _, plain = shape(font, text, dist=False)[-1]
        shift = placed.x_offset - plain.x_offset
        if shift <= 0 or placed.x_advance - plain.x_advance != shift:
            raise ValueError(f"Missing Khmer split-vowel spacing in {text!r}")

    # A layout engine can split off adjacent punctuation into a Latin run.
    # Both sides need clearance even when the shaper only sees the syllable.
    for text in ("រី", "វិ"):
        (_, placed), (_, mark) = shape(font, text)
        (_, plain), _ = shape(font, text, dist=False)
        left = placed.x_offset - plain.x_offset
        right = placed.x_advance - plain.x_advance - left
        if min(left, right) <= 0 or mark.x_advance:
            raise ValueError(f"Missing Khmer run-boundary spacing in {text!r}")
    def positions(text, enabled):
        return [(g, p.x_offset, p.x_advance) for g, p in shape(font, text, dist=enabled)]

    for text in ("ករិក", "កវិក", "កភក", "កភាក"):
        if positions(text, True) != positions(text, False):
            raise ValueError(f"Unwanted spacing inside Khmer text in {text!r}")

    samples = list(PROBES)
    if font.get_nominal_glyph(0x12000):  # Main multilingual edition
        # Exercise both joined RO + AA and unjoined RO. The opening or
        # closing parenthesis may be shaped in a separate run, so also
        # check the advance of the isolated syllable without punctuation.
        for text in ("រ៉្វា", "រ្វា", "រ្វ", "រួ", "ហឺរីរ៉ូ"):
            on, off = positions(text, True), positions(text, False)
            if sum(p[2] for p in on) <= sum(p[2] for p in off):
                raise ValueError(f"Missing Khmer contextual spacing in {text!r}")
            samples.append("(" + text + ")")
        for text in ("ករ៉្វាក", "ករ្វក", "ករួក"):
            if positions(text, True) != positions(text, False):
                raise ValueError(f"Unexpected Khmer boundary spacing in {text!r}")
    if all_pairs:
        letters = [chr(cp) for cp in range(0x1780, 0x17A3)]
        samples.extend(a + "្" + b for a in letters for b in letters)
    for text in samples:
        previous = []
        x = 0
        for gid, pos in shape(font, text):
            path = draw(gid).transform(translateX=x + pos.x_offset, translateY=pos.y_offset)
            x += pos.x_advance
            if not len(path):
                continue  # ZWSP shapes to an invisible glyph.
            left, bottom, right, top = path.bounds
            for other in previous:
                l, b, r, t = other.bounds
                if left >= r or right <= l or bottom >= t or top <= b:
                    continue
                overlap = pathops.op(path, other, pathops.PathOp.INTERSECTION)
                if abs(overlap.area) > 1:
                    raise ValueError(f"Overlapping Khmer glyphs in {text!r}")
            previous.append(path)


def proof_file(path, weight, *, quick=False):
    if path.suffix == ".woff2":
        with TemporaryDirectory() as folder:
            decoded = Path(folder) / "web.ttf"
            result = ots.sanitize(str(path), str(decoded), capture_output=True)
            if result.returncode:
                raise ValueError(f"Cannot decode {path.name}")
            font = hb.Font(hb.Face(decoded.read_bytes()))
    else:
        font = hb.Font(hb.Face(path.read_bytes()))
    masters = (100, 400, 800)
    weights = masters if quick else range(100, 801, 10)
    for w in ([weight] if weight else weights):
        if weight is None:
            font.set_variations({"wght": w})
        try:
            oe = font.get_nominal_glyph(0x17BE)
            if not oe or font.get_glyph_h_advance(oe) <= 0:
                raise ValueError("Zero-width unsplit Khmer vowel OE")
            check_ink(font, all_pairs=not quick and weight is None and w in masters)
        except ValueError as exc:
            raise ValueError(f"{path.name} at {w}: {exc}") from exc


if __name__ == "__main__":
    from check import files

    parser = argparse.ArgumentParser(description="Verify Khmer joins and stacked glyphs in release files")
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    paths = list(files(args.variable_only))
    for rel, _, weight in paths:
        proof_file(args.fonts / rel, weight)
    print(f"Checked Khmer joins and mark collisions in {len(paths)} files at 71 variable weights.")
