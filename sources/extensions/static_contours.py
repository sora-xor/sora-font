"""Clean rounded joins on unhinted, non-variable TrueType outlines."""

from fontTools.misc.roundTools import otRound
from fontTools.ttLib.tables._g_l_y_f import flagOnCurve, flagOverlapSimple, GlyphCoordinates


def _remove_spurs(contour):
    """Remove a straight out-and-back, including rounded quadratics."""
    seen = {}
    for i, (point, flag) in enumerate(contour):
        if not flag & flagOnCurve:
            continue
        if point in seen:
            j = seen[point]
            # The spike can straddle the start of a closed contour.
            for start, end in ((j, i), (i, j + len(contour))):
                if not 2 <= end - start <= 4:
                    continue
                loop = (contour + contour)[start:end]
                if sum(bool(f & flagOnCurve) for _, f in loop) != 2:
                    continue
                x, y = point
                # Both sides can round to quadratics on the same line, as in
                # Bengali ss_ttabeng.noflag Light Italic. Use the on-curve
                # tip as the direction, since a control can equal the start.
                a, b = next(p for p, f in loop[1:] if f & flagOnCurve)
                if end - start == 4:
                    # Only the explicit on/off/on/off sequence represents two
                    # quadratic segments. Leave implicit on-curves alone.
                    if not loop[2][1] & flagOnCurve or (a, b) == point:
                        continue
                if all((u - x) * (b - y) == (v - y) * (a - x) for (u, v), _ in loop[1:]):
                    if end <= len(contour):
                        rest = contour[:start] + contour[end:]
                    else:
                        rest = contour[end - len(contour):start]
                    return _remove_spurs(rest)
        seen[point] = i
    return contour


def _crescent(contour):
    """Handle a closed contour consisting of a straight and a curved side."""
    i = next(i for i, (_, f) in enumerate(contour) if not f & flagOnCurve)
    (x, y), (u, v), (a, b) = (contour[j % 3][0] for j in (i - 1, i, i + 1))
    # The maximum departure of a quadratic from its chord is half the
    # perpendicular distance of its control point. Sub-grid slivers appear
    # where two parts were united, then rounded to integer coordinates.
    cross = (u - x) * (b - y) - (v - y) * (a - x)
    if cross * cross <= (a - x) ** 2 + (b - y) ** 2:
        return []
    # For a real counter (e.g. U+0F30 Thin Italic), keep the curved side.
    # Subdivide at its midpoint so the rasterizer sees two distinct arcs.
    def midpoint(p, q):
        return otRound((p + q) / 2)

    contour[i:i + 1] = [((midpoint(x, u), midpoint(y, v)), 0),
                        ((midpoint(u, a), midpoint(v, b)), 0)]
    return contour


def clean_joins(glyph):
    """Keep point flags, including the overlap bit on the first point."""
    points = glyph.coordinates
    flags = glyph.flags
    contours = []
    start = 0
    for end in glyph.endPtsOfContours:
        pts = points[start:end + 1]
        if len(pts) == 3 or len(set(pts)) != len(pts):
            contour = _remove_spurs(list(zip(pts, flags[start:end + 1])))
            if len(contour) == 3 and sum(f & flagOnCurve for _, f in contour) == 2:
                contour = _crescent(contour)
            if len(contour) != len(pts):
                contours.append((start, end, contour))
        start = end + 1
    if not contours:
        return
    new = list(zip(points, flags))
    for start, end, contour in reversed(contours):
        new[start:end + 1] = contour
        delta = len(contour) - (end - start + 1)
        glyph.endPtsOfContours = [k if k < start else k + delta
                                  for k in glyph.endPtsOfContours if k != end or contour]
    glyph.coordinates = GlyphCoordinates(p for p, _ in new)
    glyph.flags = bytearray(f & ~flagOverlapSimple for _, f in new)
    glyph.numberOfContours = len(glyph.endPtsOfContours)
    if new:
        glyph.flags[0] |= flags[0] & flagOverlapSimple


def merge_overlaps(glyph):
    """Unite the parts of one simple, unhinted static glyph and tidy the joins.

    The adapted scripts are drawn with overlapping strokes for interpolation.
    A static font needs the finished silhouette, otherwise outlined text shows
    the hidden edges. This matches the main build's own static instances.
    """
    import pathops
    from fontTools.ttLib.removeOverlaps import ttfGlyphFromSkPath

    from build import clean_static_contours

    if glyph.numberOfContours <= 0:
        return glyph
    path = pathops.Path()
    glyph.draw(path.getPen(glyphSet=None), None)
    merged = ttfGlyphFromSkPath(pathops.simplify(path, clockwise=path.clockwise))
    clean_static_contours(_Single(merged))
    merged.recalcBounds(None)
    return merged


class _Single(dict):
    """Present one glyph through the small part of TTFont used for cleanup."""

    def __init__(self, glyph):
        super().__init__(glyf={"glyph": glyph})

    def getGlyphOrder(self):
        return ["glyph"]
