"""Check coverage, shaping and weights in static or variable Sora Egyptian TTFs and WOFF2s."""

import argparse
from itertools import pairwise
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
import uharfbuzz as hb
from check import check_currency
from check_egyptian_latin import check_transliteration
from extensions.egyptian_variants import ROTATIONS
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib import TTFont

# Keep the expected Unicode repertoire independent of the outline source.
SIGNS = (*range(0x13000, 0x13430), *range(0x13460, 0x143FB))
SAMPLE = "𓁹𓂀𓂋𓄿𓅓𓅱𓆣𓇯𓇳𓇼𓇽𓈖𓈗𓈙𓉐𓊖𓊪𓋹𓎟𓏏𓏤𓏭𓏮𓐍𓀀\U00013460\U000143FA"
VERTICAL, HORIZONTAL, MIRROR = "\U00013430", "\U00013431", "\U00013440"


def check_coverage(font):
    seen = set()
    for cp in SIGNS:
        gid = font.get_nominal_glyph(cp)
        if not gid or gid in seen:
            raise ValueError(f"Missing or shared Egyptian glyph U+{cp:X}")
        seen.add(gid)
        box = font.get_glyph_extents(gid)
        if not box or box.width <= 0 or box.height >= 0 or font.get_glyph_h_advance(gid) <= 0:
            raise ValueError(f"Blank sign or invalid advance U+{cp:X}")
        if box.y_bearing > 970 or box.y_bearing + box.height < -290:
            raise ValueError(f"Sign U+{cp:X} exceeds Sora's line metrics")
    for a, b in ((0x133E6, 0x133FC), (0x143DF, 0x143E0)):
        if font.get_glyph_extents(font.get_nominal_glyph(a)) == font.get_glyph_extents(font.get_nominal_glyph(b)):
            raise ValueError(f"Indistinguishable signs U+{a:X} and U+{b:X}")
    for cp in range(0x13430, 0x13456):
        if not font.get_nominal_glyph(cp):
            raise ValueError(f"Missing control U+{cp:X}")
    for control in (VERTICAL, HORIZONTAL, MIRROR):
        gid = font.get_nominal_glyph(ord(control))
        box = font.get_glyph_extents(gid) if gid else None
        if not gid or font.get_glyph_h_advance(gid) or (box and (box.width or box.height)):
            raise ValueError(f"Missing or visible control U+{ord(control):X}")


def shape(font, text, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    run = [(i.codepoint, p.x_advance) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    if not run or any(not gid for gid, _ in run):
        raise ValueError(f"Shaping failed for {text!r}")
    return run


def ink(font, gid):
    pen = AreaPen()
    font.draw_glyph_with_pen(gid, pen)
    return pen.value


def positions(font, text, direction="ltr"):
    """Return absolute ink positions for a run, in visual order."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.script = "Egyp"
    buf.direction = direction
    hb.shape(font, buf)
    result = []
    x = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if not info.codepoint:
            raise ValueError(f"Missing sign in {text!r}")
        box = font.get_glyph_extents(info.codepoint)
        if box and box.height:
            left = x + pos.x_offset + box.x_bearing
            top = pos.y_offset + box.y_bearing
            result.append((info.codepoint, left, top + box.height, left + box.width, top))
        x += pos.x_advance
    return result, x


def check_stacks(font):
    # Layout classes may tighten spacing for two short signs. Check all
    # signs in both directions and test a mixed-height pair independently.
    for direction in ("ltr", "rtl"):
        for cp, advance in ((0x13441, 740), (0x13442, 370)):
            for blank in (chr(cp), chr(cp) + MIRROR):
                if positions(font, blank, direction) != ([], advance):
                    raise ValueError(f"Visible or mis-sized Egyptian blank U+{cp:X}")
                lower, width = positions(font, blank + VERTICAL + "𓀀", direction)
                upper, other_width = positions(font, "𓀀" + VERTICAL + blank, direction)
                if (width != 740 or other_width != 740 or len(lower) != 1
                        or len(upper) != 1 or lower[0][4] >= upper[0][2]):
                    raise ValueError(f"Incorrect blank row U+{cp:X} in {direction}")
        for start in range(0, len(SIGNS), 128):
            group = SIGNS[start:start + 128]
            text = "".join(chr(cp) + VERTICAL + chr(cp) for cp in group)
            placed, advance = positions(font, text, direction)
            if advance != 740 * len(group) or len(placed) != 2 * len(group):
                raise ValueError(f"Incorrect stack advance near U+{group[0]:X}")
            for i in range(len(group)):
                first, second = placed[2*i:2*i + 2]
                upper, lower = (first, second) if direction == "ltr" else (second, first)
                if upper[2] <= lower[4] or upper[4] > 970 or lower[2] < -290:
                    raise ValueError(f"Stack collision or reversal near U+{group[0]:X}")
                for _, left, _, right, _ in (upper, lower):
                    if abs((left + right) / 2 - (i + .5) * 740) > 120:
                        raise ValueError(f"Off-center stack near U+{group[0]:X}")
        for text, count in (("𓀀𓐰𓉐", 2), ("𓀀𓑀𓐰𓉐", 2), ("𓈖𓐰𓈖𓐰𓈖", 3)):
            placed, width = positions(font, text, direction)
            logical = placed if direction == "ltr" else placed[::-1]
            if width != 740 or len(logical) != count or any(
                    a[2] <= b[4] for a, b in pairwise(logical)):
                raise ValueError(f"Invalid {direction} rows in {text}")
            if count == 3 and any(box[3] - box[1] < 500 for box in logical):
                raise ValueError("Shallow water signs should fill their rows")
        grid, width = positions(font, "𓇓𓐱𓆤𓐰𓏏𓐱𓏏", direction)
        if direction == "rtl":
            grid.reverse()
        if len(grid) != 4 or width != 740 or min(b[2] for b in grid[:2]) <= max(b[4] for b in grid[2:]):
            raise ValueError("Incorrect row precedence")
        for a, b in (grid[:2], grid[2:]):
            if not (a[3] < b[1] if direction == "ltr" else b[3] < a[1]):
                raise ValueError("Horizontal order or spacing is incorrect")
        # Explicit segments put a column of two signs beside another column.
        # The USE shaper may split these at a segment delimiter in RTL.
        column = "𓐷𓀀𓐰𓉐𓐸"
        for first, last in ((column, "𓅓"), ("𓅓", column), (column, column)):
            placed, width = positions(font, first + HORIZONTAL + last, direction)
            if direction == "rtl":
                placed.reverse()
            split = 2 if first == column else 1
            if width != 740 or len(placed) != split + (2 if last == column else 1):
                raise ValueError(f"Split Egyptian columns in {direction}")
            for cells, is_left in ((placed[:split], direction == "ltr"),
                                   (placed[split:], direction == "rtl")):
                if len(cells) == 2 and cells[0][2] <= cells[1][4]:
                    raise ValueError("Incorrect order within a grouped column")
                if any(((box[1] + box[3]) / 2 < 370) != is_left for box in cells):
                    raise ValueError("Incorrect grouped column position")
        for control in (0x13432, 0x13433, 0x13434, 0x13435, 0x13436, 0x13439, 0x1343A, 0x1343B):
            placed, width = positions(font, "𓄂" + chr(control) + "𓏏", direction)
            if len(placed) != 2 or width != 740:
                raise ValueError(f"Missing insertion or overlay U+{control:X}")
        marked, width = positions(font, "𓀀𓑇", direction)
        if len(marked) != 2 or width != font.get_glyph_h_advance(font.get_nominal_glyph(0x13000)):
            raise ValueError("Damage marks must not add width")

    for start in range(0, len(SIGNS), 128):
        text = "".join(chr(cp) for cp in SIGNS[start:start + 128])
        mirrored = shape(font, "".join(c + MIRROR for c in text))
        if len(mirrored) != 2 * len(text):
            raise ValueError("Incomplete reflection")
        for (base, width), (flip, advance), (_, tail) in zip(shape(font, text), mirrored[::2], mirrored[1::2]):
            if base == flip or width != advance or tail:
                raise ValueError("Invalid reflection advance")
    flipped, _ = positions(font, "𓅓𓑀")
    rtl, _ = positions(font, "𓅓", "rtl")
    restored, _ = positions(font, "𓅓𓑀", "rtl")
    if flipped != rtl or restored != positions(font, "𓅓")[0]:
        raise ValueError("Direction and explicit mirror failed to cancel")


def check_variants(font):
    rotations = [(cp, selector) for selector, _, signs in ROTATIONS for cp in signs]
    sequences = rotations + [(cp, 0xFE00) for cp in range(0x13443, 0x13447)]
    if len(set(sequences)) != 146:
        raise ValueError("Unexpected number of Egyptian variation sequences")
    for cp, selector in sequences:
        gid = font.get_variation_glyph(cp, selector)
        if not gid or gid == font.get_nominal_glyph(cp):
            raise ValueError(f"Missing alternate U+{cp:X} U+{selector:X}")
        run = shape(font, chr(cp) + chr(selector))
        if len(run) != 1 or run[0][0] != gid or not font.get_glyph_extents(gid).height:
            raise ValueError(f"Unusable alternate U+{cp:X} U+{selector:X}")


def check_parity(variable_path, static_paths):
    """Compare standalone, reflected and grouped ink within quantization error."""
    variable = hb.Font(hb.Face(variable_path.read_bytes()))
    for path in static_paths:
        static = hb.Font(hb.Face(path.read_bytes()))
        weight = TTFont(path, lazy=True)["OS/2"].usWeightClass
        variable.set_variations({"wght": weight})
        for start in range(0, len(SIGNS), 128):
            group = SIGNS[start:start + 128]
            for template in ("{}", "{}𓑀", "{}𓐰{}", "{}𓐱{}"):
                text = "".join(template.format(chr(cp), chr(cp)) for cp in group)
                a, adv_a = positions(variable, text)
                b, adv_b = positions(static, text)
                if adv_a != adv_b or len(a) != len(b):
                    raise ValueError(f"Width mismatch at {weight} near U+{group[0]:X}")
                for i, (va, vb) in enumerate(zip(a, b)):
                    if max(abs(x - y) for x, y in zip(va[1:], vb[1:])) > 2:
                        cp = group[i // template.count("{}")]
                        raise ValueError(f"Bounds mismatch at {weight} U+{cp:X}: {va}, {vb}")


def check_layout(font):
    plain = shape(font, SAMPLE)
    if [gid for gid, _ in plain] != [font.get_nominal_glyph(ord(c)) for c in SAMPLE]:
        raise ValueError("Unexpected substitution in plain Egyptian text")
    for pair in ("AV", "To"):
        if shape(font, pair) == shape(font, pair, kern=False):
            raise ValueError(f"Missing kerning for {pair}")
    if shape(font, "AV" + SAMPLE + "To") != shape(font, "AV") + plain + shape(font, "To"):
        raise ValueError("Mixed English and Egyptian text changed glyphs or spacing")

    check_stacks(font)
    for a, b in (("𓂋", "𓈖"), ("𓀀", SAMPLE[-2])):
        (left, right), advance = positions(font, a + HORIZONTAL + b)
        if advance != 740 or left[3] >= right[1]:
            raise ValueError(f"Broken horizontal join for {a} and {b}")

    (base, width), = shape(font, "𓀀")
    (mirror, advance), (_, gap) = shape(font, "𓀀" + MIRROR)
    # Reflected drawings must retain canonical winding, area and advance.
    if gap or width != advance or not isclose(ink(font, base), ink(font, mirror), rel_tol=.01):
        raise ValueError("Incorrect Egyptian mirror substitution")


def check_font(path):
    # OTS can strip metadata. Check it in the original before decompression.
    with TTFont(path, lazy=True) as source:
        if path.suffix.lower() == ".ttf":
            names = source.getGlyphOrder()
            if (source["post"].formatType != 2 or len(set(names)) != len(names)
                    or any(source.getBestCmap().get(cp) != f"u{cp:05X}" or
                           f"u{cp:05X}.m" not in source.getReverseGlyphMap() for cp in SIGNS)):
                raise ValueError("Missing PostScript names for Egyptian signs or reflections")
        cover_face = "fvar" not in source and source["head"].fontRevision == 2.0
        if "meta" not in source or "Egyp" not in source["meta"].data.get("slng", "").replace(",", " ").split():
            raise ValueError("Missing Egyp in supported scripts")
    with TemporaryDirectory() as temp:
        sfnt = Path(temp) / "sanitized.ttf"
        result = ots.sanitize(str(path), str(sfnt), capture_output=True)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors="replace"))
        face = hb.Face((sfnt if path.suffix.lower() == ".woff2" else path).read_bytes())
    family = (face.get_name(hb.OTNameIdPredefined.TYPOGRAPHIC_FAMILY)
              or face.get_name(hb.OTNameIdPredefined.FONT_FAMILY))
    expected = "Sora Egyptian Cover" if cover_face else "Sora Egyptian"
    if family != expected or face.upem != 1000 or "egyp" not in face.get_table_script_tags("GSUB"):
        raise ValueError(f"Unexpected family, em or GSUB scripts for {family}")
    axes = [(a.tag, a.min_value, a.default_value, a.max_value) for a in face.axis_infos]
    if axes and axes != [("wght", 100, 400, 800)]:
        raise ValueError(f"Unexpected variation axes {axes}")

    font = hb.Font(face)
    areas = {}
    for weight in (100, 400, 800) if axes else (None,):
        if weight:
            font.set_variations({"wght": weight})
        if cover_face:
            # The two Sora 2.000 whitepaper originals predate the 2.100 currencies.
            figures = shape(font, "£$¢€¥", tnum=True)
            if len({gid for gid, _ in figures}) != 5 or any(w != 676 for _, w in figures):
                raise ValueError("Incorrect Sora 2.000 tabular currencies")
        else:
            check_currency(font)
        check_coverage(font)
        check_transliteration(font)
        check_variants(font)
        check_layout(font)
        for char in SAMPLE:
            area = abs(ink(font, font.get_nominal_glyph(ord(char))))
            if area <= areas.get(char, 0):
                raise ValueError(f"Expected more ink in {char} at weight {weight}")
            areas[char] = area


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, nargs="+")
    paths = parser.parse_args().fonts
    for path in paths:
        try:
            check_font(path)
        except Exception as error:
            raise RuntimeError(f"{path}: {error}") from error
        print(f"Passed {path.name} ({len(SIGNS):,} signs, joins, mirroring, Latin spacing and ink)")

    upright = next((p for p in paths if p.name == "SoraEgyptian[wght].ttf"), None)
    static = [p for p in paths if p.suffix == ".ttf" and "[" not in p.name]
    if upright and static:
        check_parity(upright, static)
        print("Passed static and variable bounds and advance comparison")


if __name__ == "__main__":
    main()
