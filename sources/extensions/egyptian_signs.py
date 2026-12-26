"""Geometric Sora drawings for frequently used Egyptian signs.

Coordinates are relative to the capital midline. The pen writes clockwise
outer contours, as in the TrueType Sora masters.
"""

from math import cos, pi, sin

from fontTools.pens.ttGlyphPen import TTGlyphPen


class Sign:
    def __init__(self, weight):
        self.pen = TTGlyphPen(None)
        self.stem = {100: 22, 400: 58, 800: 96}[weight]
        self.bar = self.stem * .9

    def contour(self, start, *segments):
        self.pen.moveTo(start)
        for segment in segments:
            if len(segment) == 2:
                self.pen.lineTo(segment)
            else:
                self.pen.qCurveTo(segment[:2], segment[2:])
        self.pen.closePath()

    def rect(self, x, y, width, height):
        x0, x1 = x - width / 2, x + width / 2
        y0, y1 = y - height / 2, y + height / 2
        self.contour((x0, y0), (x0, y1), (x1, y1), (x1, y0))

    def oval(self, x, y, rx, ry, reverse=False):
        # As in the Latin O, flatten the flanks slightly at mid-height.
        t = -1 if reverse else 1
        self.pen.moveTo((x, y + ry))
        for dx, dy in ((t, 1), (t, -1), (-t, -1), (-t, 1)):
            a, b = dx * rx, dy * ry
            midway = (x + a * .73, y + b * .72)
            if dx == t * dy:
                self.pen.qCurveTo((x + a * .46, y + b), midway)
                self.pen.qCurveTo((x + a, y + b * .44), (x + a, y))
            else:
                self.pen.qCurveTo((x + a, y + b * .44), midway)
                self.pen.qCurveTo((x + a * .46, y + b), (x, y + b))
        self.pen.closePath()

    def ring(self, x, y, radius, stroke):
        self.oval(x, y, radius, radius)
        self.oval(x, y, radius - stroke, radius - .90 * stroke, True)

    def disk(self, sign):
        s = self.stem
        radius = 240 + .48 * s
        self.ring(0, 0, radius, s)
        if sign == "𓇳":
            self.oval(0, 0, 36 + s * .42, 36 + s * .42)
        elif sign == "𓊖":
            # Two roads meet inside the walls of the town.
            a, h = 173 - s * .10, .29 * s
            for d in (-1, 1):
                self.contour((-a - d * h, -d * a + h), (a - d * h, d * a + h),
                             (a + d * h, d * a - h), (-a + d * h, -d * a - h))
        else:
            for y in (-113, 0, 113):
                self.rect(0, y, 406 if y else 456, .7 * self.bar)
        return 710

    def ankh(self):
        # S34. The sides of the loop meet at the crossing. Keep a narrow
        # waist even in ExtraBold, and finish the arms on vertical cuts.
        s, h = self.stem * 1.14, self.bar * .56
        a, t = 141 + .48 * s, 342 + .42 * s
        self.contour((0, t), (a, t, a, 211), (a, 122, .33 * s, -27),
                     (-.33 * s, -27), (-a, 122, -a, 211), (-a, t, 0, t))
        self.contour((0, t - .92 * s), (s - a, t - .92 * s, s - a, 211),
                     (s - a, 153, 0, 8 + .69 * s), (a - s, 153, a - s, 211),
                     (a - s, t - .92 * s, 0, t - .92 * s))
        self.contour((-222, -h), (-222, h), (0, .86 * h), (222, h), (222, -h), (0, -.86 * h))
        self.contour((-.57 * s, -365), (-.47 * s, 0), (.47 * s, 0), (.57 * s, -365))
        return 610

    def eye(self, marked):
        # D4 and D10 share the same lid, pupil and gently lifted corner.
        s = self.stem * .64
        y, r = (147 if marked else 0), 113 + .36 * s
        # Anchor the temple cut and grow the pupil ring into the aperture.
        self.contour((-429, y - 62 + s), (-234, y + r, -76, y + r),
                     (55, y + r, 235, y + 12), (338, y - 2, 429, y - 2),
                     (429, y - 2 - s), (219, y - 33 - s, 32, y - r),
                     (-124, y - r - 26, -284, y - 66), (-355, y - 62, -429, y - 62))
        # The aperture remains generous on either side of the iris.
        self.contour((-309 + s, y - 29), (-184, y - r + s - 21, 9, y - r + s),
                     (164, y - 55 + s * .36, 283 - s, y - 35),
                     (84, y + r - s, -76, y + r - s), (-186, y + r - s, -309 + s, y - 29))
        self.ring(-79, y - 5, r - .32 * s, s)
        if marked:
            self.contour((-435, 200 + .92 * s), (-209, 378 + s * .37, -81, 378 + s * .37),
                         (67, 378 + s * .37, 243, 295), (348, 253, 435, 253),
                         (435, 253 - s), (350, 253 - s, 221, 295 - s),
                         (56, 378 - s * .56, -81, 378 - s * .56), (-209, 378 - s * .56, -435, 200))
            self.contour((-146, 49), (-146 + s, 49), (-146 + s, -373),
                         (-153, -373), (-156, -136, -273, -72), (-273, -72 + s), (-146, -70 + s, -146, 49))
            self.contour((-25 - s, 55), (-25, 55), (231, -236),
                         (336, -372, 390, -263), (417, -199, 356, -179),
                         (307, -164, 290, -228), (290 - s, -228),
                         (280 - s, -135, 359, -135),
                         (427 + s, -133, 390 + s * .56, -274),
                         (334, -365 - s, 231 - s, -249))
        return 1050

    def mouth(self):
        s = self.stem
        h = 108 + self.bar * .50
        self.contour((-422, -s * .16), (-422, s * .16), (-261, h, 0, h),
                     (261, h, 422, s * .16), (422, -s * .16), (261, -h, 0, -h), (-261, -h, -422, -s * .16))
        a, b = 422 - s * 1.41, h - self.bar
        self.contour((-a, 0), (-a * .54, -b, 0, -b), (a * .54, -b, a, 0),
                     (a * .54, b, 0, b), (-a * .54, b, -a, 0))
        return 1000

    def scarab(self):
        # L1. The central seam splits the two wing cases below the thorax.
        w = self.stem * .73
        a = 166 + .42 * w
        self.oval(0, 229, 89 + .42 * w, 84 + .42 * w)
        self.oval(0, 229, 89 - .58 * w, 84 - .58 * w, True)
        self.contour((-a, 38), (-a, 163, 0, 163), (a, 163, a, 38),
                     (a, -168), (a, -296, 0, -310), (-a, -296, -a, -168))
        # The top edge of the seam stays fixed as the wing cases thicken.
        b = a - w
        self.contour((-b, 26), (0, 44), (b, 26), (b, 163 - w, 0, 163 - w),
                     (-b, 163 - w, -b, 26))
        # Six bent legs, with short flat cuts at the toes.
        for d in (-1, 1):
            def side(*points, d=d):
                entry = [(d * x, y) for x, y in points]
                self.contour(*(entry if d == 1 else reversed(entry)))
            side((134, 84), (134, 84 + w), (247 - w, 84 + w), (104, 350),
                 (104 + .92 * w, 350 + .42 * w), (257 + .42 * w, 138), (257 + .42 * w, 84))
            side((157, 0), (257, -42), (340, -186), (340 - w, -186),
                 (257 - .69 * w, -42 - .58 * w), (157, -w))
            side((155, -133), (274 + .47 * w, -218), (206 + .75 * w, -365),
                 (206 - .25 * w, -365), (274 - .68 * w, -218 - .36 * w), (145, -133 - w))
            def half(x, y, d=d):
                return d * x, y
            stem = .42 * w
            self.pen.moveTo(half(stem, 44 - w))
            if d == 1:
                self.pen.lineTo(half(stem, w - 310))
                self.pen.qCurveTo(half(b, w - 296), half(b, -168))
                self.pen.lineTo(half(b, 26 - w))
            else:
                self.pen.lineTo(half(b, 26 - w))
                self.pen.lineTo(half(b, -168))
                self.pen.qCurveTo(half(b, w - 296), half(stem, w - 310))
            self.pen.closePath()
        return 830

    def water(self, count):
        # Seven peaks. Cut both ends parallel to the baseline.
        h = self.stem * .45
        for row in range(count):
            y = (2 * row - count + 1) * 132
            peaks = [(i * 60, y + (48 if i % 2 == 0 else -48)) for i in range(-6, 7)]
            self.contour((-420 - .6 * h, y - 48 - h), *((x, z + h) for x, z in peaks),
                         (420 + .6 * h, y - 48 - h), (420 - .68 * h, y - 48 - h),
                         *((x, z - h) for x, z in reversed(peaks)), (-420 + .68 * h, y - 48 - h))
        return 1040

    def sky(self):
        s, h = self.stem, self.bar
        self.contour((-432, -142), (-432, 142), (432, 142), (432, -142),
                     (384 - s, 26 - h), (s - 384, 26 - h))
        self.contour((s - 432, 26), (432 - s, 26), (432 - s, 142 - h), (s - 432, 142 - h))
        return 1020

    def star(self, enclosed):
        if enclosed:
            self.ring(0, 0, 383, self.stem * .81)
        # Five flat-ended rays, with a small common center.
        r = (363 - self.stem * .39) if enclosed else 353
        t = self.stem * .40
        points = []
        for i in range(5):
            angle = pi / 2 - i * 2 * pi / 5
            direction = complex(cos(angle), sin(angle))
            for p in (complex(r, .54 * t), complex(r, -.54 * t), complex(1.43 * t, -1.04 * t)):
                z = direction * p
                points.append((z.real, z.imag - (0 if enclosed else 30)))
        self.contour(*points)
        return 932 if enclosed else 878

    def loaf(self, bowl):
        s = self.stem
        a, b = (425, 148) if bowl else (255, 133)
        if bowl:
            self.contour((-a, b), (a, b), (a, b - .5 * s), (290, -b, 0, -b),
                         (-290, -b, -a, b - .5 * s))
            self.contour((1.38 * s - a, b - self.bar), (-236 + s, self.bar - b, 0, self.bar - b),
                         (236 - s, self.bar - b, a - 1.38 * s, b - self.bar))
        else:
            self.contour((-a, -b), (-a, 21, -182, 75), (-109, b, 0, b),
                         (109, b, 182, 75), (a, 21, a, -b))
            self.contour((s - a, self.bar - b), (a - s, self.bar - b),
                         (a - 1.15 * s, b - self.bar, 0, b - self.bar),
                         (1.15 * s - a, b - self.bar, s - a, self.bar - b))
        return a * 2 + 152

    def frame(self, sign):
        s, h = self.stem, self.bar
        a, b = (137, 184) if sign == "𓊪" else (429, 149)
        self.rect(0, 0, 2 * a, 2 * b)
        self.contour((s - a, h - b), (a - s, h - b), (a - s, b - h), (s - a, b - h))
        return a * 2 + 164

    def house(self):
        s, h = self.stem, self.bar
        self.contour((-428, -224), (-428, 224), (428, 224), (428, -224), (121, -224),
                     (121, h - 224), (428 - s, h - 224), (428 - s, 224 - h),
                     (s - 428, 224 - h), (s - 428, h - 224), (-121, h - 224), (-121, -224))
        return 1020

    def strokes(self, sign):
        s = self.stem
        if sign == "𓏤":
            self.rect(0, 0, s, 360)
            return 246
        for x in (-98, 98):
            d = 69 if sign == "𓏭" else 0
            self.contour((x + d - s / 2, -180), (x - d - s / 2, 180),
                         (x - d + s / 2, 180), (x + d + s / 2, -180))
        return 446 + 2 * d

    def glyph(self, char):
        if char == "\U000133E6":
            # Z002A echoes the three flat-ended Sora strokes. Keep the
            # outline bars of Z015B distinct when both occupy a full cell.
            for x in (-154, 0, 154):
                self.rect(x, 0, self.stem, 330)
            width = 546
        elif char == "\U000143DF":
            # Give the round tambourine a wider rim and larger diameter
            # than the ball Y024, retaining the plain circular silhouette.
            self.ring(0, 0, 269 + .4 * self.stem, self.stem)
            width = 752
        elif char == "𓋹":
            width = self.ankh()
        elif char == "𓆣":
            width = self.scarab()
        elif char in "𓁹𓂀":
            width = self.eye(char == "𓂀")
        elif char == "𓂋":
            width = self.mouth()
        elif char in "𓇳𓊖𓐍":
            width = self.disk(char)
        elif char in "𓈖𓈗":
            width = self.water(1 if char == "𓈖" else 3)
        elif char == "𓇯":
            width = self.sky()
        elif char in "𓇼𓇽":
            width = self.star(char == "𓇽")
        elif char in "𓏏𓎟":
            width = self.loaf(char == "𓎟")
        elif char in "𓊪𓈙":
            width = self.frame(char)
        elif char == "𓉐":
            width = self.house()
        elif char in "𓏤𓏭𓏮":
            width = self.strokes(char)
        else:
            return None
        glyph = self.pen.glyph()
        glyph.coordinates.translate((width // 2, 365))
        return glyph, width
