"""Draw in reading coordinates. x crosses the column and y runs down it."""

from math import radians, tan

from fontTools.pens.boundsPen import ControlBoundsPen
from fontTools.pens.teePen import TeePen
from fontTools.pens.roundingPen import RoundingPen
from fontTools.pens.transformPen import TransformPen


class Pen:
    def __init__(self, glyph, weight, italic):
        # Leave more space between teeth in the heavy master. Reduce the
        # contrast of the cross strokes as in Sora's H, retaining flat cuts.
        self.index = (100, 400, 800).index(weight)
        self.stem = (32, 94, 166)[self.index]
        self.scale = (.96, 1, 1.14)[self.index]
        self.bar = (30, 84, 142)[self.index] / self.scale
        self.radius = (34, 62, 90)[self.index]
        shear = tan(radians(9)) if italic else 0
        # Sideways storage for Mongolian text layout. Shear about the spine,
        # keeping the entry and exit coincident in the two styles.
        self.bounds = ControlBoundsPen(None)
        self.out = TeePen(self.bounds, TransformPen(
            RoundingPen(glyph.getPen()), (shear, 1, self.scale, 0, 0, 365)))
        self.glyph = glyph

    def advance(self, height):
        self.glyph.width = round(height * self.scale)

    def spine(self, top, bottom):
        self.stroke((0, top), (0, bottom))

    def join(self, top, height):
        # Thin shared consonant clusters can start 20 units inside their
        # advance. Match the overlap of the shared Mongolian spine.
        self.spine(top, height + (44, 36, 32)[self.index])

    def shape(self, start, *segments):
        """An ink contour in counterclockwise reading coordinates."""
        self.out.moveTo(start)
        for segment in segments:
            if len(segment) == 2:
                self.out.lineTo(segment)
            else:
                self.out.curveTo(segment[:2], segment[2:4], segment[4:])
        self.out.closePath()

    def stroke(self, start, *segments):
        """A straight or smoothly curved stroke, with square terminals.

        Offset the two ends of each cubic along the normals. The change in
        radius also shortens the inside handles on quarter turns.
        """
        def offset(direction):
            unit = direction / abs(direction)
            return .5j * complex(unit.real * self.bar, unit.imag * self.stem)

        def xy(z):
            return z.real, z.imag

        here = complex(*start)
        sides = [[], []]
        for segment in segments:
            end = complex(*segment[-2:])
            if len(segment) == 2:
                d = offset(end - here)
                for side, delta in zip(sides, (d, -d)):
                    side.append((here + delta, end + delta))
            else:
                a, b = complex(*segment[:2]), complex(*segment[2:4])
                u, v = a - here, end - b
                p, q = offset(u), offset(v)
                # For nearly parallel tangents retain the original handles.
                turn = (q - p) * .56
                du, dv = (turn / u).real, (turn / v).real
                for side, sign in zip(sides, (1, -1)):
                    side.append((here + sign*p, a + sign*(p + du*u),
                                 b + sign*(q - dv*v), end + sign*q))
            here = end

        front, back = sides
        self.out.moveTo(xy(front[0][0]))
        for side in (front, [span[::-1] for span in reversed(back)]):
            if side is not front:
                self.out.lineTo(xy(side[0][0]))
            for span in side:
                if len(span) == 2:
                    self.out.lineTo(xy(span[1]))
                else:
                    self.out.curveTo(*(xy(z) for z in span[1:]))
        self.out.closePath()

    def oval(self, x, y, rx, ry, *, counter=False):
        # Slightly full shoulders, as in the lowercase o.
        if counter:
            rx = -rx
        a, b = .57 * rx, .57 * ry
        self.out.moveTo((x + rx, y))
        self.out.curveTo((x + rx, y - b), (x + a, y - ry), (x, y - ry))
        self.out.curveTo((x - a, y - ry), (x - rx, y - b), (x - rx, y))
        self.out.curveTo((x - rx, y + b), (x - a, y + ry), (x, y + ry))
        self.out.curveTo((x + a, y + ry), (x + rx, y + b), (x + rx, y))
        self.out.closePath()

    def dot(self, x, y):
        self.oval(x, y, self.radius, self.radius * .96 / self.scale)

    def ring(self, x, y, *, max_radius=135):
        # The open circle must stay distinct from a dot at text sizes.
        r = (92, 120, 135)[self.index]
        inner = r - (27, 62, 82)[self.index]
        # Limit the outside only when space is tight. Preserve the opening.
        r = min(r, max_radius)
        self.oval(x, y, r, r / self.scale)
        self.oval(x, y, inner, inner / self.scale, counter=True)

    def finish(self, height, first, last):
        """Set outer bearings in upright space, keeping internal joins flush."""
        _, top, _, bottom = self.bounds.bounds
        side = (74, 66, 56)[self.index]
        dx = round(side - top * self.scale) if first else 0
        if dx:
            self.glyph.move((dx, 0))
        self.glyph.width = dx + round(bottom * self.scale + side if last else height * self.scale)
