"""Keep small Egyptian counters stable across the TrueType coordinate grid."""

from math import floor

from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates, flagOverlapSimple
from fontTools.varLib.interpolatableHelpers import (
    add_isomorphisms,
    vdiff_hypot2_complex,
)


def _mid(p, q):
    return ((p[0] + q[0]) * 0.5, (p[1] + q[1]) * 0.5)


def _edges(flags, points):
    """Yield TrueType edges with implicit on-curve points expanded."""
    n = len(flags)
    for i, p in enumerate(points):
        j = i + 1 if i + 1 < n else 0
        if flags[i] & 1:
            if flags[j] & 1:
                yield i, p, points[j]
        else:
            a = points[i - 1] if flags[i - 1] & 1 else _mid(p, points[i - 1])
            b = points[j] if flags[j] & 1 else _mid(p, points[j])
            yield i, a, b


def _cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def _area(flags, points):
    """Signed area, including each quadratic's parabolic segment."""
    value = 0
    for i, a, b in _edges(flags, points):
        det = _cross(a, b)
        value += (
            3 * det if flags[i] & 1 else det + 2 * (_cross(a, points[i]) + _cross(points[i], b))
        )
    return value / 6


def _round(p):
    return floor(p[0] + 0.5), floor(p[1] + 0.5)


def _split(flags, rows):
    """Bisect one side of a lens using two controls and the implied midpoint."""
    if len(flags) == 3 and flags.count(0) == 2:
        start = flags.index(1)
        flags = [1, 0, 1, 0]
        rows = [
            [r[start], r[start - 2], _round(_mid(r[start - 2], r[start - 1])), r[start - 1]]
            for r in rows
        ]
    i = flags.index(0)
    j = (i + 1) % len(flags)

    def split(row):
        m = [_round(_mid(row[k], row[i])) for k in (i - 1, j)]
        return row[:i] + m + row[i + 1 :]

    return flags[:i] + [0, 0] + flags[i + 1 :], [split(row) for row in rows]


def _proofs(rows):
    """Test all three masters plus the rounded 700 static instance."""
    thin, regular, heavy = rows
    bold = [
        (floor(x + 0.75 * (u - x) + 0.5), floor(y + 0.75 * (v - y) + 0.5))
        for (x, y), (u, v) in zip(regular, heavy)
    ]
    return regular, bold, thin, heavy


def _key(a, b):
    return (a, b) if a <= b else (b, a)


def _conflict(flags, rows, taken, keys=None):
    for row, used in zip(_proofs(rows), taken):
        seen = set()
        for i, a, b in _edges(flags, row):
            k = _key(a, b)
            if k in used or k in seen:
                return i
            seen.add(k)
        if keys is not None:
            keys.append(seen)
    return None


def _repair(flags, rows, taken):
    """Choose an undistorted seed where a small counter flips winding."""
    rows = [list(map(_round, row)) for row in rows]
    if len(flags) < 3:
        return [], [[], [], []]
    # Coalesce identical on-curve vertices.
    for i in range(len(flags) - 1, -1, -1):
        if flags[i] and flags[i - 1] and all(row[i] == row[i - 1] for row in rows):
            del flags[i]
            for row in rows:
                del row[i]
    if len(flags) < 3:
        return [], [[], [], []]
    areas = [_area(flags, row) for row in rows]
    if max(map(abs, areas)) <= 2:
        return [], [[], [], []]
    if min(areas) <= 0 <= max(areas):
        if abs(areas[1]) > 2:
            ref = 1
        else:
            ref = max(range(3), key=lambda i: abs(areas[i]))
        rows = [r if v * areas[ref] > 0 else rows[ref][:] for v, r in zip(areas, rows)]
    if 0 in flags and len(flags) <= 4 and sum(1 for _ in _edges(flags, rows[1])) == 2:
        flags, rows = _split(flags, rows)
    for _ in range(10):
        i = _conflict(flags, rows, taken)
        if i is None:
            return flags, rows
        j = (i + 1) % len(flags)
        if flags[i] and flags[j] and any(r[i] == r[j] for r in rows):
            del flags[j]
            for r in rows:
                del r[j]
            if len(flags) < 3:
                return [], [[], [], []]
            continue
        # Move a coincident vertex one grid step in all three masters.
        # Prefer the cardinal directions and keep changes local to the edge.
        best = None
        for k in [j, i - 1, i]:
            for x, y in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]:
                trial = [r[:] for r in rows]
                for r in trial:
                    r[k] = r[k][0] + x, r[k][1] + y
                err = _conflict(flags, trial, taken)
                if err is None:
                    return flags, trial
                if err != i and not best:
                    best = trial
        if not best:
            break
        rows = best
    if max(map(abs, areas)) < 3:
        return [], [[], [], []]
    raise ValueError(f"Unresolved repeated edge at point {i} of {rows[1]!r}")


def _unstable(flags, rows):
    """Detect collapsing and misaligned small counters.

    Use the same rotation and direction comparison as varLib, expanding
    implied on-curve points. Compute the midpoint area to catch pinching even
    when both masters wind correctly. Large contours are proofed in QA.
    """
    if len(flags) > 22 or rows[0] == rows[1] == rows[2]:
        return False
    areas = [_area(flags, row) for row in rows]
    if min(areas) <= 0 <= max(areas):
        return True
    if min(map(abs, areas)) > 450 and 0 not in flags:
        return False
    for i, j in ((0, 1), (0, 2), (1, 2)):
        if rows[i] == rows[j]:
            continue
        mid = [_mid(p, q) for p, q in zip(rows[i], rows[j])]
        if abs(_area(flags, mid)) < 0.97 * (areas[i] * areas[j]) ** 0.5:
            return True
    low, high = min(map(abs, areas)), max(map(abs, areas))
    if low > 150 and high < low * 3:
        return False
    shapes = []
    for r in rows:
        rotations = []
        points = []
        for i, a, b in _edges(flags, r):
            points.append((a, True))
            if flags[i] == 0:
                points.append((r[i], False))
        for reverse in (False, True):
            add_isomorphisms(points, rotations, reverse)
        shapes.append(rotations)
    for i, j in ((0, 1), (0, 2), (1, 2)):
        v = shapes[i][0][0]
        current = vdiff_hypot2_complex(v, shapes[j][0][0])
        if any(vdiff_hypot2_complex(v, alt) < 0.96 * current for alt, _, _ in shapes[j][1:]):
            return True
    return False


def _steady(flags, rows, taken):
    """Limit local weight travel to keep the contour's orientation and shape."""
    rows = [list(map(_round, row)) for row in rows]
    areas = [_area(flags, row) for row in rows]
    seed = (
        1
        if abs(areas[1]) >= max(map(abs, areas)) * 0.10
        else max(range(3), key=lambda j: abs(areas[j]))
    )
    ref = rows[seed]
    for frac in (0.75, 0.5, 0.25, 0):
        test = [
            [_round((x + (a - x) * frac, y + (b - y) * frac)) for (x, y), (a, b) in zip(ref, r)]
            for r in rows
        ]
        if _conflict(flags, test, taken) is None and not _unstable(flags, test):
            return test
    return rows


def clean(glyph, masters, touched):
    """Repair rounded contours in lockstep and remap sparse gvar point indices."""
    flags_out = bytearray()
    layers = [[], [], []]
    ends = []
    explicit = set() if touched is not None else None
    taken = [set() for _ in range(4)]
    start = 0
    for end in glyph.endPtsOfContours:
        f = [v & 1 for v in glyph.flags[start : end + 1]]
        rows = [r[start : end + 1] for r in masters]
        keys = []
        edited = _conflict(f, rows, taken, keys) is not None
        if not edited and len(f) <= 18:
            areas = [_area(f, r) for r in rows]
            edited = min(areas) <= 0 <= max(areas) or max(map(abs, areas)) <= 2
        if edited:
            f, rows = _repair(f, rows, taken)
        if f and _unstable(f, rows):
            rows = _steady(f, rows, taken)
            edited = True
        if f:
            if touched is not None:
                offset = len(flags_out)
                # IUP operates independently within each contour. Preserve the
                # original mask elsewhere and store changed contours densely.
                if edited:
                    if not rows[0] == rows[1] == rows[2]:
                        explicit.update(range(offset, offset + len(f)))
                else:
                    explicit.update(
                        offset + i - start for i in range(start, end + 1) if i in touched
                    )
            flags_out.extend(f)
            for layer, row in zip(layers, rows):
                layer.extend(row)
            ends.append(len(flags_out) - 1)
            if edited:
                keys = []
                if _conflict(f, rows, taken, keys) is not None:
                    raise ValueError("Unresolved contour overlap after interpolation")
            for used, edges in zip(taken, keys):
                used.update(edges)
        start = end + 1
    if not flags_out:
        raise ValueError("No drawable contour remains after grid fitting")
    flags_out[0] |= glyph.flags[0] & flagOverlapSimple
    glyph.flags = flags_out
    glyph.endPtsOfContours = ends
    glyph.numberOfContours = len(ends)
    return [GlyphCoordinates(layer) for layer in layers], explicit
