"""Sora Arabic. Original cubic drawings on the 1000-unit Sora grid.

The unencoded forms of uni0628 are uni0628.init, uni0628.medi and
uni0628.fina. A join runs from y=0 to d.h, projecting 14 units over the
advance boundary. Additional languages can use the same Drawing helpers
and append their own joining rules after extend(masters, italic).
"""

from math import radians, tan

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from ufoLib2.objects import Anchor


class Drawing:
    def __init__(self, font, weight, italic, name, cp=None, form=""):
        self.index = (100, 400, 800).index(weight)
        self.skew = tan(radians(9)) if italic else 0
        self.s = self.opt(32, 94, 170)
        self.h = self.opt(30, 82, 144)
        self.side = self.opt(65, 52, 36)
        self.tooth = self.opt(325, 352, 400)
        self.depth = self.opt(202, 218, 230)
        self.dot = self.opt(65, 112, 154)
        self.left = form in ("init", "medi")
        self.right = form in ("medi", "fina")
        self.glyph = font.newGlyph(name)
        if cp is not None:
            self.glyph.unicodes = [cp]
        self.categories = font.lib.setdefault("public.openTypeCategories", {})
        self.categories[name] = "base"

    def opt(self, thin, regular, heavy):
        return (thin, regular, heavy)[self.index]

    def point(self, x, y):
        return round(x + self.skew * (y - 365)), round(y)

    def anchor(self, name, x, y):
        self.glyph.anchors.append(Anchor(*self.point(x, y), name=name))

    def anchors(self, x, top, bottom, suffix="", top_shift=0):
        self.anchor("arabTop" + suffix, x + top_shift, top + 58)
        self.anchor("arabBottom" + suffix, x, bottom - 58)

    def path(self, start, *segments, counter=False):
        """Normalize winding before overlapping the modular strokes."""
        path = RecordingPen()
        path.moveTo(self.point(*start))
        for seg in segments:
            if len(seg) == 2:
                path.lineTo(self.point(*seg))
            else:
                a, b, c, d, x, y = seg
                path.curveTo(self.point(a, b), self.point(c, d), self.point(x, y))
        path.closePath()
        area = AreaPen()
        path.replay(area)
        pen = self.glyph.getPen()
        path.replay(ReverseContourPen(pen) if (area.value < 0) != counter else pen)

    def rect(self, l, b, r, t):
        self.path((l, b), (r, b), (r, t), (l, t))

    def oval(self, x, y, rx, ry, counter=False):
        # Slightly full shoulders, as in Sora's o and i dot.
        a, b = rx * .586, ry * .586
        self.path((x, y - ry), (x + a, y - ry, x + rx, y - b, x + rx, y),
                  (x + rx, y + b, x + a, y + ry, x, y + ry),
                  (x - a, y + ry, x - rx, y + b, x - rx, y),
                  (x - rx, y - b, x - a, y - ry, x, y - ry), counter=counter)

    def dots(self, x, y, count=1):
        """Place one, two or three dots relative to the nearest edge of ink.

        Negative counts are below. Return the outer edge for vowel anchors.
        """
        sign = 1 if count > 0 else -1
        size = self.dot if abs(count) == 1 else self.opt(58, 96, 130)
        row = y + sign * (self.opt(74, 66, 55) + size / 2)
        pitch = size + self.opt(46, 35, 26)
        if abs(count) == 1:
            self.oval(x, row, size * .52, size / 2)
        else:
            for dx in (-pitch / 2, pitch / 2):
                self.oval(x + dx, row, size * .52, size / 2)
            if abs(count) == 3:
                row += sign * pitch * .89
                self.oval(x, row, size * .52, size / 2)
        return row + sign * size / 2

    def turn(self, x, top, end, bottom=0):
        """A vertical centred at x which rounds into the horizontal join.

        Mirror the bend for incoming strokes. Keep the inner radius positive
        at ExtraBold, even at the smaller teeth of seen.
        """
        sign = 1 if end > x else -1
        run = min(self.opt(115, 130, 154), abs(end - x) - 5)
        s, h = self.s / 2, self.h
        outer, inner = x - sign * s, x + sign * s
        knee = x + sign * run
        y = bottom + self.opt(148, 187, 224)
        self.path((outer, top), (outer, y),
                  (outer, bottom + .36 * (y - bottom), knee - sign * .65 * (run + s), bottom, knee, bottom),
                  (end, bottom), (end, bottom + h), (knee, bottom + h),
                  (knee - sign * .68 * (run - s), bottom + h, inner, y - .65 * (y - bottom - h), inner, y),
                  (inner, top))

    def entry(self, x):
        """An open right edge for the preceding letter, or a sidebearing."""
        if self.right:
            self.glyph.width = round(x + self.opt(139, 151, 174))
            self.turn(x, self.opt(156, 195, 232), self.glyph.width + 14)
        else:
            self.glyph.width = round(x + self.s / 2 + self.side)

    def bowl(self, l, r, left_top, right_top, bottom=0):
        """A wide flat-bottomed cup or the deeper, rounder bowl of noon."""
        s, h = self.s / 2, self.h
        radius = (r - l) * (.49 if bottom < 0 else .33)
        a, b = l + radius, r - radius
        y = bottom + (self.opt(248, 282, 312) if bottom < 0 else self.opt(180, 225, 252))
        inner = (radius - s) * .64
        outer = (radius + s) * .61
        v, u = (y - bottom) * .61, (y - bottom - h) * .64
        self.path((l - s, left_top), (l - s, y),
                  (l - s, y - v, a - outer, bottom, a, bottom), (b, bottom),
                  (b + outer, bottom, r + s, y - v, r + s, y), (r + s, right_top),
                  (r - s, right_top), (r - s, y),
                  (r - s, y - u, b + inner, bottom + h, b, bottom + h), (a, bottom + h),
                  (a - inner, bottom + h, l + s, y - u, l + s, y), (l + s, left_top))

    def ring(self, x, y, rx, ry):
        self.oval(x, y, rx, ry)
        self.oval(x, y, rx - self.s, ry - self.h, counter=True)


def _teeth(d, char):
    """Beh family, noon, lam and the short forms of yeh."""
    top = 730 if char == "ل" else d.tooth
    bottom = 0
    if d.left:
        x = d.opt(139, 151, 174)
        d.turn(x, top, -14)
        center = x
    else:
        deep = char in "نل"
        l = d.side + d.s / 2
        x = l + (d.opt(478, 501, 526) if deep else d.opt(658, 697, 741))
        bottom = -d.depth if deep else 0
        d.bowl(l, x, d.opt(188, 195, 212) if deep else d.tooth - 35, top, bottom)
        center = (l + x) / 2
    d.entry(x)
    if char == "ي" and d.left and not d.right:
        # Clear the end of a preceding reh or waw, as in جزيرة.
        d.glyph.width += d.opt(0, 6, 36)
    count = {"ب": -1, "ت": 2, "ث": 3, "ن": 1, "ي": -2}.get(char)
    if count:
        if count < 0:
            bottom = d.dots(center, bottom, count)
        else:
            top = d.dots(center, top if d.left else top - (155 if char == "ن" else 81), count)
    elif char == "ئ":
        top = _hamza(d, center, top + 48)
    d.anchors(center, top, bottom)


def _seen(d, char):
    l = d.side + d.s / 2
    pitch = d.opt(216, 245, 282)
    x = pitch * .58 if d.left else l + d.opt(469, 487, 508)
    height = d.tooth - 44
    if d.left:
        d.turn(x, height, -14)
    else:
        d.bowl(l, x, 178, height, -d.depth)
    for i in (0, 1):
        mid = x + (i + .5) * pitch
        # Bury the returning stroke's cap inside the first stroke so
        # their outlines do not share an edge in the variable font.
        d.turn(x + i * pitch, height - 14, mid + 12)
        d.turn(x + (i + 1) * pitch, height if i == 0 else d.tooth, mid - 12)
    d.entry(x + 2 * pitch)
    top = d.dots(x + pitch, d.tooth, 3) if char == "ش" else d.tooth
    d.anchors(x + pitch, top, 0)


def _sad(d, char):
    """Sad and tah share a rising shoulder over a triangular counter."""
    tall = char in "طظ"
    l = d.side + d.s / 2
    h, s = d.h, d.s
    if tall:
        x = d.opt(135, 166, 187) if d.left else l + 94
        d.rect(x - s / 2, h / 2, x + s / 2, 730)
    else:
        stem = d.opt(131, 147, 175) if d.left else l + d.opt(460, 483, 514)
        x = stem + d.opt(106, 125, 139)
        if d.left:
            d.turn(stem, d.tooth - 76, -14)
        else:
            d.bowl(l, stem, 178, d.tooth - 76, -d.depth)
        d.turn(stem, d.tooth - 90, x + 20)
    t = d.opt(386, 420, 468)
    r = x + d.opt(472, 520, 583)
    a = r - d.opt(167, 202, 238)
    y = t * .50
    # The rising stroke springs from the left end of the baseline.
    d.path((x - s * .42, 0), (a, 0), (r - .33 * (r - a), 0, r, y * .34, r, y),
           (r, y * 1.6, r - .39 * (r - a), t, a, t),
           (a - 119, t, x + 95, t * .68, x - s * .42, h))
    d.path((x + s * .68, h), (a, h),
           (a + .65 * (r - s - a), h, r - s, y - (y - h) * .66, r - s, y),
           (r - s, y + (y - h) * .65, a + (r - s - a) * .60, t - h, a, t - h),
           (a - 86, t - h, x + s * .68 + 95, h + (t - 2*h) * .6, x + s * .68, h), counter=True)
    if tall:
        d.rect(-14 if d.left else d.side, 0, x + s / 2, h)
    if d.right:
        d.glyph.width = r + 56
        d.rect(a - 18, 0, d.glyph.width + 14, h)
    else:
        d.glyph.width = r + d.side
    center = (x + r) / 2 + 36
    if char in "ضظ":
        t = d.dots(center, t)
    d.anchors(center, t, 0)


def _dal(d, char):
    h, s = d.h, d.s
    l, t = d.side, d.opt(425, 448, 495)
    r = l + d.opt(368, 428, 487)
    a, y = r - d.opt(150, 163, 217), d.opt(141, 166, 215)
    tip = l + 127
    d.path((l, 0), (a, 0), (r - 46, 0, r, y * .40, r, y),
           (r, y + 79, r - 53, t - 99, tip + s + 14, t),
           (tip, t), (r - s - 70, t - 126, r - s, y + 63, r - s, y),
           (r - s, y - (y - h) * .67, a + .65 * (r - s - a), h, a, h), (l, h))
    if d.right:
        d.glyph.width = r + 66
        d.rect(a - 15, 0, d.glyph.width + 14, h)
    else:
        d.glyph.width = r + d.side
    center = (l + r) / 2
    d.anchors(center, d.dots(center, t) if char == "ذ" else t, 0)


def _tail(d, x, top):
    """The flat-cut exit of Sora g carried into reh and waw."""
    s, h, b = d.s / 2, d.h, -d.depth
    l = d.side - 14
    c = x - d.opt(223, 230, 244)
    y = b + d.opt(265, 288, 322)
    d.path((l, b + 12), (l + 24, b + 4, c - 35, b, c, b),
           (x + s - 94, b, x + s, y - 101, x + s, y), (x + s, top),
           (x - s, top), (x - s, y),
           (x - s, y - (y - b - h) * .65, c + (x - s - c) * .61, b + h, c, b + h),
           (c - 35, b + h, l + 24, b + h + 5, l, b + h + 12))


def _reh(d, char):
    x = d.side + d.opt(302, 310, 320)
    _tail(d, x, d.tooth)
    d.entry(x)
    # Keep the isolated zay dot and its vowels together, clear of a
    # preceding alef's madda. The kasra stays under the stem.
    if char == "ز":
        shift = 0 if d.right else -d.opt(12, 22, 36)
        top = d.dots(x + shift, d.tooth)
        d.anchors(x, top, -d.depth, top_shift=shift)
    else:
        d.anchors(x, d.tooth, -d.depth)


def _loop(d, char):
    """Feh and qaf have a raised loop, waw turns into an open tail."""
    w = d.opt(323, 375, 451)
    height = d.opt(317, 352, 397)
    bottom = 0
    if d.left:
        base = d.opt(89, 113, 140)
        c = base + w / 2
        d.glyph.width = round(c * 2 if d.right else base + w + d.side)
        if d.right:
            # A low, round loop sitting on the connecting stroke.
            height += 44
            d.rect(-14, 0, d.glyph.width + 14, d.h)
        else:
            bottom = d.h + d.opt(96, 81, 68)
            d.turn(base + w - d.s / 2, bottom + height / 2, -14)
    else:
        l = d.side + d.s / 2
        if char in "وؤ":
            c = d.side + w / 2 + 14
            x = c + (w - d.s) / 2
            _tail(d, x, height / 2)
        else:
            deep = char == "ق"
            bottom = 0 if deep else d.h + d.opt(96, 81, 68)
            x = l + (d.opt(526, 564, 612) if deep else d.opt(697, 733, 795))
            c = x - (w - d.s) / 2
            d.bowl(l, x, 171 if deep else d.tooth - 57, bottom + height / 2, -d.depth if deep else 0)
        d.entry(x)
    d.ring(c, bottom + height / 2, w / 2, height / 2)
    top = bottom + height
    if char in "فق":
        top = d.dots(c, top, 1 if char == "ف" else 2)
    elif char == "ؤ":
        top = _hamza(d, c, top + 52)
    d.anchors(c, top, 0 if d.left or char == "ف" else -d.depth)


def _meem(d, char):
    w = d.opt(324, 372, 449)
    height = d.opt(329, 375, 425)
    b = d.opt(-42, -50, -64)
    l = d.opt(88, 103, 121) if d.left else d.side + d.opt(156, 194, 221)
    if d.left:
        d.rect(-14, 0, l + w * .31, d.h)
    else:
        x, s, h = d.side, d.s, d.h
        y = d.opt(-126, -120, -107)
        a = l + .31 * w
        d.path((x, -265), (x, y), (x, y + (h - y) * .66, l - 90, h, l + 17, h),
               (a, h), (a, 0), (l + 17, 0),
               (x + s + 38, 0, x + s, -34, x + s, y), (x + s, -265))
    if d.right:
        d.glyph.width = l + w + d.opt(88, 103, 121)
        d.rect(l + w * .69, 0, d.glyph.width + 14, d.h)
    else:
        d.glyph.width = l + w + d.side
    d.ring(l + w / 2, b + height / 2, w / 2, height / 2)
    d.anchors(l + w / 2, b + height, b)


def _heh(d, char):
    s, h = d.s, d.h
    if not d.left:
        # In the final form the right edge stands proud of the bowl.
        w = d.opt(367, 409, 488)
        t = d.opt(407, 437, 490)
        l, r = d.side, d.side + w
        a, y = l + w / 2, t * .418
        tip = r - s / 2 if d.right else a
        if d.right:
            d.entry(tip)
            d.rect(r - s, y - 49, r, t + 52)
        else:
            d.glyph.width = r + d.side
        d.path((a, -9), (l + .19 * w, -9, l, y * .32, l, y),
               (l, y + 116, tip - s * .5 - (125 if d.right else 88), t - 75, tip - s * .5, t),
               (tip + s * .5, t),
               (tip + s * .5 + (0 if d.right else 88), t - 75, r, y + 116, r, y),
               (r, .32 * y, r - .19 * w, -9, a, -9))
        tip -= s * .5 if d.right else 0
        d.path((a, h - 9), (l + s + (a-l-s) * .34, h - 9, l + s, h + 15, l + s, y),
               (l + s, y + 71, tip - (59 if d.right else 36), t - h - 45, tip, t - h),
               (tip + (0 if d.right else 36), t - h - 45, r - s, y + 71, r - s, y),
               (r - s, h + 15, r - s - (r-s-a) * .34, h - 9, a, h - 9), counter=True)
        if char == "ة":
            t = d.dots(a, t + (52 if d.right else 0), 2)
        d.anchors(a, t, -9)
    elif d.right:
        # Two lobes on opposite sides of the join.
        w = d.opt(327, 388, 452)
        x = d.opt(224, 255, 292)
        t, b = d.opt(314, 355, 422), -d.depth
        d.glyph.width = x * 2
        d.rect(-14, 0, d.glyph.width + 14, h)
        for sign, edge in ((1, t), (-1, b)):
            y = 0 if sign == 1 else h
            a, r = x - w / 2, x + w / 2
            bar = sign * (h if sign == 1 else d.opt(30, 75, 127))
            c = x + w * .06
            d.path((a, y), (a, y + .64 * (edge - y), x - w * .26, edge, c, edge),
                   (r - .12 * w, edge, r, edge - .19 * (edge - y), r, edge - .45 * (edge - y)),
                   (r, y + .2 * (edge - y), x + .3 * w, y, x, y))
            d.path((a + s, y + bar), (x, y + bar),
                   (r - s - 22, y + bar, r - s, y + .35 * (edge - y), r - s, y + .53 * (edge - y)),
                   (r - s, edge - bar, x + w * .05, edge - bar, c, edge - bar),
                   (x - w * .13, edge - bar, a + s + 16, edge - bar, a + s, y + bar), counter=True)
        d.anchors(x, t, b)
    else:
        # The initial heh winds around a round inner eye.
        l = d.opt(79, 90, 101)
        w = d.opt(300, 340, 394)
        height = d.opt(317, 353, 396)
        t, r = d.opt(375, 447, 547), l + w + d.opt(168, 226, 290)
        x = l + w / 2
        a = r - d.opt(159, 182, 217)
        y = d.opt(147, 182, 218)
        d.path((-14, 0), (a, 0), (r - 66, 0, r, y * .36, r, y),
               (r, y + 159, l + 283, t - 70, l + 70, t), (l + 70, t - h),
               (l + 256, t - h - 61, r - s, y + 99, r - s, y),
               (r - s, y * .5 + h * .5, r - s - 30, h, a, h), (-14, h))
        d.oval(x, height / 2, w / 2, height / 2)
        d.oval(x, height / 2, w / 2 - d.opt(32, 87, 148), height / 2 - h, counter=True)
        d.glyph.width = r + d.side
        d.anchors(x + 80, t, 0)


def _yeh(d, char):
    if d.left:
        _teeth(d, char)
        return
    l, h, s = d.side, d.h, d.s
    w = d.opt(578, 627, 695)
    a, r = l + w * .47, l + w
    b = d.opt(-145, -128, -110) if char == "ي" else -d.depth
    y = b + d.opt(214, 234, 265)
    if d.right:
        # Fold back from the incoming stroke into a broad, low bowl.
        d.glyph.width = r + 64
        t = d.opt(225, 259, 323)
        d.path((l, 186), (l, y),
               (l, b + 67, l + w * .17, b, a, b),
               (a + w * .31, b, r, b + 63, r, y),
               (r, y + 103, r - 70, t, a + 24, t),
               (a + 24, t - h),
               (r - s - 78, t - h, r - s, y + 55, r - s, y),
               (r - s, b + h + 36, a + w * .22, b + h, a, b + h),
               (l + s + 59, b + h, l + s, b + h + 46, l + s, y), (l + s, 186))
        d.rect(r - s, 0, d.glyph.width + 14, h)
    else:
        t = d.opt(385, 421, 499)
        k, j = l + w * .39, l + w * .77
        u = (b + t) * .5
        d.glyph.width = r + d.side
        d.path((l, 178), (l, y), (l, b + 65, l + w * .18, b, a, b),
               (r - w * .18, b, r, b + 51, r, b + (u - b) * .55),
               (r, u + 57, k + s, u - 90, k + s, u + 44),
               (k + s, t - h - 47, j - 82, t - h, j, t - h),
               (j + 39, t - h, r - 55, t - h - 11, r - 14, t - h - 27),
               (r - 14, t - 27), (r - 44, t - 11, j + 48, t, j, t),
               (k + 81, t, k, t - 81, k, u + 44),
               (k, u - 132, r - s, u - 20, r - s, b + (u - b) * .55),
               (r - s, b + h + 27, a + 115, b + h, a, b + h),
               (l + s + 74, b + h, l + s, y - 75, l + s, y), (l + s, 178))
    if char == "ي":
        b = d.dots(a, b, -2)
    elif char == "ئ":
        t = max(t, _hamza(d, l + 85, 223))
    d.anchors(a, t, b)


def _jeem(d, char):
    s, h = d.s, d.h
    l = d.opt(84, 104, 128) if d.left else d.side
    r = l + d.opt(486, 535, 615)
    t = d.opt(419, 452, 513)
    y = d.opt(288, 310, 350)
    a = l + 122
    # A shallow arch over a long diagonal. The right tip becomes a
    # rounded step down to the baseline in the joining forms.
    d.path((l + 13, t - 22), (l + 45, t - 8, a - 37, t, a, t),
           (a + 124, t, r - 151, y, r - 8, y), (r - 8, y - h),
           (r - 161, y - h, a + 124, t - h, a, t - h),
           (a - 37, t - h, l + 45, t - h - 8, l + 13, t - h - 22))
    if d.right:
        x = r - s / 2
        d.glyph.width = x + d.opt(139, 151, 174)
        d.turn(x, y - h / 2, d.glyph.width + 14)
    else:
        d.glyph.width = r + d.side
    if d.left:
        b = 0
        d.path((-14, 0), (l, 0), (l + 184, 0, r - 139, y - h, r, y - h),
               (r, y), (r - 157, y, l + 164, h, l, h), (-14, h))
        center = (l + r) / 2
        if char == "ج":
            b = d.dots(center, 0, -1)
    else:
        b = -d.depth - 19
        c = l + (r - l) * .58
        m = d.opt(21, 30, 40)
        d.path((r, y), (r - 247, y, l, m + 155, l, m),
               (l, b + 88, l + 123, b, c, b),
               (c + 84, b, r - 33, b + 13, r + 8, b + 32),
               (r + 8, b + h + 32),
               (r - 33, b + h + 13, c + 85, b + h, c, b + h),
               (l + s + 68, b + h, l + s, b + h + 57, l + s, m),
               (l + s, m + 119, r - 179, y - h, r, y - h))
        center = c
        if char == "ج":
            d.oval(c + 23, m - 4, d.dot * .52, d.dot / 2)
    if char == "خ":
        t = d.dots(center, t)
    d.anchors(center, t, b)


def _ain(d, char):
    h, s = d.h, d.s
    l = d.opt(69, 87, 114) if d.left else d.side
    w = d.opt(355, 401, 493)
    t = d.opt(391, 424, 477)
    r = l + w
    c = (l + r) / 2
    if d.right:
        # The two diagonal strokes cross above the descending bowl.
        tip = h / 2
        y = t - d.opt(122, 145, 175)
        d.path((c - s / 2, tip), (l, y),
               (l, t - 27, c - 104, t, c + 5, t),
               (r - 59, t, r, t - 46, r, y),
               (r, y - 94, c + 102, tip + 34, c + s / 2, tip))
        d.path((c, tip + h * .99 + 19), (l + s * .85, y - 3),
               (l + s * .85, t - h - 14, c - 53, t - h, c, t - h),
               (r - s * .85 - 29, t - h, r - s * .85, t - h - 24, r - s * .85, y),
               (r - s * .85, y - 50, c + 56, tip + h * .99 + 19 + 41, c, tip + h * .99 + 19), counter=True)
        d.glyph.width = r + d.opt(69, 87, 114)
        d.path((c - .58 * s, tip + 15), (c + s * .14, tip + h + 13),
               (c + 117, h + 12, c + 124, h, r, h), (d.glyph.width + 14, h),
               (d.glyph.width + 14, 0), (r, 0),
               (c + 116, 0, c + 71, 0, c - .58 * s, tip + 15))
    else:
        y = (t + (0 if d.left else h)) / 2
        x = l if d.left else l + 40
        a = c + 37
        base = 0 if d.left else 40
        d.path((r, t - 31), (r - 40, t - 10, a + 56, t, a, t),
               (x + 89, t, x, t - 82, x, y),
               (x, base + 75, x + 95, base, a, base), (r, base), (r, base + h), (a, base + h),
               (x + s + 35, base + h, x + s, base + h + 41, x + s, y),
               (x + s, t - h - 47, x + s + 43, t - h, a, t - h),
               (a + 48, t - h, r - 39, t - h - 10, r, t - h - 31))
        d.glyph.width = r + d.side + 14
    if d.left:
        b = 0
        if d.right:
            d.path((-14, 0), (l, 0), (c - 112, 0, c - 65, 0, c + .51 * s, h * .63),
                   (c - s * .05, h * 1.55), (c - 93, h, c - 116, h, l, h), (-14, h))
        else:
            d.rect(-14, 0, r + 34, h)
    else:
        b = -d.depth - 20
        a = c + 51
        y = (b + h + 40) * .5
        m = c + .24 * s if d.right else r - 8
        tip = .32 * h if d.right else 40
        d.path((m, tip + h), (l + 87, tip + h, l, y + 97, l, y),
               (l, b + 56, l + 91, b, a, b), (a + 81, b, r - 17, b + 9, r + 19, b + 23),
               (r + 19, b + h + 23), (r - 26, b + h + 9, a + 60, b + h, a, b + h),
               (l + s + 43, b + h, l + s, y - 34, l + s, y),
               (l + s, y + 63, l + s + 54, tip, m, tip))
    if char == "غ":
        t = d.dots(c, t)
    d.anchors(c, t, b)


def _kaf(d, char):
    s, h = d.s, d.h
    if d.left:
        l = d.opt(60, 75, 87)
        r = l + d.opt(335, 401, 456)
        y = d.opt(492, 503, 517)
        knee = d.opt(149, 173, 204)
        c = r - d.opt(152, 186, 214)
        d.path((-14, 0), (c, 0), (r - 53, 0, r, 64, r, knee),
               (r, knee + 105, l + s + 154, y - h - 78, l + s, y - h / 2),
               (r + 15, 730 - h), (r + 15, 730), (l, y + h * .45), (l, y - h * .57),
               (l + 120, y - h * .57 - 85, r - s, knee + 77, r - s, knee),
               (r - s, h + 21, r - s - 11, h, c, h), (-14, h))
        if d.right:
            d.glyph.width = r + 66
            d.rect(c - 30, 0, d.glyph.width + 14, h)
        else:
            d.glyph.width = r + d.side + 15
        d.anchors((l + r) / 2, 644, 0)
    else:
        l = d.side + s / 2
        x = l + d.opt(564, 608, 649)
        d.bowl(l, x, d.tooth - 33, 730)
        d.entry(x)
        c = (l + x) / 2
        p, q = d.opt(21, 47, 62), d.opt(98, 112, 132)
        y = h + d.opt(165, 132, 86)
        d.path((c - q, y), (c + 29, y),
               (c + q - 12, y, c + q, y + 33, c + q, y + 80),
               (c + q, y + 132, c + 51, y + 153, c - q + p, y + 162),
               (c + q, y + 254 - p), (c + q, y + 254), (c - q + 3, y + 160 + p * .5),
               (c - q + 3, y + 160 - p),
               (c + q - p - 28, y + 147 - p, c + q - p, y + 93, c + q - p, y + 80),
               (c + q - p, y + p + 13, c + 50, y + p, c + 19, y + p), (c - q, y + p))
        d.anchors(c, 730, 0)


def _hamza(d, x, bottom, full=False):
    """A small open ain, also drawn independently at text size."""
    height = d.opt(292, 325, 367) if full else d.opt(153, 172, 186)
    h = d.opt(30, 73, 113) if full else d.opt(19, 44, 63)
    s = d.opt(32, 84, 139) if full else d.opt(20, 49, 75)
    half = d.opt(162, 182, 218) if full else d.opt(93, 104, 126)
    l, r, t = x - half * .74, x + half * .83, bottom + height
    y = bottom + height * .58
    a = x + half * .11
    d.path((r, t - height * .08), (r - 27, t, a + 17, t, a, t),
           (l + (a-l) * .37, t, l, t - (t-y) * .36, l, y),
           (l, y - (t-y)*.59, l + .32*(a-l), bottom + h * .64, a, bottom + h * .64),
           (a + h, bottom + h * .95),
           (l + s + 13, bottom + h * .95, l + s, y - 13, l + s, y),
           (l + s, t - h - 11, a - 21, t - h, a, t - h),
           (a + 22, t - h, r - 24, t - h, r, t - h - height * .08))
    lift = height * .13
    d.path((x - half, bottom), (x + half, bottom + lift),
           (x + half, bottom + h + lift), (x - half, bottom + h))
    return t


def _madda(d, x, bottom):
    w, h = d.opt(148, 167, 185), d.opt(23, 54, 78)
    crest = bottom + 49
    d.path((x - w, bottom), (x - w + 41, crest, x - 75, crest, x, bottom + 25),
           (x + 75, bottom, x + w - 39, bottom, x + w, crest),
           (x + w, crest + h), (x + w - 39, bottom + h, x + 75, bottom + h, x, bottom + h + 25),
           (x - 75, crest + h, x - w + 41, crest + h, x - w, bottom + h))
    return crest + h


def _alef_mark(d, char, x, top, below):
    b = 0
    if char == "أ":
        top = _hamza(d, x, top + 46)
    elif char == "إ":
        b = -d.opt(207, 226, 240)
        _hamza(d, below, b)
    elif char == "آ":
        top = _madda(d, x, top + 48)
    elif char == "ٱ":
        y = top + 47
        s = d.opt(19, 44, 59)
        r = d.opt(60, 74, 84)
        d.oval(x + 36, y + r, r + 20, r)
        d.oval(x + 36, y + r, r + 20 - s, r - s, counter=True)
        d.rect(x - 122, y, x + 36, y + s)
        top = y + r * 2
    return top, b


def _alef(d, char):
    # Leave room for the madda next to raised dots in آئینہ and آتشیں.
    x = d.opt(125, 144, 161)
    if char == "آ":
        x += d.opt(55, 70, 75)
    elif char == "ٱ":
        x += 32
    t = 700 if char in "أآٱ" else 730
    if d.right:
        d.turn(x, t, x + d.opt(161, 167, 194))
        d.glyph.width = x + d.opt(161, 167, 194) - 14
    else:
        d.rect(x - d.s / 2, 0, x + d.s / 2, t)
        d.glyph.width = 2 * x
    top, bottom = _alef_mark(d, char, x, t, x)
    d.anchors(x, top, bottom)


def _lam_alef(d, char):
    """Keep both components addressable for marks on either letter."""
    s, h = d.s, d.h
    l = d.side + s / 2
    # The madda needs the same sidebearing as on standalone آ so it
    # clears the next letter's dots and vowel, for instance in لِآثَارِ.
    if char == "آ":
        l = d.opt(180, 214, 236)
    elif char == "أ":
        # A following shadda over zay can rise beside the hamza.
        l += 45
    elif char == "ٱ":
        l += 65
    x = l + d.opt(347, 390, 474)
    t = 700 if char in "أآٱ" else 730
    if d.right:
        # The diagonal crosses the descending lam to enclose a low eye.
        a = l + d.opt(220, 259, 329)
        s = d.opt(32, 88, 145)
        m = d.opt(153, 195, 234)
        r = x + s / 2
        d.path((l - s / 2, 0), (a, 0),
               (r - 34, 0, r, 60, r, m),
               (r, m + 141, l + s / 2 + 67, t - 116, l + s / 2, t),
               (l - s / 2, t), (l - s / 2, t - s * .58),
               (l + 53, t - s * .58 - 151, r - s, m + 113, r - s, m),
               (r - s, h + 14, r - s - 19, h, a, h), (l - s / 2, h))
        d.path((l - s / 2 + 8, 0), (l - s / 2 + 8, h),
               (x - s / 2 - 68, 324, x - s / 2, 462, x - s / 2, 621),
               (x - s / 2, 730), (r, 730), (r, 621),
               (r, 436, x + s / 2 - 48, 305, l + s / 2, 0))
        d.glyph.width = x + d.opt(153, 176, 208)
        d.rect(a, 0, d.glyph.width + 14, h)
    else:
        a = l + d.opt(283, 290, 301)
        z = s * .56
        d.path((l - z, t), (l + z, t), (a + z, h * .55), (a - z, h * .55))
        d.turn(x, 730, d.side)
        d.glyph.width = round(x + s / 2 + d.side)
    # Give lam's kasra space beside the below-hamza. Above the isolated
    # form, pull the vowel in slightly to clear a preceding marked alef.
    top, bottom = _alef_mark(d, char, l, t, (l + x) / 2 - 55)
    d.categories[d.glyph.name] = "ligature"
    d.anchors(x, 730, 0, "_1", top_shift=0 if d.right else -d.opt(32, 22, 15))
    d.anchors(l, top, bottom, "_2")


_LETTERS = {
    "اآأإٱ": _alef, "بتثنل": _teeth, "جحخ": _jeem, "دذ": _dal, "رز": _reh,
    "سش": _seen, "صضطظ": _sad, "عغ": _ain, "فقوؤ": _loop, "ك": _kaf,
    "م": _meem, "هة": _heh, "يئى": _yeh,
}


def _letters(font, weight, italic):
    rules = {tag: [] for tag in ("init", "medi", "fina", "rlig")}
    d = Drawing(font, weight, italic, "uni0621", 0x0621)
    x = d.side + d.opt(162, 182, 218)
    d.glyph.width = x * 2
    d.anchors(x, _hamza(d, x, 0, full=True), 0)
    d = Drawing(font, weight, italic, "uni0640", 0x0640)
    d.glyph.width = 320
    d.rect(-14, 0, 334, d.h)
    d.anchors(160, d.tooth, 0)
    for family, draw in _LETTERS.items():
        for char in family:
            cp = ord(char)
            name = f"uni{cp:04X}"
            draw(Drawing(font, weight, italic, name, cp), char)
            forms = ("fina",) if char in "اآأإؤةدذرزوٱ" else ("init", "medi", "fina")
            for form in forms:
                alt = f"{name}.{form}"
                draw(Drawing(font, weight, italic, alt, form=form), char)
                rules[form].append(f"sub {name} by {alt};")
    for char in "اآأإٱ":
        for form, lam in (("", "init"), ("fina", "medi")):
            name = f"uni0644{ord(char):04X}" + (".fina" if form else "")
            _lam_alef(Drawing(font, weight, italic, name, form=form), char)
            rules["rlig"].append(f"sub uni0644.{lam} uni{ord(char):04X}.fina by {name};")
    fea = font.features.text
    default = "languagesystem DFLT dflt;"
    if default not in fea:
        raise ValueError("Expected DFLT language system in Sora")
    fea = fea.replace(default, default + "\nlanguagesystem arab dflt;", 1)
    for tag, lines in rules.items():
        fea += f"\nfeature {tag} {{\nscript arab;\nlanguage dflt;\nlookupflag IgnoreMarks;\n"
        fea += "\n".join(lines) + f"\n}} {tag};\n"
    font.features.text = fea


def extend(masters, italic):
    from . import arabic_figures, arabic_marks

    for weight, font in masters.items():
        _letters(font, weight, italic)
        arabic_marks.extend(font, weight, italic)
        circle = font["uni25CC"]
        for anchor in circle.anchors[:]:
            if anchor.name in ("top", "bottom"):
                name = "arabTop" if anchor.name == "top" else "arabBottom"
                circle.anchors.append(Anchor(anchor.x, anchor.y, name=name))
    arabic_figures.extend(masters, italic)
