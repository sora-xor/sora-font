"""Sora Thaana. Original cubic outlines for Divehi on the Sora master grid.

The consonants rise to just below the Latin x-height. Their vowels occupy
the space of ascenders and descenders. All dimensions run Thin, Regular,
ExtraBold, with more width reserved for small counters in the heavy master.
"""

from math import floor, radians, tan

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen


class _Drawing:
    def __init__(self, font, weight, italic):
        self.font = font
        self.index = (100, 400, 800).index(weight)
        self.skew = tan(radians(9)) if italic else 0
        # Follow the vertical and horizontal strokes of Sora's lowercase o.
        self.s = self.opt(32, 94, 162)
        self.h = self.opt(30, 84, 140)
        self.side = self.opt(54, 40, 28)
        self.categories = font.lib.setdefault("public.openTypeCategories", {})

    def opt(self, thin, regular, bold):
        return (thin, regular, bold)[self.index]

    def new(self, code, mark=False):
        self.g = self.font.newGlyph(f"uni{code:04X}")
        self.g.unicodes = [code]
        self.categories[self.g.name] = "mark" if mark else "base"

    def path(self, start, *segments, hole=False):
        path = RecordingPen()
        path.moveTo(start)
        for segment in segments:
            if len(segment) == 2:
                path.lineTo(segment)
            else:
                x1, y1, x2, y2, x, y = segment
                path.curveTo((x1, y1), (x2, y2), (x, y))
        path.closePath()
        area = AreaPen()
        path.replay(area)
        pen = self.g.getPen()
        path.replay(ReverseContourPen(pen) if (area.value < 0) != hole else pen)

    def oval(self, x, y, rx, ry, tilt=0, hole=False):
        # Broad shoulders like o. Tilt the loop independently of the italic.
        def p(u, v):
            return x + u * rx + tilt * v, y + v * ry

        k = .59
        self.path(p(0, -1), (*p( k, -1), *p( 1, -k), *p( 1, 0)),
                  (*p( 1,  k), *p( k,  1), *p( 0, 1)),
                  (*p(-k,  1), *p(-1,  k), *p(-1, 0)),
                  (*p(-1, -k), *p(-k, -1), *p(0, -1)), hole=hole)

    def stroke(self, start, *parts, width=None, inset_start=0, inset_end=0):
        """Offset a spine, keeping the same cubic joins in each master.

        At sharp turns, meet the two inside edges and clip the outside
        corner to a flat, as on the apex of Sora's v. Inset the end of a
        stroke that disappears into a loop so the cap stays inside the ring.
        """
        def unit(v):
            return v / abs(v)

        def xy(z):
            return z.real, z.imag

        def turn(u, v):
            # Tangent of half the angle between two unit vectors.
            return (v / u).imag / (1 + (v / u).real)

        segments = []
        p = complex(*start)
        for part in parts:
            points = [p, *(complex(x, y) for x, y in zip(part[::2], part[1::2]))]
            segments.append(points)
            p = points[-1]

        def edge(curves, first, last):
            radius = (width or self.s) / 2
            previous = 0
            for i, curve in enumerate(curves):
                p, q = curve[0], curve[-1]
                u = unit(curve[1] - p)
                v = unit(q - curve[-2])
                if not i:
                    start = p + 1j * radius * u
                    # Carry the taper through the inside handle where the
                    # return enters a counter. Nearly tangent strokes can
                    # otherwise cross its rim twice between masters.
                    tip = start - 1j * first * u
                    if first and len(curves) > 1:
                        start = tip
                    yield xy(tip)
                end = q + 1j * radius * v
                join = 0
                corner = None
                if i + 1 < len(curves):
                    w = unit(curves[i + 1][1] - q)
                    join = radius * turn(v, w)
                    if join < -.01:
                        join *= .32
                        corner = q + (1j * radius + join) * w
                    else:
                        # Avoid an overshoot inside tight reversals.
                        join = min(join, .54 * min(abs(p - q), abs(curves[i + 1][-1] - q)))
                    end -= join * v
                tip = end - 1j * last * v if i == len(curves) - 1 else end
                if len(curve) == 2:
                    yield xy(tip)
                else:
                    # Shorten the inside handles and lengthen the outside.
                    bend = .59 * radius * turn(u, v)
                    a = max(8, abs(curve[1] - p) - bend - max(0, previous) * .65)
                    b = max(8, abs(curve[2] - q) - bend - max(0, join) * .65)
                    yield (*xy(start + a * u), *xy(end - b * v), *xy(tip))
                previous = join
                start = corner if corner is not None else end
                if corner is not None:
                    yield xy(corner)

        self.path(*edge(segments, inset_start, inset_end),
                  *edge([s[::-1] for s in reversed(segments)], inset_end, inset_start))

    def dot(self, x, y, r):
        # Slightly wider than tall, as on Sora's i.
        self.oval(x, y, r * 1.05, r)

    def accent(self, x, count):
        """Permanent consonant dots sit inside the movable vowel marks."""
        r = self.opt(32, 47, 58) if count == 1 else self.opt(27, 38, 44)
        y = self.g.getBounds().yMax + self.opt(52, 44, 34) + r
        if self.g.unicode in (0x079D, 0x079F):  # Above the long low bar of seenu.
            y = 228 + self.h / 2 + 65 + r
        if count == 1:
            self.dot(x, y, r)
        else:
            pitch = 2 * r + self.opt(54, 42, 37)
            self.dot(x - pitch / 2, y, r)
            self.dot(x + pitch / 2, y, r)
            if count == 3:
                self.dot(x, y + pitch * .84, r)

    def place(self, dx, dy):
        # Keep identical advances in both styles. Pivot around mid x-height.
        for contour in self.g:
            for point in contour:
                point.y = round(point.y + dy)
                point.x = round(point.x + dx + self.skew * (point.y - 267))

    def anchor(self, name, x, y):
        self.g.appendAnchor(dict(name=name, x=round(x + self.skew * (y - 267)), y=round(y)))

    def vowels(self, width, bottom, top, shift):
        above = min(self.above_limit, top + self.opt(64, 58, 48))
        # Faafu and paviyani have high zigzags, qaafu has two dots. Their
        # double vowels need extra clearance beside high italic punctuation.
        inset = {0x078A: 20, 0x0795: 20, 0x07A4: 10}.get(self.g.unicode, 0) if self.skew else 0
        self.anchor("thaaAbove", width / 2 + shift - inset, above)
        self.anchor("thaaBelow", width / 2 - shift, bottom - self.opt(56, 48, 38))

    def finish(self, shift):
        box = self.g.getBounds()
        ink = box.xMax - box.xMin
        width = max(self.opt(498, 530, 563), round(ink + 2 * self.side))
        self.g.width = width
        lift = max(0, -25 - box.yMin)
        self.place((width - ink) / 2 - box.xMin, lift)
        self.vowels(width, min(box.yMin + lift, 0), max(box.yMax + lift, 404), shift)


def _haa(d):
    d.stroke((0, d.s / 2), (174, 87 + d.s / 2, 352, 253, 450, 414))


def _stem(d, x=362, y=304):
    """Common rising tail and head knot of shaviyani, noonu and yaa."""
    s = d.s
    d.stroke((0, s / 2 - 12), (.39 * x, s / 2 + 21, .77 * x, y - 110, x, y))
    r = d.opt(44, 76, 101)
    d.oval(x - r * .27, y + r * .21, r, .89 * r)


def _teeth(d, cp):
    _stem(d)
    x = d.opt(555, 581, 627)
    if cp == 0x0794:  # yaa
        d.stroke((345, 298), (455, 298, x - 60, 332, x, 396),
                 (x - 10, 270, x - 41, 158, x - 145, 58))
    else:
        d.stroke((345, 298), (466, 298, x - 42, 320, x, 431), width=d.h)
        if cp == 0x0782:  # noonu
            d.stroke((x - 66, 324), (x + 53, 240, x + 168, 291, x + 219, 441), width=d.h)


def _raa(d, curled=False):
    if curled:
        _foot(d, 292, 294, (373, 332, 440, 383, 539, 418))
        x, y = 292, 294
    else:
        d.stroke((0, d.s / 2 - 12), (220, 58 + d.s / 2, 369, 333, 589, 421))
        x, y = 329, 265
    d.stroke((x - 85, y + 104), (x - 21, y + 8, x + 61, y - 28, x + 197, y - 28), width=d.h)


def _baa(d, curled=False):
    # Two lobes, a single diagonal divider and a continuous lower curve.
    w = d.opt(520, 550, 626)
    low = d.opt(170, 196, 232) if curled else d.h / 2 - 10
    high = d.opt(410, 412, 421) + (d.opt(31, 54, 80) if curled else 0)
    mid = (low + high) / 2
    t = d.h * (.79 if curled else 1)
    d.stroke((w * .52, high - 84), (w * .46, high - 43, w * .4, high - 32, w * .32, high - 32),
             (w * .14, high - 32, 0, mid + 62, 0, mid - 18),
             (0, low + 45, w * .11, low, w * .32, low),
             (w * .68, low, w, mid - 49, w, high - 118),
             (w, high - 45, w - 48, high, w - 116, high),
             (w - 236, high, w * .4, mid, w * .29, low), width=t)
    if curled:
        _foot(d, w * .29, low)


def _lhaviyani(d):
    d.stroke((0, d.s / 2 - 12), (162, d.s / 2 + 30, 374, 229, 519, 403))
    d.stroke((357, 226), (274, 232, 221, 274, 221, 351),
             (221, 408, 244, 446, 297, 480), width=d.h)


def _vee(d, inverted):
    # Kaafu and alifu reflect one another, like the two diagonals of v.
    w = d.opt(406, 456, 532)
    top = d.opt(418, 436, 465)

    def p(x, y):
        return (w - x, top - y) if inverted else (x, y)

    d.stroke(p(123, top - 53), (*p(119, 263), *p(70, 142), *p(0, 47)),
             (*p(154, 96), *p(w - 95, 243), *p(w, top - 12)))


def _vaavu(d):
    # Follow the tangent of the lower right quadrant into the bowl.
    x, y = d.opt(329, 356, 396), 307
    s, h = d.opt(32, 92, 152), d.opt(30, 84, 141)
    rx, ry = d.opt(133, 176, 216), d.opt(119, 155, 188)
    d.oval(x, y, rx, ry, 40)
    d.oval(x, y, rx - s, ry - h, 40 * (1 - h / ry), True)
    a = x + .71 * (rx - s / 2 - 40 * (1 - h / (2 * ry)))
    b = y - .71 * (ry - h / 2)
    inset = d.opt(4, 10, 16)
    a += .25 * inset
    b -= .39 * inset
    d.stroke((0, h / 2 - 10), (123, h / 2 + 24, a - 115, b - 78, a, b),
             width=h, inset_end=inset)


def _meemu(d):
    x = d.opt(435, 456, 483)
    high = d.opt(391, 400, 409)
    d.stroke((144, high), (x - 117, high), (x - 39, high, x, high - 25, x, high - 87),
             (x, 228, 194, 108 + d.h / 2, 0, d.h / 2), width=d.h)


def _faafu(d):
    t = d.opt(29, 72, 99)
    x = d.opt(299, 328, 365)
    d.stroke((0, t / 2 - 8), (133, t / 2 + 45, x - 64, 146, x + 17, 221),
             (x - 91, 286), (x + 67, 376), (x - 38, 444), (x + 117, 550), width=t)


def _dhaalu(d, curled=False):
    x = 295 if curled else 340
    y = 268
    if curled:
        _foot(d, x, y)
        d.oval(x - 12, y + 9, d.s * .35 + 23, d.s * .31 + 24)
    else:
        _stem(d, x, y)
    t = d.opt(30, 80, 122)
    d.stroke((x, y), (x + 156, y, x + 228, 311, x + 228, 376),
             (x + 228, 426, x + 196, 452, x + 150, 465), width=t)
    d.stroke((x + 118, 456), (x + 292, 528), width=t)


def _thaa(d, tall=False):
    # The terminal of the return meets the outer edge of the eye.
    s, h = d.s, d.h
    x = d.opt(392, 437, 488)
    y = 329
    rx, ry = d.opt(136, 168, 204), d.opt(107, 129, 156)
    d.oval(x, y, rx, ry, 47)
    d.oval(x, y, rx - .91 * s, ry - .83 * h, 47 * (1 - .83 * h / ry), True)
    t = d.opt(30, 78, 116)
    a = d.opt(190, 204, 216)
    inset = 0 if tall else d.opt(6, 12, 15)
    end = (x + 192, 572) if tall else (x + 47, y + ry - t / 2 + inset / 2)
    d.stroke((0, t / 2 + 9), (96, t / 2 - 24, a + 31, t / 2 + 4, a + 31, 135),
             (a + 31, 172, a - 8, 193, a - 62, 216),
             (a - 6, 307, x - 74, end[1] - (126 if tall else 0), *end),
             width=t, inset_end=inset)


def _laamu(d):
    x = d.opt(477, 514, 575)
    d.stroke((0, d.s / 2 - 12), (156, d.s / 2 + 34, x - 100, 250, x, 367),
             (x - 258, 367), (x - 196, 416, x - 151, 464, x - 124, 526), width=d.opt(31, 87, 136))


def _gaafu(d):
    y = d.h / 2 - 10
    x = d.opt(291, 315, 338)
    d.stroke((0, y + 24), (41, y + 5, 88, y, 145, y), (233, y, x, 81, x, 148),
             (x, 199, x - 71, 220, x - 71, 272),
             (x - 71, 322, x + 11, 368, x + 143, 427), width=d.h)


def _foot(d, x, y, arm=None):
    """The recurved baseline shared by four consonants."""
    h = d.opt(30, 80, 124)
    left = x - d.opt(207, 236, 251)
    low = h / 2 - 25
    head = [(x, y)] if not arm else [arm[4:], (*arm[2:4], *arm[:2], x, y)]
    d.stroke(*head, (x - 116, y - 54, left, 184, left, 112),
             (left, low + 39, left + 75, low, x + 6, low),
             (x + 83, low, x + 144, low + 10, x + 203, low + 29), width=h)


def _gnaviyani(d):
    _foot(d, 273, 304)
    d.oval(211, 342, 28 + d.s * .36, 28 + d.h * .35)
    d.stroke((211, 342), (266, 274), (408, 397), (463, 275),
             (541, 283, 634, 372, 678, 444), width=d.opt(31, 81, 122))


def _seenu(d):
    s, h = d.s, d.h
    d.stroke((0, 48 + .48 * s), (102, 83 + .5 * s, 147, 185, 147, 295))
    d.oval(130, 301, 33 + s * .39, 36 + s * .39)
    d.stroke((127, 266), (256, 238, 393, 228, 517, 228),
             (731, 228, 821, 285, 863, 436), width=h)


def _daviyani(d):
    t = d.opt(30, 82, 123)
    x = d.opt(279, 313, 369)
    d.stroke((x - 37, 469), (39, 332), (x, 265),
             (129, 213, 29, 184, 29, 119), (29, 49 + t / 2, 95, t / 2, 203, t / 2),
             (x + 66, t / 2), width=t)


def _naa(d):
    x = d.opt(225, 249, 279)
    rx, ry = d.opt(121, 147, 176), d.opt(104, 129, 156)
    d.oval(x, 353, rx, ry, 39)
    d.oval(x, 353, rx - d.s * .87, ry - d.h * .82, 39 * (1 - d.h * .82 / ry), True)
    y = d.h / 2 - 25
    right = x + rx - .87 * d.s / 2
    d.stroke((right, 353), (right - 39 * 145 / ry, 208, 27, 218, 27, 106),
             (27, y + 39, 103, y, 208, y), (300, y, 365, y + 35, 425, y + 94),
             width=d.h, inset_start=d.opt(6, 15, 22))


# Use the same underlying shape for extended letters, including the more
# compact head on thaa. Dots below tuck into the open side of the diagonal.
_DOTTED = {
    0x0795: (0x078A, 386, -1), 0x0798: (0x078C, 413, 3),
    0x0799: (0x0780, 420, -1), 0x079A: (0x0780, 394, 1),
    0x079B: (0x078B, 541, 1), 0x079C: (0x0783, 488, 1),
    0x079D: (0x0790, 470, 3), 0x079E: (0x0790, 470, -1),
    0x079F: (0x0790, 470, 1), 0x07A0: (0x078C, 410, -1),
    0x07A1: (0x078C, 424, 1), 0x07A2: (0x0787, 204, -1),
    0x07A3: (0x0787, 402, 1), 0x07A4: (0x078E, 376, 2),
    0x07A5: (0x0788, 380, 1),
}


def _letter(d, code):
    cp, x, count = _DOTTED.get(code, (code, 0, 0))
    d.new(code)
    if cp == 0x0780:
        _haa(d)
    elif cp in (0x0781, 0x0782, 0x0794):
        _teeth(d, cp)
    elif cp in (0x0783, 0x0792):
        _raa(d, cp == 0x0792)
    elif cp in (0x0784, 0x0793):
        _baa(d, cp == 0x0793)
    elif cp == 0x0785:
        _lhaviyani(d)
    elif cp in (0x0786, 0x0787):
        _vee(d, cp == 0x0787)
    elif cp == 0x0788:
        _vaavu(d)
    elif cp == 0x0789:
        _meemu(d)
    elif cp == 0x078A:
        _faafu(d)
    elif cp in (0x078B, 0x0796):
        _dhaalu(d, cp == 0x0796)
    elif cp in (0x078C, 0x0797):
        _thaa(d, cp == 0x0797)
    elif cp == 0x078D:
        _laamu(d)
    elif cp == 0x078E:
        _gaafu(d)
    elif cp == 0x078F:
        _gnaviyani(d)
    elif cp == 0x0790:
        _seenu(d)
    elif cp == 0x0791:
        _daviyani(d)
    elif cp == 0x07B1:
        _naa(d)
    if count < 0:
        r = d.opt(32, 46, 54)
        if cp == 0x0787:
            x = d.opt(159, 178, 212)
        d.dot(x, 51 if cp == 0x0790 else r - 16, r)
    elif count:
        if code in (0x0798, 0x079B):
            # Reserve a band for both consonant dots and a full vowel.
            limit = 426 if count == 3 else 506
            scale = min(1, limit / d.g.getBounds().yMax)
            for contour in d.g:
                for point in contour:
                    point.y *= scale
        d.accent(x, count)
    centered = cp in (0x0784, 0x0790, 0x0791, 0x0793, 0x07B1)
    d.finish(0 if centered else 24)


def _hook(d, x, t, reverse=False):
    """Short u and e have opposing terminals. Long vowels repeat the hook."""
    def p(u, v):
        return (x - u, 196 - v) if reverse else (x + u, v)

    d.stroke(p(-91, 188), p(17, 188),
             (*p(59, 188), *p(82, 172), *p(82, 140)),
             (*p(82, 92), *p(-2, 51), *p(-105, 8)), width=t)


def _mark(d, code):
    d.new(code, mark=True)
    t = d.opt(27, 60, 82)
    below = code in (0x07A8, 0x07A9)
    if code <= 0x07A9:
        # The two rows of a long i have to fit beneath descending letters.
        double = code in (0x07A7, 0x07A9)
        rise = (59 if below else 87) if double else 122
        for i in range(1 + double):
            x, y = 32 * i, -d.opt(72, 89, 100) * i
            d.stroke((x - 135, y), (x - 62, y + rise * .16,
                     x + 51, y + rise * .46, x + 135, y + rise), width=t * (.8 if double else 1))
    elif code <= 0x07AD:
        double = code in (0x07AB, 0x07AD)
        for x in (-130, 130) if double else (0,):
            _hook(d, x, t * (.86 if double else 1), code >= 0x07AC)
    elif code == 0x07AE:
        _hook(d, -74, t)
        _hook(d, 74, t, True)
    elif code == 0x07AF:
        t *= .9
        d.path((67, 15), (32, -8, -11, -21, -59, -21),
               (-131, -21, -171, 18, -171, 77), (-171, 170, -57, 239, 56, 239),
               (130, 239, 165, 203, 165, 147), (165, 119, 144, 87, 115, 64),
               (115 - .72 * t, 64 + .66 * t), (142 - t, 95 + .5 * t, 165 - t, 123, 165 - t, 147),
               (165 - t, 177 - .4 * t, 107 - t * .4, 239 - t, 56, 239 - t),
               (-18, 239 - t, -171 + t, 141, -171 + t, 77),
               (-171 + t, 38 + t * .5, -105 + t * .4, t - 21, -59, t - 21),
               (-23, t - 21, 10, t - 10, 38, t + 8))
    else:  # sukun
        d.oval(0, 0, 121, 109, 25)
        d.oval(0, 0, 121 - .88 * t, 109 - .8 * t, 25 - .18 * t, True)
    box = d.g.getBounds()
    d.place(-(box.xMin + box.xMax) / 2, -box.yMax if below else -box.yMin)
    d.anchor("_thaaBelow" if below else "_thaaAbove", 0, 0)


def extend(masters, italic):
    for weight, font in masters.items():
        # Restrict Glyphs' editing convention to the original glyphs in
        # the focused build. The full build sets the same filter earlier.
        for spec in font.lib.get("com.github.googlei18n.ufo2ft.filters", []):
            if spec["name"] == "eraseOpenCorners":
                spec.setdefault("include", sorted(font.keys()))
        for cp in (0x200C, 0x200D, 0x200E, 0x200F):
            if f"uni{cp:04X}" not in font:
                font.newGlyph(f"uni{cp:04X}").unicodes = [cp]
        d = _Drawing(font, weight, italic)
        # Reserve space up to Sora's ascender for the tallest actual vowel.
        # U+07AF is tallest in Thin and Regular, U+07AE in ExtraBold.
        marks = range(0x07A6, 0x07B1)
        for cp in marks:
            _mark(d, cp)
        tallest = max(font[f"uni{cp:04X}"].getBounds().yMax for cp in marks)
        d.above_limit = floor(font.info.ascender - tallest)
        for cp in (*range(0x0780, 0x07A6), 0x07B1):
            _letter(d, cp)
        d.g = font["uni25CC"]
        d.vowels(d.g.width, 0, font.info.xHeight, 0)
        font.glyphOrder = font.glyphOrder + [f"uni{cp:04X}" for cp in range(0x0780, 0x07B2)]
        font.features.text = font.features.text.replace(
            "languagesystem DFLT dflt;",
            "languagesystem DFLT dflt;\nlanguagesystem thaa dflt;\nlanguagesystem thaa DIV;", 1)
