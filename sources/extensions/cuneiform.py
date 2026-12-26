"""Cuneiform for Sora. All coordinates use the upright, 1000-unit design grid."""

from functools import cache
from math import radians, tan
from pathlib import Path

from fontTools.pens.filterPen import ContourFilterPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.roundingPen import RoundingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen

from . import archaic

_SLANT = tan(radians(9))
_MASTERS = (100, 400, 800)


class _CFFContours(ContourFilterPen):
    """Drop paths reduced to one point or a line by CFF coordinate rounding."""

    removed = False

    def filterContour(self, contour):
        # Count cubic controls as well as endpoints. A closed curve can have
        # just one on-curve point and still enclose a valid impression.
        if len({p for _, points in contour for p in points}) < 3:
            self.removed = True
            return []
        return contour


def clean_cff(font):
    """Repair only affected static charstrings after overlap removal."""
    top = font["CFF "].cff[0]
    for cp, name in font.getBestCmap().items():
        if not (0x10380 <= cp <= 0x103D5 or 0x12000 <= cp <= 0x12686):
            continue
        drawing = RecordingPen()
        pen = _CFFContours(drawing)
        top.CharStrings[name].draw(pen)
        if pen.removed:
            advance = font["hmtx"][name][0]
            width = None if advance == top.Private.defaultWidthX else advance - top.Private.nominalWidthX
            output = T2CharStringPen(width, None)
            drawing.replay(output)
            top.CharStrings[name] = output.getCharString(private=top.Private, globalSubrs=top.GlobalSubrs)


def _wedge(stroke, index):
    """A broad, flat head tapers into a straight, square-ended shaft."""
    x, y, tx, ty, breadth = stroke
    head, tail = complex(x, y), complex(tx, ty)
    length = abs(tail - head)
    axis = (tail - head) / length
    normal = axis * 1j
    # Horizontal bars in Sora are a little lighter than the verticals.
    shaft = breadth * (0.12, 0.30, 0.53)[index] * (1 - 0.09 * abs(axis.real))
    face = breadth * (0.72, 1, 1.10)[index]
    shoulder = head + axis * min(length * 0.62, breadth * (0.68, 0.84, 0.94)[index])
    return [head - normal * face / 2, shoulder - normal * shaft / 2,
            tail - normal * shaft / 2, tail + normal * shaft / 2,
            shoulder + normal * shaft / 2, head + normal * face / 2]


def _angle(stroke, index):
    """Angle wedge (Winkelhaken). Its two arms have matching blunt ends."""
    x, y, cx, cy, tx, ty, breadth = stroke
    a, elbow, b = complex(x, y), complex(cx, cy), complex(tx, ty)
    axis = (a + b) / 2 - elbow
    arm = axis / abs(axis) * breadth * (0.69, 1, 1.16)[index] / 2
    tip = breadth * (0.07, 0.18, 0.33)[index]
    da, db = (a - elbow) / abs(a - elbow) * tip * 1j, (b - elbow) / abs(b - elbow) * tip * 1j
    if (axis.conjugate() * (a - elbow)).imag < 0:
        a, b, da, db = b, a, db, da
    return [elbow - arm, b - db, b + db, elbow + arm, a - da, a + da]


def _draw(font, cp, paths, index, italic):
    # Fit in upright coordinates so the two styles have identical advances.
    left = min(p.real for path in paths for p in path)
    right = max(p.real for path in paths for p in path)
    side = (85, 70, 55)[index]
    glyph = font.newGlyph(f"u{cp:05X}")
    glyph.unicodes = [cp]
    glyph.width = round(right - left) + 2 * side
    pen = glyph.getPen()
    for path in paths:
        for i, p in enumerate(path):
            x = p.real - left + side
            if italic:
                x += (p.imag - 365) * _SLANT
            point = round(x), round(p.imag)
            (pen.lineTo if i else pen.moveTo)(point)
        pen.closePath()


def _read(filename):
    for line in (Path(__file__).parent / filename).read_text(encoding="utf-8").splitlines():
        fields = line.partition("#")[0].split()
        if fields:
            yield int(fields[0], 16), [tuple(map(int, s.split(","))) for s in fields[1:]]


def _draw_strokes(masters, italic, layouts):
    for cp, strokes in layouts:
        for i, w in enumerate(_MASTERS):
            paths = [(_wedge if len(s) == 5 else _angle)(s, i) for s in strokes]
            _draw(masters[w], cp, paths, i, italic)


def _compound(coords):
    """Weight intersecting signs as a unit, retaining the small interior spaces.

    The angular outlines run counterclockwise around ink. Move corners along
    their bisectors. Limit each move by the nearest opposing edge so counters
    and the short tails of wedges survive interpolation.
    """
    paths = [[complex(x, y) for x, y in zip(row[::2], row[1::2])] for row in coords]
    # Only edges near a corner can constrain its offset. Bin them in
    # 96-unit cells, including one cell of clearance on each side.
    cells = {}
    for path in paths:
        for a, b in zip(path[-1:] + path[:-1], path):
            edge = a, b, (b - a) / abs(b - a), abs(b - a)
            for x in range(int(min(a.real, b.real) // 96) - 1, int(max(a.real, b.real) // 96) + 2):
                for y in range(int(min(a.imag, b.imag) // 96) - 1, int(max(a.imag, b.imag) // 96) + 2):
                    cells.setdefault((x, y), []).append(edge)
    # Measure the narrowest ink and white space incident on each
    # vertex. A corner can also approach the middle of a long edge:
    # protect that edge by limiting the motion of both its ends.
    limits = {p: [72, 96] for path in paths for p in path}
    normals = {}
    for path in paths:
        for i, p in enumerate(path):
            before, after = p - path[i - 1], path[(i + 1) % len(path)] - p
            normal = -1j * (before / abs(before) + after / abs(after))
            normals[p] = normal / max(abs(normal), .75)
            for a, b, direction, length in cells[p.real // 96, p.imag // 96]:
                if a == p or b == p:
                    continue
                projection = (p - a) / direction
                if 0 < projection.real < length:
                    distance = abs(projection.imag)
                    if distance >= 96:
                        continue
                    side = int(projection.imag < 0)
                    limits[a][side] = min(limits[a][side], distance)
                    limits[b][side] = min(limits[b][side], distance)
                    delta = -1j * projection.imag * direction
                else:
                    delta = (a if projection.real <= 0 else b) - p
                    distance = abs(delta)
                side = int((delta * normal.conjugate()).real > 0)
                limits[p][side] = min(limits[p][side], distance)

    def move(p, i):
        ink, space = limits[p]
        distance = (-.31 * ink, .085 * space, .25 * space)[i]
        return p + normals[p] * distance

    return [[[move(p, i) for p in path] for path in paths] for i in range(3)]


@cache
def _compounds():
    # Both styles use the same upright drawings.
    return {cp: _compound(paths) for cp, paths in _read("cuneiform.txt")}


def _shar(font, index, italic):
    """SHAR2 is a single filled disk. Use the round overshoot of Sora."""
    r = (317, 350, 375)[index]
    side = (85, 70, 55)[index]
    glyph = font.newGlyph("u122B9")
    glyph.unicodes = [0x122B9]
    glyph.width = 2 * (side + r)
    pen = TransformPen(RoundingPen(glyph.getPen()), (1, 0, _SLANT if italic else 0, 1, side + r, 365))
    k = r * .552285
    pen.moveTo((r, 0))
    pen.curveTo((r, k), (k, r), (0, r))
    pen.curveTo((-k, r), (-r, k), (-r, 0))
    pen.curveTo((-r, -k), (-k, -r), (0, -r))
    pen.curveTo((k, -r), (r, -k), (r, 0))
    pen.closePath()


def extend(masters, italic):
    # Glyphs' open-corner editing convention only applies to the Glyphs
    # sources. Its cleanup pass must not prune wedge tips in one master.
    for font in masters.values():
        for spec in font.lib.get("com.github.googlei18n.ufo2ft.filters", []):
            if spec["name"] == "eraseOpenCorners":
                spec["include"] = sorted(font.keys())
    _draw_strokes(masters, italic, _read("alphabets.txt"))
    _draw_strokes(masters, italic, _read("wedges.txt"))
    for i, w in enumerate(_MASTERS):
        _shar(masters[w], i, italic)
        for cp, outlines in _compounds().items():
            _draw(masters[w], cp, outlines[i], i, italic)
    archaic.extend(masters, italic)
