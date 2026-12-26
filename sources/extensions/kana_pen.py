"""A broad, slightly modulated stroke for Sora's geometric kana.

The skeleton is specified on a 1000-unit grid in both widths. Fit its
centerline first, then apply the nib in *physical* units. This lets the
narrow drawings keep open counters without hairline verticals.
"""

from math import hypot

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple


def _sample(a, controls, t):
    """Evaluate a quadratic or cubic Bézier and its tangent."""
    p = [a, *controls]
    while len(p) > 2:
        p = [u + (v - u) * t for u, v in zip(p, p[1:])]
    return p[0] + (p[1] - p[0]) * t, p[1] - p[0]


def _segments(points, factor, nib=None):
    """Return lines and quadratic splines, optionally offset from the spine."""
    def point(x, y):
        return complex(x * factor, y)

    start = point(*points[0])
    segments = []
    for coords in points[1:]:
        controls = [point(x, y) for x, y in zip(coords[::2], coords[1::2], strict=True)]
        if len(controls) == 1:
            end = controls[0]
            shift = nib(end - start) if nib else 0
            segments.append((start + shift, end + shift))
        elif not nib and len(controls) == 2:
            segments.append((start, *controls))
        else:
            # Fixed subdivision keeps corresponding points at the same
            # parameters across masters, including nearly straight curves.
            count = 6 if len(controls) == 3 else 4
            samples = []
            for i in range(2 * count + 1):
                p, tangent = _sample(start, controls, i / (2 * count))
                if nib:
                    p += nib(tangent)
                samples.append(p)
            for i in range(0, 2 * count, 2):
                a, mid, b = samples[i:i + 3]
                segments.append((a, 2 * mid - (a + b) / 2, b))
        start = controls[-1]
    return segments


def _reverse(segments):
    return [s[::-1] for s in reversed(segments)]


class KanaPen:
    """Draw upright outlines with square terminals and Sora's stem contrast."""

    def __init__(self, weight, half=False):
        self.weight = weight
        self.half = half
        self.index = (100, 400, 800).index(weight)
        self.factor = self.fit(1, .5)
        self.s = self.fit(self.opt(32, 91, 161), self.opt(27, 70, 118))
        self.h = self.fit(self.opt(30, 80, 135), self.opt(28, 75, 126))
        self.pen = TTGlyphPen(None, outputImpliedClosingLine=True)

    def opt(self, thin, regular, bold):
        return (thin, regular, bold)[self.index]

    def fit(self, full, narrow):
        return narrow if self.half else full

    def _contour(self, segments):
        def xy(p):
            return p.real, p.imag

        self.pen.moveTo(xy(segments[0][0]))
        for s in segments:
            if len(s) == 2:
                self.pen.lineTo(xy(s[1]))
            else:
                self.pen.qCurveTo(xy(s[1]), xy(s[2]))
        self.pen.closePath()

    def shape(self, *points, counter=False):
        segments = _segments(points, self.factor)
        polygon = [p for seg in segments for p in seg[:-1]] + [segments[-1][-1]]
        area = sum((a.conjugate() * b).imag for a, b in zip(polygon, polygon[1:] + polygon[:1]))
        self._contour(_reverse(segments) if (area > 0) != counter else segments)

    def rect(self, left, bottom, right, top):
        self.shape((left, bottom), (left, top), (right, top), (right, bottom))

    def stroke(self, *points, scale=1):
        """Draw a smooth open spine of lines, quadratics and cubics."""
        def nib(t):
            length = hypot(t.real, t.imag)
            # The steeper the spine, the closer the stroke gets to the
            # vertical stem weight. Terminals are normal to the tangent.
            width = self.h + (self.s - self.h) * (t.imag / length) ** 2
            return 1j * t * (.5 * width * scale / length)

        left = _segments(points, self.factor, nib)
        right = _reverse(_segments(points, self.factor, lambda t: -nib(t)))
        self._contour([*left, (left[-1][-1], right[0][0]), *right])

    def glyph(self):
        glyph = self.pen.glyph()
        if glyph.numberOfContours > 1:
            glyph.flags[0] |= flagOverlapSimple
        return glyph
