"""Normalize ambiguous results of static overlap removal before encoding."""

from fontTools.misc.roundTools import otRound
from fontTools.ttLib.tables._g_l_y_f import flagOnCurve, flagOverlapSimple
from ufo2ft.filters import BaseFilter


def repeated_marks(cp):
    # Dotted circle and the series of repeated stylus impressions. Skia can
    # return equal-size paths in either order on different architectures.
    return cp == 0x25CC or 0x12550 <= cp <= 0x12686


class OrderCFFContours(BaseFilter):
    """Sort whole paths after union, before CFF subroutine selection."""

    def filter(self, glyph):
        if len(glyph) < 2 or not any(map(repeated_marks, glyph.unicodes)):
            return False
        # Compare on the output grid, ignoring sub-unit pathops noise.
        def key(contour):
            return tuple((otRound(p.x), otRound(p.y), p.type or "") for p in contour)

        original = list(glyph.contours)
        glyph.contours.sort(key=key)
        return glyph.contours != original


def _order_paths(glyph):
    if glyph.numberOfContours < 2:
        return
    points, flags = glyph.coordinates, glyph.flags
    # OVERLAP_SIMPLE belongs to the glyph, not the first path in the sort.
    overlap = flags[0] & flagOverlapSimple
    flags[0] &= ~flagOverlapSimple
    paths, start = [], 0
    for end in glyph.endPtsOfContours:
        paths.append((points[start:end + 1], flags[start:end + 1]))
        start = end + 1
    start = 0
    for i, (coords, bits) in enumerate(sorted(paths)):
        stop = start + len(coords)
        points[start:stop], flags[start:stop] = coords, bits
        glyph.endPtsOfContours[i] = stop - 1
        start = stop
    flags[0] |= overlap


def _clean_dje(glyph):
    # The descender of Cyrillic small dje crosses the baseline. Depending
    # on the backend, union may leave a redundant point at that crossing.
    points, flags = glyph.coordinates, glyph.flags
    start = 0
    for i, end in enumerate(glyph.endPtsOfContours):
        for j in range(start + 1, end):
            if points[j][1] or not flags[j - 1] & flags[j] & flags[j + 1] & flagOnCurve:
                continue
            (x0, y0), (x1, _), (x2, y2) = points[j - 1:j + 2]
            if x0 == x1 == x2 and y0 * y2 < 0:
                del points[j], flags[j]
                for k in range(i, glyph.numberOfContours):
                    glyph.endPtsOfContours[k] -= 1
                return
        start = end + 1


def normalize_ttf(font):
    """Run only on unhinted, fully instantiated, integer-grid outlines."""
    glyf = font["glyf"]
    for cp, name in font.getBestCmap().items():
        if repeated_marks(cp):
            _order_paths(glyf[name])
        elif cp == 0x0452 and glyf[name].numberOfContours > 0:
            _clean_dje(glyf[name])
