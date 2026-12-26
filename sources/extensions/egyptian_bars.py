"""Keep long horizontal strokes rasterizable across the Egyptian weight axis."""

from math import ceil


def _fit_bows(glyph, masters, required):
    """Fit near-flat quadratics and find parallel rules sharing a row."""
    flags = glyph.flags
    regular = masters[1]
    first = 0
    rows = []
    levels = {}
    light = masters[0]
    for end in glyph.endPtsOfContours:
        for j in range(first, end + 1):
            i = end if j == first else j - 1
            if flags[j] & 1:
                if (flags[i] & 1 and light[i][1] == light[j][1]
                        and abs(light[i][0] - light[j][0]) >= 48):
                    levels.setdefault(light[i][1], []).append((i, j))
                if (flags[i] & 1 and abs(regular[i][0] - regular[j][0]) >= 64
                        and any(abs(m[i][1] - m[j][1]) <= 2 for m in masters)):
                    rows.append((i, j))
                continue
            k = first if j == end else j + 1
            if not flags[k] & 1 and abs(regular[k][0] - regular[j][0]) >= 160:
                # A shallow pair of quadratics has an implied join between
                # controls. Retain a little of the heavier masters’ curvature
                # at Thin so both halves cannot occupy a single scanline.
                last = first if k == end else k + 1
                indices = (i, j, k, last)
                ys = [light[r][1] for r in indices]
                if flags[i] & flags[last] & 1 and max(ys) - min(ys) <= 1:
                    for r in (j, k):
                        x, y = light[r]
                        light[r] = x, round((2 * y + regular[r][1]) / 3)
                    required.update(indices)
            if not flags[i] & flags[k] & 1:
                continue
            span = abs(regular[i][0] - regular[k][0])
            if span < 300 or abs(2 * regular[j][0] - regular[i][0] - regular[k][0]) > span / 4:
                continue
            height = max(max(abs(m[j][1] - m[r][1]) for r in (i, k)) for m in masters)
            if height <= 8:
                # Replace an almost straight Bezier by the two chords through
                # its midpoint, retaining its weight-dependent curvature.
                flags[j] |= 1
                for m in masters:
                    x, y = m[j]
                    m[j] = (round((m[i][0] + 2 * x + m[k][0]) / 4),
                            round((m[i][1] + 2 * y + m[k][1]) / 4))
                required.update((i, j, k))
            elif span > 720 and height <= 20:
                # For a centered quadratic, the depth from the apex at
                # horizontal offset x is 2 * control_depth * (x / span)^2.
                # At 4,096 ppem, make each side rise one pixel within 71
                # design units, giving the row a span of about 580 pixels.
                for m in masters:
                    x, y = m[j]
                    middle = (m[i][1] + m[k][1]) / 2
                    sign = 1 if y >= middle else -1
                    depth = ceil((m[i][0] - m[k][0]) ** 2 / 40000)
                    if abs(y - middle) < depth:
                        m[j] = x, round(middle + sign * depth)
                required.update((i, j, k))
        first = end + 1

    # At least three adjacent bars can share a scanline. Reserve space for
    # all of them even in the lighter master, where the gaps are widest.
    crowded = set()
    for m in masters:
        close = [(i, j) for i, j in rows if abs(m[i][1] - m[j][1]) <= 2]
        if len(close) < 3:
            continue
        for i, j in close:
            widths = [abs(m[a][0] - m[b][0]) for a, b in close
                      if abs(m[i][1] + m[j][1] - m[a][1] - m[b][1]) <= 5]
            if len(widths) >= 3 and sum(widths) >= 460:
                crowded.add((i, j))
    # Five short strokes can start on one level and tilt by one unit at
    # Regular (U+13FB0). Start the two wider unprotected strokes with that
    # same tilt to avoid a fractional rise at intermediate weights.
    for bars in levels.values():
        if (len(bars) < 5 or sum(abs(light[i][0] - light[j][0]) for i, j in bars) < 460
                or sum(abs(regular[i][1] - regular[j][1]) == 1 for i, j in bars) < 4):
            continue
        for i, j in bars:
            rise = regular[j][1] - regular[i][1]
            if (90 <= abs(light[i][0] - light[j][0]) < 120
                    and abs(rise) == 1 and (i, j) not in crowded):
                # Anchor the higher point, also in the reflected drawing.
                low = i if rise > 0 else j
                x, y = light[low]
                light[low] = x, y - 1
                required.update((i, j))
    return crowded


# Vertical corrections for repeated rules and shallow bowls. Matching the
# three master heights keeps a correction independent of point order, so
# it applies identically after reflection and italic skew.
# An unchanged triple still needs an explicit variation point. Otherwise
# IUP can introduce fractional slopes between two level master outlines.
_PARALLEL = {(301, 302, 303): (299, 302, 305), (297, 302, 307): (299, 302, 305)}
_OPTICAL_Y = {
    0x136CF: {
        (-29, -33, -37): (-29, -33, -37),
        (-28, -39, -49): (-33, -40, -49),
        (-29, -39, -48): (-29, -39, -48),
    },
    0x13810: {row: row for row in ((538, 534, 531), (545, 537, 531), (539, 538, 536))},
    0x13A23: _PARALLEL,
    0x13A2C: _PARALLEL,
    0x13C8C: {(287, 277, 267): (285, 277, 267), (287, 279, 271): (285, 279, 271)},
    0x13FB6: {(558, 569, 580): (562, 569, 580), (560, 571, 581): (564, 571, 581)},
    0x1400D: {(80, 73, 67): (80, 73, 66)},
}


def _fit_rows(glyph, masters, required):
    """Fit short horizontal strokes with a large combined width."""
    regular = masters[1]
    # A level edge costs very little by itself, but a fractional tilt
    # between masters can put its entire width on one scanline. Short
    # edges in separate contours need a common budget as well.
    levels = [{} for _ in masters]
    first = 0
    for end in glyph.endPtsOfContours:
        for j in range(first, end + 1):
            i = end if j == first else j - 1
            if not glyph.flags[i] & glyph.flags[j] & 1:
                continue
            if abs(regular[i][0] - regular[j][0]) < 20:
                continue
            for m, rows in zip(masters, levels):
                a, b = m[i][1], m[j][1]
                if abs(a - b) <= 2:
                    width = abs(m[i][0] - m[j][0])
                    for y in range(min(a, b), max(a, b) + 1):
                        rows.setdefault(y, []).append((i, j, width if a == b else width / 4))
        first = end + 1

    crowded = set()
    for rows in levels:
        for edges in rows.values():
            if len(edges) >= 2 and sum(width for _, _, width in edges) >= 100:
                crowded.update((i, j) for i, j, _ in edges)
    anchors = set(required)
    for i, j in sorted(crowded):
        if {i, j} <= anchors:
            continue
        rise = regular[j][1] - regular[i][1]
        for m in (masters[0], masters[2]):
            dy = m[j][1] - m[i][1]
            if dy * rise > 0:
                continue
            required.update((i, j))
            if rise == dy == 0:
                continue
            # Preserve deliberate inclines and the regular master.
            if abs(dy) > 3:
                continue
            shift = (1 if rise > 0 else -1 if rise < 0 else 0) - dy
            move_end = i in anchors or (j not in anchors and shift < 0)
            r, delta = (j, shift) if move_end else (i, -shift)
            x, y = m[r]
            m[r] = x, y + delta


def align(glyph, masters, *, codepoint=None):
    """Fit nearly level strokes in place. Return endpoints to retain in gvar.

    The default 64-bit FreeType 2.12 grayscale rasterizer can record about
    680 distinct edge pixels per row. An exact horizontal line needs only its
    endpoints, but a line with even a fractional rise can fill the whole row.
    Constrain each long edge to stay level or have a consistent minimum slope
    in all three masters, leaving room for other edges on the same row.
    """
    flags = glyph.flags
    regular = masters[1]
    required = set()
    if codepoint in _OPTICAL_Y:
        corrections = _OPTICAL_Y[codepoint]
        for i in range(len(flags)):
            key = tuple(m[i][1] for m in masters)
            if key in corrections:
                required.add(i)
                for m, y in zip(masters, corrections[key]):
                    m[i] = m[i][0], y
    crowded = _fit_bows(glyph, masters, required)
    first = 0
    for end in glyph.endPtsOfContours:
        changes = {}
        for j in range(first, end + 1):
            i = end if j == first else j - 1
            span = abs(regular[i][0] - regular[j][0])
            if span < 120 and (i, j) not in crowded:
                continue
            if not flags[i] & flags[j] & 1:
                # Some bars were encoded as a quadratic whose control point
                # almost coincides with one endpoint. Retain genuine curves.
                if span < 235 or not (flags[i] | flags[j]) & 1:
                    continue
                if flags[i] & 1:
                    control, near = j, first if j == end else j + 1
                else:
                    control, near = i, end if i == first else i - 1
                if any(abs(m[control][0] - m[near][0]) > 32
                       or abs(m[control][1] - m[near][1]) > 12 for m in masters):
                    continue

            limit = ceil(max(abs(m[i][0] - m[j][0]) for m in masters) / 300)
            if (i, j) in crowded:
                limit = max(limit, 2)
            rises = [m[j][1] - m[i][1] for m in masters]
            # IUP compression can move both endpoints by the fitting tolerance.
            if min(rises) < limit + 9 and max(rises) > -limit - 9:
                required.update((i, j))
                changes[i] = (j, [0] * len(masters))
            if min(rises) >= limit or max(rises) <= -limit:
                continue
            flags[i] |= 1
            flags[j] |= 1

            # Pick the smallest squared correction across the masters,
            # giving the default instance twice the weight of either extreme.
            options = ([-h for h in rises],
                       [max(limit - h, 0) for h in rises],
                       [min(-limit - h, 0) for h in rises])
            shifts = min(options, key=lambda row: sum(v * v for v in row) + row[1] ** 2)
            changes[i] = j, shifts
        # Adjacent edges may share an endpoint, including at the contour
        # seam. Apply all their corrections together so a later adjustment
        # cannot undo a previously fitted slope.
        if len(changes) == end + 1 - first == 3:
            # A shallow triangle can have three constrained edges (U+13FB3).
            # Leave the shortest edge free if the long base needs leveling.
            base = max(changes, key=lambda i: abs(regular[i][0] - regular[changes[i][0]][0]))
            j = changes[base][0]
            if (abs(regular[base][0] - regular[j][0]) >= 500
                    and all(abs(m[base][1] - m[j][1]) == 1 for m in masters)):
                shortest = min(changes, key=lambda i: abs(regular[i][0] - regular[changes[i][0]][0]))
                del changes[shortest]
        for start in sorted(changes.keys() - {j for j, _ in changes.values()}):
            for k, m in enumerate(masters):
                i = start
                offsets = {i: 0}
                while i in changes:
                    j, shifts = changes[i]
                    offsets[j] = offsets[i] + shifts[k]
                    i = j
                center = round(sum(offsets.values()) / len(offsets))
                for i, dy in offsets.items():
                    x, y = m[i]
                    m[i] = x, y + dy - center
        first = end + 1
    _fit_rows(glyph, masters, required)
    return required
