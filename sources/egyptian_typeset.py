"""Compose horizontal Egyptian hieroglyphic text as a self-contained SVG.

Parse the grouping rules in Unicode §11.4 before positioning the outlines.
Keep coordinates in logical reading order until the last transform, so an RTL
line reflects both insertions and rotations but never reverses vertical order.
"""

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.misc.transform import Identity, Transform
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont, TTLibError

VJ, HJ, OVERLAY = 0x13430, 0x13431, 0x13436
SEGMENT, ENCLOSURE, WALL = 0x13437, 0x1343C, 0x1343E
MIRROR, EXPAND = 0x13440, 0xFE00
# In reading order, 0 is the start/top and 1 the end/bottom.
ANCHORS = {
    0x13432: (0, 0), 0x13433: (0, 1), 0x13434: (1, 0), 0x13435: (1, 1),
    0x13439: (.5, .5), 0x1343A: (.5, 0), 0x1343B: (.5, 1),
}
START_CAPS = {0x13258, 0x13259, 0x1325A, 0x13378, 0x13379, 0x1342F}
END_CAPS = {0x1325B, 0x1325C, 0x1325D, 0x1337A, 0x1337B}
WALL_START = {0x13286, 0x13288}
WALL_END = {0x13287, 0x13289}
LEFT = set(map(ord, "[⸢⟨{⟦⟪"))
RIGHT = set(map(ord, "]⸣⟩}⟧⟫"))
CELL = 800
GAP = 70
HORIZONTAL = ("left", "right")
VERTICAL = ("top", "bottom")
ALL_EDGES = frozenset(HORIZONTAL + VERTICAL)


@dataclass(frozen=True)
class Part:
    outline: RecordingPen
    matrix: Transform = Identity
    code: int = 0
    shaded: bool = False


@dataclass(frozen=True)
class Box:
    width: float
    height: float
    parts: tuple[Part, ...] = ()
    # Edges where a VS1 lost sign requests continuous shading.
    expanded: frozenset[str] = frozenset()

    def placed(self, x, y, scale=1):
        matrix = Identity.translate(x, y).scale(scale)
        return tuple(Part(p.outline, matrix.transform(p.matrix), p.code, p.shaded)
                     for p in self.parts)

    def fit(self, width, height):
        scale = min(width / self.width, height / self.height)
        return Box(self.width * scale, self.height * scale, self.placed(0, 0, scale),
                   self.expanded)

    def reflected(self):
        matrix = Identity.translate(self.width, 0).scale(-1, 1)
        swap = {"left": "right", "right": "left"}
        return Box(self.width, self.height, tuple(
            Part(p.outline, matrix.transform(p.matrix), p.code, p.shaded) for p in self.parts
        ), frozenset(swap.get(edge, edge) for edge in self.expanded))


def rectangle(x, y, width, height, shaded=False):
    pen = RecordingPen()
    pen.moveTo((x, y))
    pen.lineTo((x + width, y))
    pen.lineTo((x + width, y + height))
    pen.lineTo((x, y + height))
    pen.closePath()
    return Part(pen, shaded=shaded)


def join(boxes, vertical=False, gap=GAP):
    """Align to the optical center of a row or column, preserving proportions."""
    if len(boxes) == 1:
        return boxes[0]
    first, last = VERTICAL if vertical else HORIZONTAL
    # Only the outer members can carry shading onto the next group.
    # Across the join, keep the gap if any member needs ordinary spacing.
    expanded = (boxes[0].expanded & {first}) | (boxes[-1].expanded & {last})
    expanded |= frozenset(edge for edge in (HORIZONTAL if vertical else VERTICAL)
                          if all(edge in b.expanded for b in boxes))
    cross = max(b.width if vertical else b.height for b in boxes)
    length = 0
    parts = []
    for i, box in enumerate(boxes):
        if i and first not in box.expanded and last not in boxes[i - 1].expanded:
            length += gap
        if vertical:
            parts.extend(box.placed((cross - box.width) / 2, length))
            length += box.height
        else:
            parts.extend(box.placed(length, (cross - box.height) / 2))
            length += box.width
    width, height = (cross, length) if vertical else (length, cross)
    return Box(width, height, tuple(parts), expanded)


def overlay(boxes):
    width = max(b.width for b in boxes)
    height = max(b.height for b in boxes)
    return Box(width, height, tuple(p for b in boxes
                                    for p in b.placed((width-b.width)/2, (height-b.height)/2)))


class Silhouette(BasePen):
    """Sample nonzero ink on a small grid for finding open insertion space."""

    def __init__(self, size):
        super().__init__(None)
        self.rows = [[] for _ in range(size)]

    def _moveTo(self, p):
        self.start = self.last = p

    def _lineTo(self, p):
        x0, y0 = self.last
        x1, y1 = self.last = p
        first, last = sorted((math.ceil(y0 - .5), math.ceil(y1 - .5)))
        for y in range(max(0, first), min(last, len(self.rows))):
            x = x0 + (x1 - x0) * (y + .5 - y0) / (y1 - y0)
            self.rows[y].append((x, 1 if y1 > y0 else -1))

    def _qCurveToOne(self, control, end):
        start = self.last
        for i in range(1, 9):
            t = i / 8
            self._lineTo(tuple((1-t)**2 * a + 2*t*(1-t)*b + t*t*c
                               for a, b, c in zip(start, control, end)))

    def _closePath(self):
        self._lineTo(self.start)

    def ink(self):
        for row in self.rows:
            inside = 0
            start = 0
            bits = 0
            for x, direction in sorted(row):
                column = max(0, min(len(self.rows), math.floor(x)))
                if inside:
                    bits |= (1 << (column + 1)) - (1 << start)
                inside += direction
                start = column
            yield bits


def insert(host, child, anchor):
    """Find the largest clear rectangle near the requested corner or center.

    A histogram of consecutive empty cells gives all candidate rectangles in
    linear time in the sample count, including holes enclosed by a contour.
    """
    n = 72
    dx, dy = host.width / n, host.height / n
    rows = [0] * n
    for part in host.parts:
        pen = Silhouette(n)
        matrix = Identity.scale(1 / dx, 1 / dy).transform(part.matrix)
        part.outline.replay(TransformPen(pen, matrix))
        rows = [a | b for a, b in zip(rows, pen.ink())]
    heights = [0] * (n + 1)
    ax, ay = anchor
    best = 0
    for bottom, row in enumerate(rows, start=1):
        stack = []
        for x in range(n + 1):
            if x < n:
                heights[x] = 0 if row & (1 << x) else heights[x] + 1
            left = x
            while stack and stack[-1][1] > heights[x]:
                left, height = stack.pop()
                if x - left <= 4 or height <= 4:
                    continue
                # Two cells of padding protect the gap against curve sampling.
                width = (x - left - 4) * dx
                room = (height - 4) * dy
                scale = min(width / child.width, room / child.height, 1)
                w, h = child.width * scale, child.height * scale
                px = (left + 2)*dx + (width - w)*ax
                py = (bottom - height + 2)*dy + (room - h)*ay
                if (abs((px + w/2)/host.width - ax) >= .5 or
                        abs((py + h/2)/host.height - ay) >= .5):
                    continue
                distance = math.hypot((px + ax*w)/host.width - ax,
                                      (py + ay*h)/host.height - ay)
                score = scale * max(0, 1 - distance*1.75)
                if score > best:
                    best = score
                    candidate = child.placed(px, py, scale)
            if not stack or stack[-1][1] < heights[x]:
                stack.append((left, heights[x]))
    if not best:
        raise ValueError("No open area at the requested insertion position")
    return Box(host.width, host.height, host.parts + candidate)


def cap(box, start):
    """Cut the terminal at a vertical section through its two hollow bands."""
    if box is None:
        return Box(0, CELL), None
    part, = box.parts
    trim = {0x13378: 110, 0x13286: 205, 0x13287: 205}.get(part.code, 94)
    width = box.width - trim
    cut = width if start else trim
    # Swap axes to sample the two rails, including their stroke thickness.
    section = Silhouette(1)
    matrix = Transform(0, 1, 1, 0, 0, .5 - cut).transform(part.matrix)
    part.outline.replay(TransformPen(section, matrix))
    edges = sorted(y for y, direction in section.rows[0])
    # Ignore projecting battlements outside the rails.
    top = [y for y in edges if y < CELL / 2][-4:]
    bottom = [y for y in edges if y > CELL / 2][:4]
    if len(top) + len(bottom) != 8:
        raise ValueError(f"Cannot locate the enclosure rails of U+{part.code:04X}")
    drawing = RecordingPen()
    part.outline.replay(TransformPen(drawing, part.matrix))
    offset = 0 if start else trim
    for i, (op, points) in enumerate(drawing.value):
        drawing.value[i] = op, tuple(
            (min(width, max(0, p[0] - offset)), p[1]) if p is not None else None
            for p in points
        )
    result = Box(width, CELL, (Part(drawing, code=part.code),))
    return result, top + bottom


def enclose(body, start, end, walled, stroke):
    """Connect explicit end signs. A missing end stays open in damaged text."""
    body = body.fit(body.width, 455 if walled else 505)
    left, first = cap(start, True)
    right, last = cap(end, False)
    span = body.width + 2 * GAP
    x = left.width
    parts = list(body.placed(x + GAP, (CELL - body.height)/2))
    parts.extend(left.parts)
    parts.extend(right.placed(x + span, 0))
    offset = 35 if walled else 0
    band = offset + 2 * stroke + 14
    standard = [offset, offset + stroke, band - stroke, band]
    first = first or last or standard + [CELL - y for y in reversed(standard)]
    last = last or first
    for i in range(0, 8, 2):
        strip = RecordingPen()
        x0, x1 = max(0, x - 5), x + span + min(5, right.width)
        strip.moveTo((x0, first[i]))
        strip.lineTo((x1, last[i]))
        strip.lineTo((x1, last[i + 1]))
        strip.lineTo((x0, first[i + 1]))
        strip.closePath()
        parts.append(Part(strip))
    if walled:
        count = max(1, round(span / 125))
        for i in range(count):
            mid = x + span * (i + .5) / count
            for y in (0, CELL - 47):
                parts.append(rectangle(mid - 28, y, 56, 47))
    return Box(x + span + right.width, CELL, tuple(parts))


class Typeface:
    """Draw only requested glyphs, using the font's own variation mappings."""

    def __init__(self, font, weight=None):
        self.cmap = font.getBestCmap()
        self.variants = {(cp, vs): name for t in font["cmap"].tables if t.format == 14
                         for vs, records in t.uvsDict.items() for cp, name in records}
        self.skew = math.tan(math.radians(-font["post"].italicAngle))
        self.weight = weight if weight is not None else font["OS/2"].usWeightClass
        if "fvar" in font:
            if not 100 <= self.weight <= 800:
                raise ValueError("Weight must be between 100 and 800")
            self.glyphs = font.getGlyphSet(location={"wght": self.weight})
        elif self.weight == font["OS/2"].usWeightClass:
            self.glyphs = font.getGlyphSet()
        else:
            raise ValueError("The requested weight differs from the static font")
        self.cache = {}

    def glyph(self, cp, selector=None):
        if selector is not None and (cp, selector) not in self.variants:
            raise ValueError(f"Unsupported variation U+{cp:04X} U+{selector:04X}")
        name = self.variants.get((cp, selector)) or self.cmap.get(cp)
        if not name:
            raise ValueError(f"Missing glyph U+{cp:04X}")
        if name not in self.cache:
            # Remove the slope before composing. Reapply it after all reflections.
            drawing = DecomposingRecordingPen(self.glyphs)
            self.glyphs[name].draw(drawing)
            matrix = Transform(1, 0, -self.skew, -1, 0, 0)
            bounds = BoundsPen(None)
            drawing.replay(TransformPen(bounds, matrix))
            if not bounds.bounds:
                raise ValueError(f"Empty glyph U+{cp:04X}")
            x0, y0, x1, y1 = bounds.bounds
            matrix = Identity.translate(-x0, -y0).transform(matrix)
            self.cache[name] = Box(x1 - x0, y1 - y0, (Part(drawing, matrix, cp),))
        return self.cache[name]


class Line:
    """Recursive descent in precedence order, with explicit segment scoping."""

    def __init__(self, text, face):
        self.codes = tuple(map(ord, text))
        self.face = face
        self.index = 0

    def peek(self):
        return self.codes[self.index] if self.index < len(self.codes) else -1

    def take(self):
        code = self.peek()
        if code == -1:
            raise ValueError("Expected a sign at the end of the line")
        self.index += 1
        return code

    def sequence(self, end=-1, depth=0):
        if depth > 32:
            raise ValueError("Exceeded 32 nested groups")
        boxes = []
        while self.peek() != end:
            if self.peek() == -1:
                raise ValueError(f"Missing closing U+{end:05X}")
            if self.peek() in (9, 32, 0xA0):
                boxes.append(Box(640 if self.take() == 9 else 185, CELL))
            else:
                boxes.append(self.expression(depth))
        if end != -1:
            self.take()
            if not boxes:
                raise ValueError("Empty segment or enclosure")
        return join(boxes, gap=120) if boxes else Box(0, CELL)

    def expression(self, depth, level=0):
        if level == 3:
            base = self.atom(depth)
            while self.peek() in ANCHORS:
                anchor = ANCHORS[self.take()]
                base = insert(base, self.atom(depth), anchor)
            return base
        operator = (VJ, HJ, OVERLAY)[level]
        boxes = [self.expression(depth, level + 1)]
        while self.peek() == operator:
            self.take()
            boxes.append(self.expression(depth, level + 1))
        if len(boxes) == 1:
            return boxes[0]
        if operator == OVERLAY:
            return overlay(boxes)
        group = join(boxes, vertical=operator == VJ)
        return group.fit(min(group.width, 1100), min(group.height, CELL))

    def atom(self, depth):
        before = []
        while self.peek() in LEFT:
            before.append(self.face.glyph(self.take()))
        cp = self.take()
        start = None
        if ((cp in START_CAPS and self.peek() == ENCLOSURE) or
                (cp in WALL_START and self.peek() == WALL)):
            start = self.face.glyph(cp).fit(math.inf, CELL)
            cp = self.take()
        if cp == SEGMENT:
            box = self.sequence(cp + 1, depth + 1)
        elif cp in (ENCLOSURE, WALL):
            body = self.sequence(cp + 1, depth + 1)
            end = None
            if self.peek() in (WALL_END if cp == WALL else END_CAPS):
                end = self.face.glyph(self.take()).fit(math.inf, CELL)
            box = enclose(body, start, end, cp == WALL, 9 + self.face.weight * .036)
        elif 0x13441 <= cp <= 0x13446:
            expanded = cp >= 0x13443 and self.peek() == EXPAND
            if expanded:
                self.take()
            w = CELL / 2 if cp in (0x13442, 0x13444, 0x13445) else CELL
            h = CELL / 2 if cp in (0x13442, 0x13444, 0x13446) else CELL
            ink = (rectangle(0, 0, w, h, True),) if cp >= 0x13443 else ()
            box = Box(w, h, ink, ALL_EDGES if expanded else frozenset())
        elif 0x13000 <= cp <= 0x1342F or 0x13460 <= cp <= 0x143FA:
            box = self.face.glyph(cp, self.take() if 0xFE00 <= self.peek() <= 0xFE0F else None)
        else:
            raise ValueError(f"Expected a sign at position {self.index}, found U+{cp:04X}")
        if self.peek() == MIRROR:
            self.take()
            box = box.reflected()
        if 0x13447 <= self.peek() <= 0x13455:
            mask = self.take() - 0x13446
            w, h = box.width/2, box.height/2
            damage = tuple(rectangle(i//2*w, i%2*h, w, h, True)
                           for i in range(4) if mask & (1 << i))
            box = Box(box.width, box.height, box.parts + damage, box.expanded)
        after = []
        while self.peek() in RIGHT:
            after.append(self.face.glyph(self.take()))
        return join([*before, box, *after], gap=32)


def number(value):
    return f"{value:.4f}".rstrip("0").rstrip(".")


def typeset(text, font, *, weight=None, rtl=False, size=96):
    """Return standalone SVG with outlines and the original Unicode text in its title."""
    if any(ord(c) < 32 and c not in "\r\n\t" for c in text):
        raise ValueError("Invalid control character in inscription")
    if not text.strip():
        raise ValueError("Empty inscription")
    if not 1 <= size <= 4096:
        raise ValueError("Size must be between 1 and 4096")
    face = Typeface(font, weight)
    lines = []
    for i, row in enumerate(text.splitlines(), 1):
        try:
            lines.append(Line(row, face).sequence())
        except ValueError as error:
            raise ValueError(f"Line {i}: {error}") from error
    pad = 90 + abs(face.skew)*500
    width = max(b.width for b in lines) + 2*pad
    pitch = max(1000, max(b.height for b in lines) + 140)
    height = pitch * len(lines)
    output = [
        ('<svg xmlns="http://www.w3.org/2000/svg" role="img" '
        f'width="{number(width*size/1000)}" height="{number(height*size/1000)}" '
        f'viewBox="0 0 {number(width)} {number(height)}">'),
        f'<title>{escape(text)}</title>',
        ('<defs><pattern id="damage" patternUnits="userSpaceOnUse" width="76" height="76">'
        '<path d="M-5 5L5 -5M0 76L76 0M71 81L81 71" fill="none" stroke="currentColor" '
        'stroke-width="13"/></pattern></defs>'),
    ]
    for i, line in enumerate(lines):
        origin = Identity.translate(width - pad if rtl else pad, pitch*(i+.5))
        # Slant toward physical right, including on right-to-left lines.
        outer = origin.transform(Transform(-1 if rtl else 1, 0, -face.skew, 1, 0, 0))
        outer = outer.translate(0, -line.height / 2)
        for part in line.parts:
            pen = SVGPathPen(None, ntos=number)
            part.outline.replay(TransformPen(pen, outer.transform(part.matrix)))
            fill = "url(#damage)" if part.shaded else "currentColor"
            label = f' data-code="U+{part.code:04X}"' if part.code else ""
            output.append(f'<path{label} fill="{fill}" d="{pen.getCommands()}"/>')
    return "\n".join([*output, "</svg>", ""])


def default_font(italic):
    root = Path(__file__).resolve().parents[1]
    name = f'SoraEgyptian{"-Italic" if italic else ""}[wght].ttf'
    source = root / "fonts" / "variable" / name
    return source if source.exists() else root / "Variable" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", nargs="?", help="Egyptian Unicode text, or read stdin if omitted")
    parser.add_argument("-o", "--output", type=Path, help="SVG file, or stdout if omitted")
    font = parser.add_mutually_exclusive_group()
    font.add_argument("--font", type=Path, help="Explicit Sora Egyptian TrueType font")
    font.add_argument("--italic", action="store_true", help="Select Sora Egyptian Italic")
    parser.add_argument("--weight", type=int, help="Variable weight from 100 to 800")
    parser.add_argument("--size", type=int, default=96, help="Pixels per em, default 96")
    parser.add_argument("--rtl", action="store_true", help="Render from right to left")
    args = parser.parse_args()
    try:
        text = args.text if args.text is not None else sys.stdin.buffer.read().decode("utf-8-sig")
        path = args.font or default_font(args.italic)
        if args.output and args.output.exists() and args.output.samefile(path):
            parser.error("The SVG destination cannot be the input font")
        with TTFont(path) as face:
            svg = typeset(text, face, weight=args.weight, rtl=args.rtl, size=args.size)
        if args.output:
            args.output.write_text(svg, encoding="utf-8")
        else:
            sys.stdout.buffer.write(svg.encode("utf-8"))
    except (ValueError, OSError, TTLibError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
