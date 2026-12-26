"""Cubic stroke construction for Sora's Tibetan script."""

from copy import copy
from math import radians, tan

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.roundingPen import RoundingPen
from fontTools.pens.transformPen import TransformPen


class Pen:
    def __init__(self, glyph, weight, italic=False):
        self.index = (100, 400, 800).index(weight)
        self.s = self.opt(30, 86, 137)
        self.h = self.opt(27, 76, 116)
        shear = tan(radians(9)) if italic else 0
        self.out = TransformPen(RoundingPen(glyph.getPen()), (1, 0, shear, 1, -365 * shear, 0))

    def opt(self, thin, regular, heavy):
        return (thin, regular, heavy)[self.index]

    def fit(self, sx=1, sy=1, dx=0, dy=0):
        """Place a component before applying the slant to the whole stack."""
        other = copy(self)
        other.out = TransformPen(self.out, (sx, 0, 0, sy, dx, dy))
        if sx * sy < 0:
            other.out = ReverseContourPen(other.out)
        return other

    def shape(self, start, *segments, counter=False):
        contour = RecordingPen()
        contour.moveTo(start)
        for seg in segments:
            if len(seg) == 2:
                contour.lineTo(seg)
            else:
                contour.curveTo(seg[:2], seg[2:4], seg[4:])
        contour.closePath()
        area = AreaPen()
        contour.replay(area)
        contour.replay(ReverseContourPen(self.out) if (area.value < 0) != counter else self.out)

    def rect(self, left, bottom, right, top):
        self.shape((left, bottom), (right, bottom), (right, top), (left, top))

    def _ellipse(self, x, y, rx, ry, counter=False):
        # Fuller shoulders than a circle, like the round lowercase in Sora.
        a, b = .57 * rx, .57 * ry
        self.shape((x, y - ry), (x + a, y - ry, x + rx, y - b, x + rx, y),
                   (x + rx, y + b, x + a, y + ry, x, y + ry),
                   (x - a, y + ry, x - rx, y + b, x - rx, y),
                   (x - rx, y - b, x - a, y - ry, x, y - ry), counter=counter)

    def disc(self, x, y, r):
        self._ellipse(x, y, r, r)

    def oval(self, x, y, rx, ry, scale=1):
        s, h = self.s * scale / 2, self.h * scale / 2
        self._ellipse(x, y, rx + s, ry + h)
        self._ellipse(x, y, rx - s, ry - h, True)

    def stroke(self, start, *segments, scale=1):
        """Offset a smooth centre line with perpendicular square cuts."""
        def offset(tangent):
            unit = tangent / abs(tangent)
            return .5j * unit * scale * (self.h + (self.s - self.h) * unit.imag**2)

        def edges(points, t):
            while len(points) > 2:
                points = [a + (b - a) * t for a, b in zip(points, points[1:])]
            delta = points[1] - points[0]
            centre = points[0] + t * delta
            shift = offset(delta)
            return centre + shift, centre - shift

        def xy(z):
            return z.real, z.imag

        here = complex(*start)
        left, right = [], []
        for segment in segments:
            path = [here] + [complex(x, y) for x, y in zip(segment[::2], segment[1::2], strict=True)]
            here = path[-1]
            if len(path) == 2:
                shift = offset(here - path[0])
                left.append((path[0] + shift, here + shift))
                right.append((path[0] - shift, here - shift))
            else:
                # Fit through the third-points of each short span. Fixed
                # subdivisions keep corresponding curves in all three masters.
                samples = [edges(path, i / 9) for i in range(10)]
                for side, row in zip((left, right), zip(*samples)):
                    for i in (0, 3, 6):
                        a, b, c, d = row[i:i + 4]
                        first = (-5*a + 18*b - 9*c + 2*d) / 6
                        last = (2*a - 9*b + 18*c - 5*d) / 6
                        side.append((a, first, last, d))
        self.out.moveTo(xy(right[0][0]))
        for row in (right, [seg[::-1] for seg in reversed(left)]):
            for seg in row:
                if len(seg) == 2:
                    self.out.lineTo(xy(seg[-1]))
                else:
                    self.out.curveTo(*(xy(z) for z in seg[1:]))
            if row is right:
                self.out.lineTo(xy(left[-1][-1]))
        self.out.closePath()
