"""Fit Egyptian signs to Sora's em and keep counters open across the weight axis."""

from math import radians, tan

import pathops
from fontTools.ttLib.removeOverlaps import ttfGlyphFromSkPath
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from .egyptian_curves import simplify

SIGNS = (*range(0x13000, 0x13430), *range(0x13460, 0x143FB))
MASTERS = (100, 400, 800)
SKEW = tan(radians(9))


def _offsets(points, ends):
    """Displace quadratic contours towards the white side of each stroke.

    Measure the space along each bisector in the control polygon. Limit the
    expansion of both sides of a gap, including the middle of long segments.
    Short adjacent segments share the limit to avoid spikes on tight curves.
    """
    cells = {}
    edges = []
    first = 0
    for last in ends:
        a = points[last]
        for b in points[first:last + 1]:
            d = b - a
            length = abs(d)
            edges.append(d / length if length else 0j)
            if length:
                edge = a, b, d / length, length
                for x in range(int(min(a.real, b.real) // 64), int(max(a.real, b.real) // 64) + 1):
                    for y in range(int(min(a.imag, b.imag) // 64), int(max(a.imag, b.imag) // 64) + 1):
                        cells.setdefault((x, y), []).append(edge)
            a = b
        first = last + 1

    first = 0
    for last in ends:
        normals, gaps = [], []
        for i in range(first, last + 1):
            p = points[i]
            # In TrueType the ink is on the right of the directed contour.
            n = 1j * (edges[i] + edges[first if i == last else i + 1])
            n /= max(abs(n), .8)
            normals.append(n)
            q = p + n * 64
            gap = 64
            for x in range(int(min(p.real, q.real) // 64), int(max(p.real, q.real) // 64) + 1):
                for y in range(int(min(p.imag, q.imag) // 64), int(max(p.imag, q.imag) // 64) + 1):
                    for a, b, direction, length in cells.get((x, y), ()):
                        angle = (n / direction).imag
                        if a == p or b == p or angle > -.25:
                            continue
                        local = (p - a) / direction
                        d = -local.imag / angle
                        if 0 < d < gap and 0 <= local.real + d * (n / direction).real <= length:
                            gap = d
            gaps.append(gap)
        for i, n in enumerate(normals):
            # A little less ink in horizontals, as in Sora's H.
            gap = min(gaps[i], gaps[i - 1] + 22, gaps[(i + 1) % len(gaps)] + 22)
            yield complex(n.real, .89 * n.imag) * (.37 * gap)
        first = last + 1


# Retain the full source detail on the regression drawings and on signs
# sensitive to curve fitting. Proofing compares each slant at 100/400/800,
# including fine hatching, tiny features, crossed strokes and long bars.
DETAILED = frozenset({
    0x13000, 0x13079, 0x13080, 0x1308C, 0x1308D, 0x13091, 0x13097, 0x130AA, 0x130AD,
    0x130B7, 0x130C7, 0x130CC, 0x130CD, 0x130CE, 0x130CF, 0x130D0, 0x130D1, 0x1310B,
    0x13116, 0x13136, 0x13137, 0x13179, 0x131A3, 0x131AA, 0x131C2, 0x131F7, 0x131F8,
    0x131FF, 0x1320D, 0x13214, 0x13216, 0x13241, 0x13250, 0x1325D, 0x13263, 0x1326A,
    0x13273, 0x13292, 0x13297, 0x13298, 0x132AC, 0x132B0, 0x132EA, 0x13304, 0x13314,
    0x13325, 0x13331, 0x13332, 0x13359, 0x13366, 0x13367, 0x13368, 0x13369, 0x1336A,
    0x1336B, 0x133B2, 0x133BF, 0x133E6, 0x133E7, 0x133EC, 0x133F8, 0x133FC, 0x13413,
    0x1341A, 0x1341D, 0x1348F, 0x134B4, 0x134B5, 0x134B6, 0x1351D, 0x13572, 0x135E8,
    0x1363C, 0x136A4, 0x136D0, 0x136D2, 0x13751, 0x13936, 0x1394C, 0x13978, 0x1398F,
    0x13991, 0x13998, 0x13999, 0x1399A, 0x139F8, 0x13A05, 0x13A0B, 0x13A11, 0x13A30,
    0x13A85, 0x13A93, 0x13A9F, 0x13AC1, 0x13ADD, 0x13AEF, 0x13AFF, 0x13B62, 0x13B73,
    0x13BAF, 0x13BBD, 0x13BD3, 0x13BD8, 0x13BF6, 0x13C08, 0x13C89, 0x13CC5, 0x13CC7,
    0x13CCD, 0x13D18, 0x13D4C, 0x13D55, 0x13D56, 0x13D5F, 0x13D60, 0x13D73, 0x13D7F,
    0x13D83, 0x13D87, 0x13DCC, 0x13DFA, 0x13E36, 0x13E49, 0x13E4E, 0x13EA3, 0x13EA5,
    0x13EB2, 0x13EC4, 0x13ED3, 0x13EDB, 0x13EDC, 0x13EDD, 0x13EE1, 0x13EE3, 0x13EE5,
    0x13EF3, 0x13EF7, 0x13EF8, 0x13F16, 0x13F1F, 0x13F21, 0x13F40, 0x13F67, 0x13F9A,
    0x13FA3, 0x13FA4, 0x13FB6, 0x13FC0, 0x14002, 0x1400D, 0x14016, 0x1401A, 0x14051,
    0x14077, 0x140AA, 0x140C8, 0x14108, 0x14155, 0x141A5, 0x141D3, 0x141EB, 0x141F8,
    0x141F9, 0x141FC, 0x14201, 0x14202, 0x14207, 0x1420B, 0x14221, 0x14241, 0x14261,
    0x1426A, 0x14277, 0x1427F, 0x14285, 0x14296, 0x142B9, 0x142E0, 0x142EF, 0x142FF,
    0x14300, 0x14329, 0x1433D, 0x14344, 0x1436C, 0x143AA, 0x143BA, 0x143C0, 0x143C8,
    0x143D4, 0x143DF, 0x143E0, 0x143E1, 0x143F7,
})


def fit(glyph, codepoint):
    """Make three compatible masters from one unhinted sign on a 1000-unit em."""
    glyph.removeHinting()
    # The source contains reflected parts with reversed winding, including
    # the left figure of U+136D2. Resolve the source's nonzero fill first,
    # then orient the boundaries of that ink, including nested counters.
    # All masters must share the resulting point order and curve flags.
    path = pathops.Path()
    glyph.draw(path.getPen(), None)
    path.simplify(clockwise=True, keep_starting_points=False)
    outline = ttfGlyphFromSkPath(path)
    glyph.coordinates = outline.coordinates
    glyph.flags = outline.flags
    glyph.endPtsOfContours = outline.endPtsOfContours
    glyph.numberOfContours = outline.numberOfContours

    # Center even shallow signs on the capital midline. Give detailed figures
    # some extra room above and below flat Latin caps, preserving proportions.
    width = glyph.xMax - glyph.xMin
    height = glyph.yMax - glyph.yMin
    scale = min(.86, 1096 / width, 794 / height)
    advance = round(width * scale) + 184
    origin = complex((glyph.xMin + glyph.xMax) / 2, (glyph.yMin + glyph.yMax) / 2)
    center = complex(advance / 2, 365)
    points = [(complex(x, y) - origin) * scale + center for x, y in glyph.coordinates]
    # Small geometric glyphs gain little from fitting. Keep their exact
    # corners and the relative thickness of their horizontal rules.
    compact = len(points) > 64 and codepoint not in DETAILED
    if compact:
        points = simplify(glyph, points)
    offsets = list(_offsets(points, glyph.endPtsOfContours))
    masters = [GlyphCoordinates((round(z.real), round(z.imag))
                                for z in (p + d * amount for p, d in zip(points, offsets)))
               for amount in (0, .52, 1)]
    return masters, advance, compact
