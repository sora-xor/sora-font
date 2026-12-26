"""Check native Egyptian damage masks and continuous losses in desktop and web fonts."""

import argparse
from math import radians, tan
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
import pathops
import uharfbuzz as hb
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

VERTICAL, HORIZONTAL = "\U00013430", "\U00013431"
LOST, EXPAND = "\U00013443", "\ufe00"
CELL = 740


def shape(font, text, direction):
    """Return the absolute origins of visible glyphs, ignoring transparent controls."""
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.script = "Egyp"
    buffer.direction = direction
    hb.shape(font, buffer)
    visible = []
    x = 0
    for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions):
        if not info.codepoint:
            raise ValueError(f"Missing glyph in {text!r}")
        box = font.get_glyph_extents(info.codepoint)
        if box and box.height:
            visible.append((info.codepoint, x + pos.x_offset, pos.y_offset))
        x += pos.x_advance
    return visible, x


def outline(font, glyph):
    gid, x, y = glyph
    path = pathops.Path()
    font.draw_glyph_with_pen(gid, TransformPen(path.getPen(), (1, 0, 0, 1, x, y)))
    return path


def quarters(ink, cx, cy, width, height, direction):
    """Identify painted quarters from real contours, including nonrectangular masks."""
    # Ignore two units along the axes for composite and anchor rounding.
    left, bottom, right, top = ink.bounds
    if (max(cx - left, right - cx) > width / 2 + 2
            or max(cy - bottom, top - cy) > height / 2 + 2):
        raise ValueError(f"Hatching {ink.bounds} spills outside {width}×{height} at {(cx, cy)}")
    mask = 0
    for bit in range(4):
        # The low two bits denote the start side in logical reading order.
        dx = -1 if (bit < 2) == (direction == "ltr") else 1
        dy = -1 if bit % 2 else 1
        x0, x1 = cx + 2 * dx, cx + width / 2 * dx
        y0, y1 = cy + 2 * dy, cy + height / 2 * dy
        quarter = pathops.Path()
        quarter.moveTo(x0, y0)
        quarter.lineTo(x1, y0)
        quarter.lineTo(x1, y1)
        quarter.lineTo(x0, y1)
        quarter.close()
        if pathops.op(ink, quarter, pathops.PathOp.INTERSECTION).area:
            mask |= 1 << bit
    return mask


def check_damage(font, direction, italic):
    # Use different shapes in each position. Neighbours detect attachment to a
    # preceding ungrouped sign and any shift of the following text.
    for joiner, signs in ((VERTICAL, "𓀀𓉐"), (HORIZONTAL, "𓀀𓉐"), ("", "𓏤")):
        text = joiner.join(signs)
        width = CELL if joiner else font.get_glyph_h_advance(font.get_nominal_glyph(ord(signs)))
        for neighbour in ("", "𓅓", "𓀀" + VERTICAL + "𓉐"):
            original, advance = shape(font, neighbour + text + neighbour, direction)
            adjacent, offset = shape(font, neighbour, direction) if neighbour else ([], 0)
            if advance != width + 2 * offset or len(original) != len(signs) + 2 * len(adjacent):
                raise ValueError(f"Incorrect unmarked group {text!r}")
            for index in range(len(signs)):
                visual = index if direction == "ltr" else len(signs) - 1 - index
                target = outline(font, original[len(adjacent) + visual])
                cx, cy = offset + width / 2, 365
                if joiner == VERTICAL:
                    cy += 185 if index == 0 else -185
                    if italic:
                        cx += round(tan(radians(9)) * (cy - 365))
                if joiner == HORIZONTAL:
                    cx += 185 if visual else -185
                slot = (370 if joiner == HORIZONTAL else width, 370 if joiner == VERTICAL else 740)
                for mask in range(1, 16):
                    marked = list(signs)
                    marked[index] += chr(0x13446 + mask)
                    sample = neighbour + joiner.join(marked) + neighbour
                    glyphs, total = shape(font, sample, direction)
                    marks = [g for g in glyphs if g not in original]
                    if (total != advance or len(marks) != 1
                            or [g for g in glyphs if g in original] != original):
                        raise ValueError(f"Damage changed signs, neighbours or advance in {sample!r}")
                    hatch = outline(font, marks[0])
                    try:
                        painted = quarters(hatch, cx, cy, *slot, direction)
                    except ValueError as error:
                        raise ValueError(f"{sample!r}: {error}") from error
                    if painted != mask:
                        raise ValueError(f"{sample!r}: expected mask {mask:04b}, got {painted:04b}")
                    if mask == 15:
                        x0, y0, x1, y1 = hatch.bounds
                        if abs((x0 + x1) / 2 - cx) > 2 or abs((y0 + y1) / 2 - cy) > 2:
                            raise ValueError(f"Off-centre full mask in {sample!r}")
                        if not pathops.op(target, hatch, pathops.PathOp.INTERSECTION).area:
                            raise ValueError(f"Hatching misses its sign in {sample!r}")


def check_losses(font, direction):
    # Neither ordinary losses nor the four standardized expanded forms
    # need a joiner between neighbouring quadrats.
    for cp in range(0x13443, 0x13447):
        for selector in ("", EXPAND):
            text = (chr(cp) + selector) * 2
            glyphs, width = shape(font, text, direction)
            if len(glyphs) != 2 or width != (740 if cp in (0x13444, 0x13445) else 1480):
                raise ValueError(f"Wrong loss advance in {text!r}")
            a, b = (outline(font, g).bounds for g in glyphs)
            gap = b[0] - a[2]
            if (selector and abs(gap) > 1) or (not selector and gap <= 0):
                raise ValueError(f"Incorrect gap of {gap} in {text!r}")

    for joiner in (HORIZONTAL, VERTICAL):
        text = LOST + joiner + LOST
        glyphs, width = shape(font, text, direction)
        if len(glyphs) != 2 or width != CELL:
            raise ValueError(f"Invalid ordinary loss group {text!r}")
        axis = 0 if joiner == HORIZONTAL else 1
        a, b = sorted((outline(font, g).bounds for g in glyphs), key=lambda box: box[axis])
        if a[axis + 2] >= b[axis]:
            raise ValueError(f"Ordinary losses touch in {text!r}")

    # Two adjacent quadrats expose both an internal seam and a broken
    # connection at a cell boundary. Check the full rectangles in both slants.
    for rows, cols in ((1, 2), (2, 1), (2, 2), (1, 3), (3, 1), (3, 3)):
        row = HORIZONTAL.join([LOST + EXPAND] * cols)
        text = VERTICAL.join([row] * rows) * 2
        glyphs, width = shape(font, text, direction)
        if width != 2 * CELL or len(glyphs) != 2 * rows * cols:
            raise ValueError(f"Expanded {rows}×{cols} group broke apart")
        for i, glyph in enumerate(glyphs if direction == "ltr" else reversed(glyphs)):
            cell, local = divmod(i, rows * cols)
            row_index, col = divmod(local, cols)
            col = cell * cols + col
            if direction == "rtl":
                col = 2 * cols - 1 - col
            expected = (col * CELL / cols, 735 - (row_index + 1) * CELL / rows,
                        (col + 1) * CELL / cols, 735 - row_index * CELL / rows)
            path = outline(font, glyph)
            x0, y0, x1, y1 = path.bounds
            if (any(abs(a - b) > 1 for a, b in zip(path.bounds, expected))
                    or abs(abs(path.area) - (x1 - x0) * (y1 - y0)) > 1):
                raise ValueError(f"Expanded {rows}×{cols} loss {i} has {path.bounds}, expected {expected}")


def check_circles(font, direction):
    # The Mac shaper injects placeholders. A circle actually in the input
    # must still display, both on its own and among Egyptian signs.
    circle, width = shape(font, "◌", direction)
    if len(circle) != 1 or width <= 0:
        raise ValueError("A typed dotted circle disappeared")
    run, total = shape(font, "𓀀◌𓀀", direction)
    pair, advance = shape(font, "𓀀𓀀", direction)
    if (len(run) != 3 or run[1][0] != circle[0][0] or total != advance + width
            or [run[0][0], run[-1][0]] != [g[0] for g in pair]):
        raise ValueError("A typed circle changed adjacent Egyptian signs")


def check_font(path):
    with TemporaryDirectory() as temp:
        if path.suffix.lower() == ".woff2":
            decoded = Path(temp) / "decoded.ttf"
            ots.sanitize(str(path), str(decoded), capture_output=True, check=True)
            path = decoded
        with TTFont(path, lazy=True) as sfnt:
            italic = bool(sfnt["head"].macStyle & 2)
        face = hb.Face(path.read_bytes())
    font = hb.Font(face)
    for weight in (100, 400, 800) if face.axis_infos else (None,):
        if weight:
            font.set_variations({"wght": weight})
        for direction in ("ltr", "rtl"):
            try:
                check_circles(font, direction)
                check_damage(font, direction, italic)
                check_losses(font, direction)
            except ValueError as error:
                raise ValueError(f"{direction}, weight {weight or 'static'}: {error}") from error


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, nargs="+")
    for path in parser.parse_args().fonts:
        try:
            check_font(path)
        except Exception as error:
            raise RuntimeError(f"{path}: {error}") from error
        print(f"Passed {path.name} (damage quarters, neighbours and continuous losses)")
