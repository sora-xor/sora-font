"""Cuneiform for Sora. All coordinates use the upright, 1000-unit design grid."""

from functools import cache
from math import radians, sqrt, tan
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
    """Remove only exact collapses and retraced lines after CFF rounding."""

    removed = False

    def filterContour(self, contour):
        path = [contour[0]]
        for op, points in contour[1:-1]:
            if all(p == path[-1][1][-1] for p in points):
                continue
            if op == "lineTo" and path[-1][0] == "lineTo" and points[0] == path[-2][1][-1]:
                path.pop()  # A to B and immediately back to A
                continue
            path.append((op, points))
        # The first line can also retrace the implicit closing edge.
        if len(path) > 2 and path[1][0] == "lineTo" and path[1][1][0] == path[-1][1][-1]:
            path[:2] = [("moveTo", path[1][1])]

        # Count cubic controls as well as endpoints. A closed curve can have
        # just one on-curve point and still enclose a valid impression.
        points = {p for _, coords in path for p in coords}
        if len(points) >= 3:
            x, y = points.pop()
            u, v = points.pop()
            if any((a - x) * (v - y) != (b - y) * (u - x) for a, b in points):
                path.append(contour[-1])
                self.removed |= len(path) != len(contour)
                return path
        self.removed = True
        return []


def clean_cff(font):
    """Repair only affected static charstrings after overlap removal."""
    top = font["CFF "].cff[0]
    names = {name for cp, name in font.getBestCmap().items()
             if 0x10380 <= cp <= 0x103D5 or 0x12000 <= cp <= 0x12686}
    # Tibetan stacks, Dzongkha alternates and Bengali conjuncts often have
    # no cmap entry but can leave rounded slivers after overlap removal.
    names.update(name for name in font.getGlyphOrder() if name.startswith("uni0F") or "beng" in name)
    for name in sorted(names):
        drawing = RecordingPen()
        pen = _CFFContours(drawing)
        top.CharStrings[name].draw(pen)
        if pen.removed:
            advance = font["hmtx"][name][0]
            width = None if advance == top.Private.defaultWidthX else advance - top.Private.nominalWidthX
            output = T2CharStringPen(width, None, roundTolerance=0)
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


# At these perpendicular joins, preserve the corner clearances of the
# reviewed 2.100 masters. Each pair is the directed edge and the offset
# of the measuring corner from its start, in design units. Identical
# components share the same treatment regardless of their position.
_ENDPOINT_CLEARANCES = {
    (-88-176j, -66-187j), (-96+128j, 4+3j), (-12+24j, -18+21j),
    (56-72j, 9+7j), (15-6j, -6-15j), (114+19j, 3-18j),
    (-65+85j, -17-13j), (3-23j, -46-6j), (18+10j, -5+9j),
    (-110+15j, -3-22j), (84+14j, 1-6j), (8-6j, 5-10j),
    (26+2j, 24+28j), (132+44j, 130+50j),
}


def _length(v):
    return sqrt(v.real * v.real + v.imag * v.imag)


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
            v = b - a
            edge = a, b, v, v.real * v.real + v.imag * v.imag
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
            normal = -1j * (before / _length(before) + after / _length(after))
            normals[p] = normal / max(_length(normal), .75)
            for a, b, v, length_sq in cells[p.real // 96, p.imag // 96]:
                if a == p or b == p:
                    continue
                # Dot and cross products of the integer grid coordinates
                # are exact. Dividing first can put an endpoint just inside
                # the edge on CPUs that fuse floating-point operations.
                offset = p - a
                projection = offset * v.conjugate()
                if 0 < projection.real < length_sq or (v, offset) in _ENDPOINT_CLEARANCES:
                    distance = abs(projection.imag) / sqrt(length_sq)
                    if distance >= 96:
                        continue
                    side = int(projection.imag < 0)
                    limits[a][side] = min(limits[a][side], distance)
                    limits[b][side] = min(limits[b][side], distance)
                    delta = -1j * projection.imag * v
                else:
                    delta = (a if projection.real <= 0 else b) - p
                    distance = _length(delta)
                side = int(delta.real * normal.real + delta.imag * normal.imag > 0)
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
