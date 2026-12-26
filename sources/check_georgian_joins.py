"""Check the visible joins, counters and tails of the modern Georgian alphabet."""

import argparse
from math import atan2, radians
from pathlib import Path

import pathops

from check import ROOT, files, load_font
from check_georgian import MKHEDRULI, MTAVRULI, expected_contours

LETTERS = MKHEDRULI + MTAVRULI


def check_steps(contour, char):
    """A shelf has two abrupt, opposite turns on a very short straight."""
    segments = []
    for verb, points in contour:
        if verb == pathops.PathVerb.MOVE:
            start = last = complex(*points[0])
            continue
        end = start if verb == pathops.PathVerb.CLOSE else complex(*points[-1])
        if last != end:
            chord = end - last
            if len(points) > 1:
                incoming = complex(*points[0]) - last or chord
                outgoing = end - complex(*points[-2]) or chord
            else:
                incoming = outgoing = chord
            segments.append((incoming, outgoing, chord if len(points) <= 1 else None, last))
        last = end
    for i, (_, _, line, point) in enumerate(segments):
        if line is None or not .01 < abs(line) < 15:
            continue
        before = line / segments[i-1][1]
        after = segments[(i+1) % len(segments)][0] / line
        a, b = atan2(before.imag, before.real), atan2(after.imag, after.real)
        if a*b < 0 and min(abs(a), abs(b)) > radians(35):
            raise ValueError(f"Step in {char} at ({point.real:.2f}, {point.imag:.2f}), "
                             f"length {abs(line):.2f}")


def check_capital_char(outline, contours):
    """Check both the enclosed counter and the lower opening of Ჭ."""
    _, bottom, _, top = min(contours, key=lambda c: c.area).bounds
    if top - bottom < 105:
        raise ValueError("Cramped counter in Ჭ")
    # Expand the ink by 20 units on either side. A gap under 40 units
    # closes and adds a second counter below the crossbar.
    stroke = pathops.Path(outline)
    stroke.stroke(40, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    stroke.convertConicsToQuads(.2)
    expanded = pathops.op(outline, stroke, pathops.PathOp.UNION)
    if sum(c.area > 100 for c in expanded.contours) != 2:
        raise ValueError("Insufficient clearance under the bowl in Ჭ")


def horizontal_edges(path):
    """Measure the visible edges after union, including implicit closing lines."""
    for verb, points in path:
        if verb == pathops.PathVerb.MOVE:
            start = previous = points[0]
            continue
        end = start if verb == pathops.PathVerb.CLOSE else points[-1]
        if verb in (pathops.PathVerb.LINE, pathops.PathVerb.CLOSE) and abs(end[1] - previous[1]) < .01:
            yield end[1], abs(end[0] - previous[0])
        previous = end


def check_join(font, char):
    gid = font.get_nominal_glyph(ord(char))
    if not gid:
        raise ValueError(f"Missing {char}")
    outline = pathops.Path()
    font.draw_glyph_with_pen(gid, outline.getPen())
    outline.simplify()
    letter = char.lower()
    contours = list(outline.contours)
    if len(contours) != expected_contours(char):
        raise ValueError(f"Broken join or counter in {char}")
    for contour in contours:
        check_steps(contour, char)
    if char == "Ჭ":
        check_capital_char(outline, contours)
    if letter not in "დლღჩ":
        return

    # Horizontal cuts stay horizontal under the 9° shear. Check in Sora's
    # 1000-unit design space, independent of glyph IDs and contour order.
    edges = list(horizontal_edges(outline))
    if letter in "დჩ":
        # Neither the inside of don's right bowl nor chin's shoulder
        # should contain a shelf left by the end of the joining stroke.
        # Chin joins the stem at 46% of the arch height. Its rounded
        # crown can legitimately include a flat tangent in static CFF.
        bottom = 330 if char == "Დ" else 100
        top = 335 if letter == "ჩ" else 750
        if any(bottom < y < top and width > 1 for y, width in edges):
            raise ValueError(f"Step at the join in {char}")
    if letter in "დლღ":
        # The upper edge of the return is visible to the left of the
        # arch. The other horizontal cut lies below this band.
        low, high = (195, 270) if char.isupper() else (-32, 12)
        exposed = max((width for y, width in edges if low <= y <= high), default=0)
        if exposed < 65:
            raise ValueError(f"Short tail tip in {char} ({exposed:.1f} units)")


def check_file(path):
    font = load_font(path)
    weights = range(100, 801) if font.face.axis_infos else [None]
    for weight in weights:
        if weight is not None:
            font.set_variations({"wght": weight})
        for char in LETTERS:
            try:
                check_join(font, char)
            except ValueError as error:
                raise ValueError(f"{path} at {weight}: {error}") from error
    return len(weights) * len(LETTERS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts", help="font file or build directory")
    args = parser.parse_args()
    paths = [args.fonts] if args.fonts.is_file() else [args.fonts / rel for rel, _, _ in files()]
    count = sum(check_file(path) for path in paths)
    print(f"Checked {count:,} Georgian letter shapes in {len(paths)} files.")
