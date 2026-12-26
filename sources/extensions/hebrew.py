"""Hebrew on Sora's 1000-unit grid. Dimensions are Thin, Regular, ExtraBold."""

from math import radians, tan

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.transformPen import TransformPen


class _Hebrew:
    def __init__(self, font, weight, italic):
        self.font = font
        self.index = (100, 400, 800).index(weight)
        self.skew = tan(radians(9)) if italic else 0
        # A flat roof sits just above o's overshoot. The stems follow n,
        # with a little weight held back where three strokes share a counter.
        self.h = font.info.xHeight + 26
        self.v = self.val(32, 96, 176)
        self.bar = self.val(30, 86, 152)
        self.side = self.val(94, 78, 56)
        self.round = self.val(66, 48, 32)
        self.over = self.val(14, 16, 18)
        self.bottom = self.val(-202, -204, -206)
        self.radius = self.val(22, 34, 43)
        self.categories = font.lib.setdefault("public.openTypeCategories", {})

    def val(self, *dimensions):
        return dimensions[self.index]

    def point(self, x, y):
        return round(x + self.skew * (y - self.h / 2)), round(y)

    def draw(self, start, *segments, hole=False):
        """Follow a contour of line endpoints and cubic control points."""
        path = RecordingPen()
        path.moveTo(self.point(*start))
        for p in segments:
            if len(p) == 2:
                path.lineTo(self.point(*p))
            else:
                path.curveTo(self.point(*p[:2]), self.point(*p[2:4]), self.point(*p[4:]))
        path.closePath()
        area = AreaPen()
        path.replay(area)
        pen = self.g.getPen()
        if (area.value < 0) != hole:
            pen = ReverseContourPen(pen)
        path.replay(pen)

    def box(self, left, low, right, high):
        self.draw((left, low), (right, low), (right, high), (left, high))

    def dot(self, x, y, radius=None):
        # Rounded dots like the tittle of i, with a slightly full shoulder.
        r = radius or self.radius
        k = .59 * r
        self.draw((x, y - r), (x + k, y - r, x + r, y - k, x + r, y),
                  (x + r, y + k, x + k, y + r, x, y + r),
                  (x - k, y + r, x - r, y + k, x - r, y),
                  (x - r, y - k, x - k, y - r, x, y - r))

    def new(self, char, width, suffix=""):
        cp = ord(char) if isinstance(char, str) else char
        self.g = self.font.newGlyph(f"uni{cp:04X}" + suffix)
        if not suffix:
            self.g.unicodes = [cp]
        self.g.width = round(width)

    def anchor(self, name, x, y):
        x, y = self.point(x, y)
        self.g.appendAnchor(dict(name=name, x=x, y=y))

    def mark(self, cp, name):
        self.new(cp, 0)
        self.categories[self.g.name] = "mark"
        self.anchor("_" + name, 0, 0)

    def base(self, char, width, *, vowel=None, inside=None, holam=None, top=None):
        if char == "◌":
            self.g = self.font["uni25CC"]
        else:
            self.new(char, width)
        self.categories[self.g.name] = "base"
        h = top or self.h
        mid = width / 2
        x, y = vowel or (mid, 0)
        self.anchor("heVowel", x, y - 46)
        self.anchor("heDagesh", *(inside or (mid, self.h / 2)))
        self.anchor("heHolam", holam if holam is not None else self.round, h + 92)
        self.anchor("heHaser", self.val(36, 28, 22), h + 92)
        self.anchor("heAbove", mid, h + 92)
        self.anchor("heMeteg", x, y - 46)
        self.anchor("heCantBelow", x, y - 46)
        self.anchor("heCantBefore", width - self.round, -46)
        # Leave room for a holam over the stem of vav and yod.
        above = self.val(76, 72, 70) if char in "וי" else mid
        self.anchor("heCantAbove", above, h + 56)
        self.anchor("heCantLeft", self.round, h + 56)
        self.anchor("heCantRight", width - self.round, h + 56)
        if char in "ש◌":
            inset = self.side + self.val(16, 44, 80)
            self.anchor("heShin", width - inset, h + 92)
            self.anchor("heSin", inset, h + 92)

    def roof(self, l, r, bottom=0):
        """The round shoulder of resh, he and het, contrasted with square dalet."""
        h, v, b = self.h, self.v, self.bar
        rx, ry = self.val(194, 218, 244), self.val(202, 224, 254)
        x, y = r - rx, h - ry
        self.draw((l, h), (x, h), (x + .67 * rx, h, r, y + .67 * ry, r, y),
                  (r, bottom), (r - v, bottom), (r - v, y),
                  (r - v, y + .67 * (ry - b), x + .67 * (rx - v), h - b, x, h - b),
                  (l, h - b))

    def uprights(self):
        h, b, v, side, edge = self.h, self.bar, self.v, self.side, self.round
        # These flags are the same weight and projection as the flag on i.
        flag = self.val(90, 82, 70)
        w = self.val(288, 318, 356)
        r = w - side
        for ch, y in (("ו", 0), ("י", self.val(308, 302, 294)), ("ן", self.bottom)):
            left = r - v - self.val(84, 80, 72)
            self.base(ch, w, inside=(left, h * .44), holam=r - v / 2,
                      vowel=(r - v - 134 if ch == "ן" else r - v / 2, 0))
            self.box(r - v, y, r, h)
            self.box(r - v - flag, h - self.val(30, 76, 132), r - .5 * v, h)

        w = self.val(376, 408, 462)
        l, r = edge, w - edge
        self.base("ז", w, inside=(l + 12, h * .38))
        self.box(l, h - b, r, h)
        # A gently bent stem and a crossbar extending on both sides.
        a = w / 2 - v / 2
        self.draw((a + 24, 0), (a - 10, h * .47),
                  (a - 26, h * .71, a - 4, h * .85, a + 50, h - b * .5),
                  (a + v + 54, h - b * .5),
                  (a + v, h * .82, a + v - 24, h * .7, a + v - 10, h * .47),
                  (a + v + 24, 0))

        w = self.val(542, 574, 618)
        r = w - edge - self.val(92, 88, 72)
        self.base("ד", w, inside=((edge + r - v) / 2, h * .44))
        self.box(edge, h - b, w - edge, h)
        self.box(r - v, 0, r, h - b / 2)

        w = self.val(530, 568, 612)
        r = w - side
        for ch in "רך":
            # In final kaf the sheva or qamats sits *inside* the letter.
            x = (edge + r - v) / 2
            self.base(ch, w, inside=(x, h * .5 + (self.val(0, 0, 12) if ch == "ך" else 0)),
                      vowel=(x, h * .46) if ch == "ך" else None)
            self.roof(edge, r, self.bottom if ch == "ך" else 0)

        w = self.val(584, 616, 670)
        r = w - edge - self.val(94, 84, 76)
        self.base("ב", w, inside=((edge + r - v) / 2 + 8, h / 2))
        self.roof(edge + 8, r, b * .5)
        self.box(edge - 4, 0, w - edge, b)

        w = self.val(410, 438, 476)
        r = w - side
        self.base("נ", w, inside=((edge + r - v) / 2, h / 2))
        self.roof(edge + 14, r, b * .5)
        self.box(edge - 12, 0, r, b)

        w = self.val(638, 658, 694)
        r = w - side
        for ch in "החם":
            self.base(ch, w)
            self.roof(side if ch != "ה" else side - 14, r)
            self.box(side, 0, side + v, h - b / 2 if ch != "ה" else h * .52)
            if ch == "ם":
                self.box(side + v / 2, 0, r - v / 2, b)

        w = self.val(684, 710, 758)
        l, r = side + self.val(88, 88, 80), w - side
        self.base("ת", w, inside=((l + r) / 2, h * .44))
        self.roof(edge + 20, r)
        y = self.val(132, 158, 186)
        self.draw((l, h - b / 2), (l, y), (l, b + 16, l - 24, b, edge + 28, b),
                  (edge - 24, b), (edge - 24, 0), (edge + 22, 0),
                  (l + v - 44, 0, l + v, y - 44, l + v, y), (l + v, h - b / 2))

    def bowl(self, l, r):
        """The open right-hand bowl of kaf and pe."""
        h, v, b = self.h, self.v, self.bar
        mid = h / 2
        x = r - self.val(260, 278, 294)
        k = (r - x) * .64
        t = (r - v - x) * .64
        self.draw((l, 0), (x, 0), (x + k, 0, r, .35 * mid, r, mid),
                  (r, 1.65 * mid, x + k, h, x, h), (l, h),
                  (l, h - b), (x, h - b),
                  (x + t, h - b, r - v, mid + .65 * (mid - b), r - v, mid),
                  (r - v, mid - .65 * (mid - b), x + t, b, x, b), (l, b))

    def round_letters(self):
        h, b, v, edge, side = self.h, self.bar, self.v, self.round, self.side
        w = self.val(552, 580, 622)
        self.base("כ", w, inside=((w - v) / 2, h / 2))
        self.bowl(edge, w - edge)
        for ch in "פף":
            final = ch == "ף"
            w = self.val(650, 692, 758)
            l, r = side - 10, w - (side if final else edge)
            # The tooth curls out into the counter. Keep the right-hand
            # pocket large enough for a dagesh even at the heaviest master.
            t = self.val(31, 87, 150)
            x = l + self.val(178, 204, 232)
            y = self.val(230, 216, 200)
            self.base(ch, w, inside=((x + r - v) / 2, h / 2),
                      vowel=((l + r - v) / 2, 0) if final else None)
            if final:
                self.roof(l, r, self.bottom)
            else:
                self.bowl(l, r)
            self.draw((l, h - b / 2), (l, y + 146), (l, y + 50, l + 54, y, x - 28, y),
                      (x, y), (x, y + t * .84), (x - 16, y + t * .84),
                      (l + t + 12, y + t * .84, l + t, y + 136, l + t, y + 166),
                      (l + t, h - b / 2))

        # A shared, low, rounded base for samekh, tet and shin. The
        # overshoot and axis are those of the Latin o.
        for ch in "סטש":
            shin = ch == "ש"
            w = self.val(800, 860, 950) if shin else self.val(658, 692, 742)
            l, r = side - 10, w - side + 10
            c, mid = w / 2, h * .51
            t = self.val(31, 90, 160) if shin else v
            x = (c + t / 2 + r - t) / 2 if shin else c
            self.base(ch, w, inside=(x, h * .53), holam=edge - 24 if shin else side)
            low = -self.over
            left_top = h if ch != "ס" else h - b / 2
            right_top = h if shin else mid + 16
            k, ki = (r - c) * .63, (r - c - t) * .63
            self.draw((l, left_top), (l, mid),
                      (l, mid * .35, c - k, low, c, low),
                      (c + k, low, r, mid * .35, r, mid), (r, right_top),
                      (r - t, right_top), (r - t, mid),
                      (r - t, mid - (mid - low - b) * .64, c + ki, low + b, c, low + b),
                      (c - ki, low + b, l + t, mid - (mid - low - b) * .64, l + t, mid),
                      (l + t, left_top))
            if shin:
                y = self.val(150, 156, 166)
                a = l + t * .78
                self.draw((a, y),
                          (c + t * .23, y, c + t / 2, y + 92, c + t / 2, h * .65),
                          (c + t / 2, h), (c - t / 2, h), (c - t / 2, h * .66),
                          (c - t / 2, y + b + 38, c - t * .68, y + b, a, y + b))
            elif ch == "ס":
                self.roof(l, r, mid)
            else:
                # Tet turns inward from the open top instead of closing it.
                a = r - self.val(186, 210, 244)
                x = a - self.val(92, 76, 54)
                top = h + self.over
                self.draw((r, mid), (r, top - 96, r - 62, top, a, top),
                          (x + 36, top, x + 10, top - 10, x, top - 16),
                          (x, top - b - 14), (x + 18, top - b - 5, x + 40, top - b, a, top - b),
                          (r - v - 20, top - b, r - v, top - b - 48, r - v, mid))

    def branches(self):
        h, b, v, edge, side = self.h, self.bar, self.v, self.round, self.side
        # Alef's diagonal is unbroken. The two arms meet the spine at
        # different heights to keep it distinct from an x.
        w = self.val(642, 676, 740)
        l, r = edge + 14, w - edge - 14
        t = self.val(40, 116, 204)
        self.base("א", w, inside=(w * self.val(.36, .36, .40), h * self.val(.26, .23, .14)))
        self.draw((edge - 4, h), (edge - 4 + t, h), (w - edge + 4, 0), (w - edge + 4 - t, 0))
        x, y = w * .41, h * .62
        self.draw((l, 0), (l, 122), (l, 254, l + 64, y - 22, x, y),
                  (x + t * .46, y - b * .88),
                  (l + v + 36, y - b - 34, l + v, 202, l + v, 112), (l + v, 0))
        x, y = w * .59, h * .38
        self.draw((r, h), (r, h - 122), (r, h - 254, r - 64, y + 22, x, y),
                  (x - t * .46, y + b * .88),
                  (r - v - 36, y + b + 34, r - v, h - 202, r - v, h - 112), (r - v, h))

        w = self.val(450, 482, 542)
        r = w - edge
        l = edge - 12
        self.base("ג", w, inside=(l + self.val(80, 78, 66), h * self.val(.63, .63, .60)))
        # The rising heel on gimel meets a slightly kicked leg.
        x = r - 70
        self.draw((l + 30, h), (x - 126, h), (x - 36, h, x - 22, h - 48, x, h - 166),
                  (r, 0), (r - v, 0), (x - v, h - 172),
                  (x - v - 12, h - b - 10, x - v - 32, h - b, x - v - 78, h - b),
                  (l + 30, h - b))
        a = x - .56 * v + 18
        self.draw((l, -4), (a - 84, 0, a + 12, 118, a + 12, 234),
                  (a - .31 * v, 304), (a - .36 * v, 188, l + 88, b, l, b))

        # Mem has a small entry stroke and a pitched left downstroke.
        w = self.val(678, 712, 770)
        l, r = edge, w - side
        a = l + self.val(78, 78, 70)
        x = w * .56
        top = h + self.over
        self.base("מ", w, inside=(w * .54, h / 2))
        self.draw((l, 0), (a, h * .61),
                  (a + 35, top - 76, x - 126, top, x, top),
                  (r - 72, top, r, top - 102, r, h * .54),
                  (r, 0), (w * .48, 0), (w * .48, b), (r - v, b),
                  (r - v, h * .54), (r - v, top - b - 80, x + (r - v - x) * .64, top - b, x, top - b),
                  (x - self.val(104, 84, 54), top - b, a + v + self.val(29, 24, 18), h * .66,
                   a + v, h * self.val(.59, .55, .49)), (l + v, 0))
        self.draw((l - 20, h), (l - 20 + v, h), (a + v, h * .57), (a + 8, h * .37))

        w = self.val(616, 650, 708)
        l, r = edge, w - side
        self.base("ע", w, inside=(w * self.val(.54, .54, .557), h * self.val(.62, .62, .65)))
        # Ayin sweeps left along the baseline. Its left arm lands in the sweep.
        x = w * .33
        self.draw((l, 0), (x, 0), (r - 104, 0, r, 130, r, h * .59),
                  (r, h), (r - v, h), (r - v, h * .59),
                  (r - v, b + (h * .59 - b) * .4, x + .66 * (r - v - x), b, x, b), (l, b))
        self.draw((l - 8, h), (l + v - 6, h), (x + v + 22, b * .74), (x + 18, b * .56))

    def diagonals(self):
        h, v, b, edge = self.h, self.v, self.bar, self.round
        w = self.val(536, 572, 632)
        self.base("ל", w, inside=(w * .32, h * .46), holam=edge + v / 2, top=730)
        l, r = edge, w - edge
        a = w * .32
        self.draw((l, 730), (l + v, 730), (l + v, h), (r, h), (r, h - b),
                  (a + v, 0), (a - 8, 0), (r - v - 14, h - b), (l, h - b))

        w = self.val(626, 660, 712)
        l, r = self.side, w - edge
        a = w * .51
        self.base("ק", w, inside=(w * .48, h * .5), vowel=(self.val(364, 398, 446), 0))
        # A second mark needs room between the vowel and qof's descender.
        # Keep a single vowel under the diagonal. Dagesh can sit on either
        # side of the vowel after the shaping engine reorders the points.
        self.anchor("*heVowel", self.val(422, 490, 568), -46)
        anchor = self.g.anchors[-1]
        anchor.identifier = "qof-vowel-with-accent"
        lower = "[uni0591 uni0596 uni059B uni05A2 uni05A3 uni05A4 uni05A5 uni05A6 uni05A7 uni05AA uni05BD]"
        self.g.objectLib(anchor)["GPOS_Context"] = f"* & {lower}\n* & uni05BC {lower}\n* uni05BC & {lower}"
        self.draw((l - 14, h), (r, h), (r, h - b), (a + v * .7, 0),
                  (a - v * .32, 0), (r - v - 6, h - b), (l - 14, h - b))
        self.box(l, self.bottom, l + v, h * .51)

        for ch in "צץ":
            final = ch == "ץ"
            w = self.val(624, 664, 730)
            l, r = edge - 8, w - self.side
            x, y = w * .53, h * .46
            self.base(ch, w, inside=(w * .27, h * self.val(.37, .37, .40)),
                      vowel=(w * .34, 0) if final else None)
            t = self.val(38, 112, 196)
            if final:
                self.draw((l, h), (l + t, h), (x + t * .42, y + 12),
                          (x + v * .87 + 48, self.bottom), (x - v * .13 + 48, self.bottom),
                          (x - t * .58, y - 18))
            else:
                end = w - edge - 16
                self.draw((l, h), (l + t, h), (end, b), (end, 0), (l + 28, 0),
                          (l + 28, b), (end - t - 12, b))
            if not final:
                y += 18
                # Run the right branch into the spine, clear of its left edge.
                x = l + (end - t - 12 - l) * (h - y) / (h - b) + t * .65
            self.draw((r, h), (r, h - 64),
                      (r, y + 46, r - 82, y, x - .28 * t, y - 20),
                      (x - .51 * t, y + b - 14),
                      (r - v - 54, y + b + 18, r - v, h - 144, r - v, h - 60),
                      (r - v, h))

    def signs(self):
        h, v, b, side = self.h, self.v, self.bar, self.side
        self.new("־", self.font["hyphen"].width)
        self.box(side, h - b, self.g.width - side, h)
        self.new("׀", 2 * side + v)
        self.box(side, -68, side + v, h + 68)
        self.new("׃", self.font["colon"].width)
        self.g.getPen().addComponent("colon", (1, 0, 0, 1, 0, 0))
        # Nun hafukha faces the opposite way from nun.
        self.new("׆", self.val(410, 438, 476))
        w = self.g.width
        mirror = (-1, 0, 2 * self.skew, 1, w - self.skew * h, 0)
        self.font["uni05E0"].draw(TransformPen(ReverseContourPen(self.g.getPen()), mirror))

        t = self.val(34, 88, 146)
        step = t + self.val(94, 74, 54)
        for count, char in enumerate("׳״", 1):
            self.new(char, step * count + 108)
            for i in range(count):
                x = self.round + i * step
                self.draw((x, h - 174), (x + t, h - 174), (x + t + 68, h + 36), (x + 66, h + 36))

        for ch, pair in (("װ", "וו"), ("ױ", "יו"), ("ײ", "יי")):
            pitch = self.font["uni05D5"].width - self.val(50, 36, 22)
            self.base(ch, pitch * 2 + 40)
            for index, letter in enumerate(pair):
                self.g.getPen().addComponent(f"uni{ord(letter):04X}", (1, 0, 0, 1, 15 + pitch * index, 0))

        self.new("ׯ", self.val(530, 560, 618))
        for x, y in ((self.g.width * .28, h), (self.g.width * .72, h), (self.g.width / 2, h - 282)):
            t = self.val(30, 78, 138)
            self.box(x - t / 2, y - 224, x + t / 2, y)
            self.box(x - t / 2 - 60, y - self.val(28, 64, 112), x, y)

    def shekel(self):
        # Interlocking strokes. The tabular cut fits the advance of zero.tnum.
        for suffix in ("", ".tnum"):
            w = self.font["zero.tnum"].width if suffix else self.val(776, 820, 890)
            self.new("₪", w, suffix)
            l = self.val(74, 52, 26) if suffix else self.side
            r = w - l
            t = self.val(30, 74, 116) if suffix else self.val(32, 90, 146)
            b = t * .9
            h = 620
            step = (r - l - t) / 3
            x = l + 2 * step
            self.draw((l, 0), (l, h), (x + t - 172, h),
                      (x + t - 56, h, x + t, h - 58, x + t, h - 180),
                      (x + t, 212), (x, 212), (x, h - 180),
                      (x, h - b - 22, x - 26, h - b, x + t - 172, h - b), (l + t, h - b), (l + t, 0))
            x = l + step
            self.draw((x, h - 212), (x, 0), (r - 172, 0),
                      (r - 56, 0, r, 58, r, 180), (r, h), (r - t, h), (r - t, 180),
                      (r - t, b + 22, r - t - 26, b, r - 172, b), (x + t, b), (x + t, h - 212))

    def points(self):
        self.base("◌", self.font["uni25CC"].width, top=self.font.info.xHeight)
        r = self.radius
        step = self.val(88, 104, 114)
        rule = self.val(26, 55, 75)
        half = self.val(86, 100, 112)
        for cp in (*range(0x05B0, 0x05B9), 0x05BB, 0x05C5, 0x05C7, 0x05C8):
            self.mark(cp, "heVowel")
            # Hataf vowels put a sheva on the right of the vowel.
            paired = 0x05B1 <= cp <= 0x05B3
            x = -.57 * step if paired else 0
            if paired or cp in (0x05B0, 0x05C8):
                radius = r + 9 if cp == 0x05C8 else r
                sx = step if paired else 0
                self.dot(sx, -radius, radius)
                self.dot(sx, -radius - step, radius)
            if cp in (0x05B1, 0x05B5, 0x05B6):
                self.dot(x - step / 2, -r)
                self.dot(x + step / 2, -r)
                if cp != 0x05B5:
                    self.dot(x, -r - step * .87)
            elif cp in (0x05B2, 0x05B3, 0x05B7, 0x05B8, 0x05C7):
                self.box(x - half, -rule, x + half, 0)
                if cp not in (0x05B2, 0x05B7):
                    length = 192 if cp == 0x05C7 else self.val(123, 136, 152)
                    self.box(x - rule / 2, -length, x + rule / 2, -rule / 2)
            elif cp in (0x05B4, 0x05C5):
                self.dot(0, -r)
            elif cp == 0x05BB:
                for i in range(3):
                    self.dot((i - 1) * .72 * step, -r - i * .66 * step)
            width = half + .57 * step if paired else half
            if cp in (0x05B0, 0x05B4, 0x05C5, 0x05C8):
                width = r + 9
            # Place the accompanying accent beside the vowel, even when
            # the entire group has moved to clear a descender.
            self.anchor("heMeteg", -width - rule / 2 - 34, 0)
            self.anchor("heCantBefore", width + 98, 0)
            self.anchor("heCantBelow", -width - 110, 0)

        for cp, name in ((0x05B9, "heHolam"), (0x05BA, "heHaser"),
                         (0x05BC, "heDagesh"), (0x05C1, "heShin"), (0x05C2, "heSin"),
                         (0x05C4, "heAbove"), (0x05C9, "heDagesh")):
            self.mark(cp, name)
            self.dot(0, 0, r + 11 if cp == 0x05C9 else r)
            if cp in (0x05B9, 0x05BA):
                self.anchor("heCantLeft", self.val(118, 134, 147), -36)
        self.mark(0x05BD, "heMeteg")
        self.box(-rule / 2, -160, rule / 2, 0)
        self.mark(0x05BF, "heAbove")
        self.box(-half, -rule / 2, half, rule / 2)


def extend(masters, italic):
    from .hebrew_accents import accents

    for weight, font in masters.items():
        before = set(font.keys())
        d = _Hebrew(font, weight, italic)
        d.uprights()
        d.round_letters()
        d.branches()
        d.diagonals()
        d.signs()
        d.shekel()
        d.points()
        accents(d)
        for cp in (0x200E, 0x200F):
            if f"uni{cp:04X}" not in font:
                d.new(cp, 0)
        font.glyphOrder = font.glyphOrder + sorted(set(font.keys()) - before)
        font.features.text = font.features.text.replace(
            "languagesystem DFLT dflt;", "languagesystem DFLT dflt;\nlanguagesystem hebr dflt;", 1
        ).replace("} tnum;", "sub uni20AA by uni20AA.tnum;\n} tnum;", 1)
