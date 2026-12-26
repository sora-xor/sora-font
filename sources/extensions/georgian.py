"""Georgian for Sora. All dimensions are in the upright master's drawing space."""

from math import radians, tan

from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.roundingPen import RoundingPen
from fontTools.pens.transformPen import TransformPen


class Georgian:
    def __init__(self, font, weight, italic, caps):
        self.font = font
        self.index = (100, 400, 800).index(weight)
        self.caps = caps
        self.shear = tan(radians(9)) if italic else 0
        self.h = font.info.capHeight if caps else font.info.xHeight
        self.over = self.opt(16, 18, 20)
        self.top = self.h + self.over
        self.base = -self.over
        # Keep the ascender and tail zones even as the x-height grows.
        self.head = self.h if caps else self.opt(780, 800, 830)
        self.foot = self.base if caps else self.opt(-244, -256, -278)
        self.side = self.opt(70, 56, 38) if caps else self.opt(62, 52, 34)
        self.stem = self.opt(32, 98, 180) if caps else self.opt(32, 96, 178)
        self.bar = self.opt(30, 88, 152) if caps else self.opt(30, 86, 150)

    def opt(self, thin, regular, bold):
        return (thin, regular, bold)[self.index]

    def start(self, ch, width, *, dense=False, left=0, right=0, tabular=False):
        # Use slightly lighter strokes for the close-set double shoulders.
        factor = self.opt(1, .96, .87) if dense else 1
        self.v, self.b = self.stem * factor, self.bar * factor
        if self.caps and ch.isalpha():
            ch = ch.upper()
            width += 54
        side = self.side + left
        advance = width + side + self.side + right
        suffix = ".tnum" if tabular else ""
        glyph = self.font.newGlyph(f"uni{ord(ch):04X}" + suffix)
        if not tabular:
            glyph.unicodes = [ord(ch)]
        glyph.width = round(advance)
        pivot = self.h / 2
        self.pen = TransformPen(RoundingPen(glyph.getPen()),
                                (1, 0, self.shear, 1, side - pivot * self.shear, 0))
        return self.v / 2, width / 2, width - self.v / 2

    def shape(self, start, *segments, hole=False):
        pen = ReverseContourPen(self.pen) if hole else self.pen
        pen.moveTo(start)
        for seg in segments:
            if len(seg) == 2:
                pen.lineTo(seg)
            else:
                pen.curveTo(seg[:2], seg[2:4], seg[4:])
        pen.closePath()

    def box(self, x, y, right, top):
        self.shape((x, y), (right, y), (right, top), (x, top))

    def oval(self, left, bottom, right, top, scale=1, *, stem=None):
        """The short vertical sides and full shoulders of Sora's o."""
        x, y = (left + right) / 2, (top + bottom) / 2
        for hole in (False, True):
            a = (right - left) / 2 - (self.v * scale if hole else 0)
            b = (top - bottom) / 2 - (self.b * scale if hole else 0)
            # The inner contour of o has no flats.
            if hole:
                p, q = .625 * a, .57 * b
                self.shape((x, y - b), (x+p, y-b, x+a, y-q, x+a, y),
                           (x+a, y+q, x+p, y+b, x, y+b),
                           (x-p, y+b, x-a, y+q, x-a, y),
                           (x-a, y-q, x-p, y-b, x, y-b), hole=True)
            else:
                flat = self.opt(3, 9, 12)
                p, q = .64 * a, .51 * (b - flat)
                # A rising stem meets the bowl at its exact midpoint. A
                # short flat spanning that point can round differently
                # from the stem after shearing, leaving a step in italic.
                lf = 0 if stem == "left" else flat
                rf = 0 if stem == "right" else flat
                self.shape((x, y-b), (x+p, y-b, x+a, y-flat-q, x+a, y-rf),
                           *([(x+a, y+rf)] if rf else []),
                           (x+a, y+flat+q, x+p, y+b, x, y+b),
                           (x-p, y+b, x-a, y+flat+q, x-a, y+lf),
                           *([(x-a, y-lf)] if lf else []),
                           (x-a, y-flat-q, x-p, y-b, x, y-b))

    def stroke(self, *nodes, scale=1):
        """A sequence of extrema with tangent directions and optional local weight.

        Draw the two edges independently. Corner handles follow each edge's
        own radius, so a narrow inner turn stays smooth at the bold master.
        """
        def edge(node, side):
            x, y, direction, *size = node
            v = self.v * scale * side * (size[0] if size else 1) / 2
            b = self.b * scale * side * (size[0] if size else 1) / 2
            return {"u": (x+v, y), "d": (x-v, y),
                    "l": (x, y+b), "r": (x, y-b)}[direction.lower()]

        self.pen.moveTo(edge(nodes[0], 1))
        for side, row in ((1, nodes), (-1, nodes[::-1])):
            if side == -1:
                self.pen.lineTo(edge(row[0], side))
            for a, z in zip(row, row[1:]):
                x, y = edge(a, side)
                u, v = edge(z, side)
                vertical = a[2].lower() in "ud"
                if a[2].lower() == z[2].lower():
                    if (a[0] == z[0] if vertical else a[1] == z[1]):
                        self.pen.lineTo((u, v))
                        continue
                    # Capital U/D indicate curved feet cut across the baseline.
                    # Keep a modest outward tangent at the cut. At an S-bend
                    # offset the two handles to retain weight on the diagonal.
                    if a[2].isupper():
                        p, q = (x + .59*(u-x), y + .34*(v-y)), (u, y + .63*(v-y))
                    elif z[2].isupper():
                        p, q = (x, v + .63*(y-v)), (u + .59*(x-u), v + .34*(y-v))
                    elif vertical:
                        bias = max(-.30, min(.30, (u-x) * side * self.v / (v-y)**2 * .62))
                        p, q = (x, y + (.46+bias)*(v-y)), (u, v - (.46-bias)*(v-y))
                    else:
                        p, q = (x + .46*(u-x), y), (u - .46*(u-x), v)
                    self.pen.curveTo(p, q, (u, v))
                    continue
                dx, dy = .595 * (u - x), .595 * (v - y)
                p = (x, y + dy) if vertical else (x + dx, y)
                q = (u, v - dy) if z[2] in "ud" else (u - dx, v)
                self.pen.curveTo(p, q, (u, v))
        self.pen.closePath()

    def single_bowls(self):
        """An, ban, man, nar, san, dzil and xan."""
        h, top, base, head = self.h, self.top, self.base, self.head
        # Reserve a full tier above the oval for the return in man and nar.
        shoulder = self.opt(476, 482, 484) if self.caps else top
        l, c, r = self.start("ა", self.opt(428, 470, 534))
        self.stroke((c - 6, h, "d"), (r, h * .39, "d"), (c, base + self.b / 2, "l"),
                    (l, h * .38, "u"), (l, h * .49, "u"))

        w = self.opt(494, 536, 590)
        l, c, r = self.start("ბ", w)
        self.oval(0, base, 2*c, shoulder)
        self.stroke((c - 68, head, "d", .95), (c + 24, shoulder - self.b / 2, "d", .94))

        for ch in "მნძხ":
            left_stem = ch in "ნხ"
            pad = self.opt(36, 32, 24)
            l, c, r = self.start(ch, w, left=pad if left_stem else 0, right=0 if left_stem else pad)
            v, b = self.v, self.b
            y = shoulder if ch in "მნ" else (self.opt(502, 510, 522) if self.caps else top)
            self.oval(0, base, 2*c, y, stem="left" if left_stem else "right")
            mid = (y + base) / 2
            if ch == "ნ":
                self.stroke((l, mid, "u"), (l, head - 192, "u"),
                            (l + 182 - .3*v, head - b/2, "r"), (2*c - 30, head - b/2, "r"))
            elif ch == "მ":
                peak = head + self.over
                self.stroke((l+12, peak-186, "u"), (c, peak-b/2, "r"),
                            (r, peak-228, "d"), (r, mid, "d"))
            else:
                # Bury the inner corner in the bowl. Its extremum can
                # become an implied half-unit point in quadratic italics.
                if left_stem:
                    self.shape((0, mid), (v, mid+64), (v, head), (0, head))
                else:
                    self.shape((2*c-v, mid+64), (2*c, mid), (2*c, head), (2*c-v, head))

        l, c, r = self.start("ს", self.opt(458, 500, 554), left=30)
        self.stroke((l, head, "d"), (l, .43*h, "d"), (c, base+self.b/2, "r"),
                    (r, .36*h, "u"), (r-86, h if not self.caps else .69*h, "u"))

    def two_storeys(self):
        """Gan, en, vin, zen, k'an and p'ar."""
        h, top, base, foot = self.h, self.top, self.base, self.foot
        l, c, r = self.start("გ", self.opt(452, 506, 568), dense=True)
        waist = foot + .64 * (top - foot) + self.b * .45
        self.oval(0, foot, 2*c, waist)
        self.stroke((l+26, top-self.opt(146, 166, 182), "u"),
                    (c, top-self.b/2, "r"), (r-26, (top+waist-self.b)/2, "d"),
                    (c, waist-self.b/2, "l"))

        l, c, r = self.start("ე", self.opt(436, 484, 548))
        y = foot + .40 * (top-foot)
        self.stroke((l+12, y + 62, "u"), (l+12, top-222, "u"),
                    (c+6, top-self.b/2, "r"), (r, top-224, "d"),
                    (r, foot+246, "d"), (c, foot+self.b/2, "l"),
                    (l, foot+228, "u"), (l, y-64, "u"))

        for ch in "ვკპ":
            l, c, r = self.start(ch, self.opt(460, 506, 560), dense=True)
            b = self.b
            apex = top if ch == "ვ" else h
            y = foot + .54 * (apex - foot)
            hook = c - self.opt(30, 38, 56)
            self.stroke((hook, y, "r", .92), (c+8, y, "r", .92),
                        (r, (y + foot)/2, "d"), (c, foot+b/2, "l"),
                        (l, foot+221, "u"), (l, foot+293, "u"))
            turn = (r-20, (apex+y)/2, "d")
            if ch == "ვ":
                start = [(l+22, apex-203, "u"), (c, apex-b/2, "r")]
            elif ch == "კ":
                # K'an begins with a cut half-bowl. P'ar has a swept entry.
                start = [(c-12, apex-b/2, "r")]
            else:
                start = [(c-44, apex, "d")]
                turn = (r-28, y+.36*(apex-y), "d")
            self.stroke(*start, turn, (c+8, y, "l", .92), (hook+14, y, "l", .84))

        l, c, r = self.start("ზ", self.opt(516, 566, 626), dense=True)
        y = self.opt(451, 466, 492) if self.caps else top
        dx = self.opt(86, 88, 94)
        self.oval(dx, base, 2*c, y)
        self.oval(0, y - self.b + 8, 2*c-dx-64, self.head+self.over, .91)

    def arches(self):
        """Tan, in, on and ra."""
        top, h, base = self.top, self.h, self.base
        l, c, r = self.start("ი", self.opt(444, 488, 556))
        inset = self.opt(54, 46, 34)
        self.stroke((l+inset, 0, "U"), (l, .46*h, "u"), (c, top-self.b/2, "r"),
                    (r, .46*h, "d"), (r-inset, 0, "D"))

        l, c, r = self.start("თ", self.opt(744, 820, 946), dense=True)
        mid = c+22
        self.oval(0, base, mid+l, top)
        self.stroke((mid, h/2, "u", .9), ((mid+r)/2, top-self.b/2, "r"),
                    (r, .53*h, "d"), (r-inset-14, 0, "D"))

        for ch in "ორ":
            l, c, r = self.start(ch, self.opt(674, 756, 900), dense=True)
            roof = self.opt(484, 488, 498) if self.caps and ch == "რ" else top
            y, z = roof*.51, roof*.28
            self.stroke((l+inset+12, 0, "U"), (l, y, "u"),
                        ((l+c)/2, roof-self.b/2, "r"), (c, y, "d"), (c, z, "d"))
            self.stroke((c, y, "u"), ((c+r)/2, roof-self.b/2, "r"),
                        (r, y, "d"), (r-inset-12, 0, "D"))
            if ch == "რ":
                self.stroke((l, y, "u"), (c+34, self.head-self.b/2-30, "r"),
                            (2*c-92, self.head-self.b/2, "r"))

    def tailed(self):
        """Don, las and ghan share a sweeping return under the first arch."""
        top, foot = self.top, self.foot
        for ch in "დლღ":
            w = self.opt(754, 820, 926) if ch == "დ" else self.opt(682, 746, 876)
            if ch == "ლ":
                w += self.opt(334, 362, 422)
            l, c, r = self.start(ch, w, dense=True)
            v, b = self.v, self.b
            floor = foot + self.opt(218, 230, 264)
            mid = (top + floor)/2
            split = l + (r-l) / (3 if ch == "ლ" else 2)
            y = floor - b*.32
            # Centre the narrower arch end inside the bowl or stem. Both
            # edges must stay buried after rounding and italic shear.
            self.stroke((split, mid, "u", .84 if ch == "დ" else .87),
                        ((l+split)/2, top-b/2, "l"),
                        (l, mid, "d"), (split+18, y, "r", .87),
                        (split+v*.32+154, foot+8, "d", .94))
            # Measure from the outside of the arch. As the stroke gets
            # heavier, its outer curve meets the bar further to the left.
            self.box(self.opt(72, 60, 28), y-b*.435, split+18, y+b*.435)
            if ch == "დ":
                self.oval(split-v/2, floor+24, 2*c, top)
            else:
                # Continue the arch straight down to its foot. A separate
                # rectangle here left a small ledge when slanted and rounded.
                stem = (split, floor+136, "u")
                if ch == "ლ":
                    second = 2*split-l
                    self.stroke(stem, (split, mid, "u"), ((split+second)/2, top-b/2, "r"),
                                (second, mid, "d"))
                    split = second
                    stem = (split, floor+136, "u")
                self.stroke(stem, (split, mid, "u"), ((split+r)/2, top-b/2, "r"),
                            (r, mid, "d"), (r-48, floor+58, "D"))

    def descenders(self):
        """Zhar, tar, un, par, khar, qar and chin."""
        top, h, foot = self.top, self.h, self.foot
        l, c, r = self.start("ჟ", self.opt(468, 502, 572), dense=True, right=24)
        v, b = self.v, self.b
        y = top - 128
        # End the diagonal inside the upright. Its left cut and the
        # hook share both endpoints, even in the slanted masters.
        self.stroke((l, foot+282, "d"), (l, foot+216, "d"), (c, foot+b/2, "r"),
                    (r, foot+232, "u"), (r, h, "u"))
        self.shape((l-4, y-b*.84), (r, h-b*.84), (r-v/2, h), (l-4, y))
        z = y - self.opt(252, 270, 286)
        self.stroke((l-4, y-b*.42, "r", .84), (l+54, y-b*.42, "r", .84),
                    (c+8, (y+z)/2, "d", .85), (l+54, z+b*.43, "l", .86),
                    (l-24, z+b*.43, "l", .86))

        l, c, r = self.start("ტ", self.opt(616, 674, 740))
        rim = top - self.opt(120, 126, 126)
        self.oval(0, foot, 2*c, rim)
        self.box(c-l, foot+(h-foot)*.40, c+l, h)

        l, c, r = self.start("უ", self.opt(470, 524, 616), dense=True, right=16)
        y = top - self.opt(156, 168, 188)
        mid = c - self.opt(60, 60, 76)
        self.stroke((mid, top-290, "u"), (mid, y, "u"),
                    ((mid+r)/2, top-self.b/2, "r"), (r, y, "d"),
                    (r, foot+224, "d"), (c, foot+self.b/2, "l"),
                    (l, foot+212, "u"), (l, foot+318, "u"))
        # Short left flag, like the head of the Latin i.
        self.stroke((0, top-self.b/2, "r", .91), (l+8, top-self.b/2, "r", .91),
                    (mid, y, "d"))

        l, c, r = self.start("ფ", self.opt(756, 820, 944), dense=True)
        floor = foot + self.opt(244, 262, 288)
        y = (top+floor)/2
        self.oval(0, floor, c+l, top)
        hook = c + self.opt(80, 94, 108)
        self.stroke((c, y, "u", .9), ((c+r)/2, top-self.b/2, "r"),
                    (r, y+16, "d"), (hook, floor+self.b/2, "l", .84))
        self.stroke((hook, floor+self.b/2, "r", .84), (r-6, (foot+floor+self.b/2)/2, "d"),
                    (c+32, foot+self.b/2, "l"), (l+136, foot+173, "u"))

        l, c, r = self.start("ქ", self.opt(464, 510, 582), right=24)
        rim = top if not self.caps else top-156
        self.stroke((l, rim-248, "u"), (l, rim-218, "u"),
                    (c, rim-self.b/2, "r"), (r, rim-224, "d"))
        self.stroke((r, self.head, "d"), (r, rim-224, "d"), (r, foot+236, "d"),
                    (c, foot+self.b/2, "l"), (l, foot+218, "u"), (l, foot+255, "u"))

        l, c, r = self.start("ყ", self.opt(472, 516, 600), dense=True, right=24)
        floor = foot + self.opt(283, 302, 328)
        self.stroke((l+52, h, "D"), (l, (h+floor)/2, "d"),
                    (c, floor+self.b/2, "r"), (r, (h+floor)/2, "u"))
        self.stroke((r, h, "d"), (r, (h+floor)/2, "d"), (r, foot+235, "d"), (c, foot+self.b/2, "l"),
                    (l, foot+202, "u"), (l, foot+221, "u"))

        l, c, r = self.start("ჩ", self.opt(478, 530, 596), dense=True, left=26)
        apex = self.head + self.over
        roof = self.opt(448, 462, 484) if self.caps else top
        self.stroke((l, 0, "u"), (l, apex-205, "u"), (c-8, apex-self.b/2, "r"),
                    (r-55, (roof+apex-self.b)/2, "d"), (c-12, roof-self.b/2, "l", .76))
        # Start inside the stem so the shoulder leaves a continuous edge.
        self.stroke((l, roof*.46, "u", .86), (c, roof-self.b/2, "r", .88),
                    (r, roof*.5, "d"), (r-56, 0, "D"))

    def branches(self):
        """Shin, tsan, ts'il, ch'ar, jan and hae."""
        top, h, base, foot = self.top, self.h, self.base, self.foot
        for ch in "შწ":
            l, c, r = self.start(ch, self.opt(490, 540, 608), dense=True,
                                 left=24 if ch == "წ" else 0, right=24 if ch == "შ" else 0)
            head = self.head + self.over
            rim = self.opt(452, 466, 490) if self.caps else top
            self.oval(0, base, 2*c, rim, stem="right" if ch == "შ" else "left")
            mirror = 1 if ch == "შ" else -1
            x = c - 34*mirror
            side = r if ch == "შ" else l
            d = "r" if ch == "შ" else "l"
            self.stroke((x, head-226, "u"), ((side+x)/2, head-self.b/2, d),
                        (side, head-196, "d"), (side, (base+rim)/2, "d"))
            self.stroke((c-mirror*(c-12), head-self.b/2, d, .9),
                        (c-mirror*(c-66), head-self.b/2, d, .9), (x, head-226, "d"))

        l, c, r = self.start("ც", self.opt(566, 616, 684), dense=True)
        y = foot + (h-foot)*.54
        x = c+12
        self.stroke((l+92, h, "D"), (l, y-26, "d"), (c, foot+self.b/2, "r"),
                    (r, (y+foot)/2, "u"), (x, y, "l", .88))
        self.stroke((x+34, h, "d"), (r-34, y+(h-y)*.36, "d"), (x, y, "l", .88))

        l, c, r = self.start("ჭ", self.opt(476, 532, 604), dense=True, right=104)
        v, b = self.v, self.b
        y = h-b/2
        # Keep both the counter and the opening below it clear as the
        # capital gets heavier. Its lower hook has no descender space.
        tip = 270
        if self.caps:
            y -= self.opt(138, 123, 96)
            tip = self.opt(270, 252, 238)
        floor = foot + (y-foot)*(.465 if self.caps else .48)
        mid = (floor+y)/2
        self.stroke((l, foot+tip, "d"), (l, foot+211, "d"), (c, foot+b/2, "r"),
                    (r, foot+237, "u"), (r, mid+28, "u"), (r, self.head, "u"))
        self.stroke((r, mid+28, "d"), (c, floor+b/2, "l"), (l+10, mid+16, "u"),
                    (c, y, "r"), (2*c+90, y, "r"))

        l, c, r = self.start("ჯ", self.opt(452, 514, 584))
        y = foot + .56*(h-foot)
        self.stroke((l, foot+258, "d"), (l, foot+212, "d"), (c, foot+self.b/2, "r"),
                    (r, (foot+y)/2, "u"), (c, y, "l"))
        self.box(c-l, y-self.b/2, c+l, h)
        line = h-self.opt(130, 146, 162)
        self.box(14, line-self.b*.45, 2*c-14, line+self.b*.45)

        l, c, r = self.start("ჰ", self.opt(436, 494, 570), dense=True)
        high = self.head
        y, z = high*.65, high*.36
        x = c - 34
        self.stroke((x, high, "d", .86), (r-56, .77*high, "d", .86), (x, y, "l", .87))
        self.stroke((x, y, "r"), (r-16, (y+z)/2, "d"), (x, z, "l"), scale=.87)
        self.stroke((x, z, "r", .87), (r, z*.50, "d"), (c, base+self.b/2, "l"), (l, z*.60, "u"))

    def signs(self):
        radius = self.opt(33, 59, 85)
        step = self.opt(154, 168, 194)
        self.start("჻", step + 2*radius, left=18, right=18)
        y = self.font.info.xHeight / 2
        for x, y0 in ((radius, y+step), (radius, y-step), (radius+step, y)):
            k = .59 * radius
            self.shape((x, y0-radius), (x+k, y0-radius, x+radius, y0-k, x+radius, y0),
                       (x+radius, y0+k, x+k, y0+radius, x, y0+radius),
                       (x-k, y0+radius, x-radius, y0+k, x-radius, y0),
                       (x-radius, y0-k, x-k, y0-radius, x, y0-radius))
        for tabular in (False, True):
            advance = self.font["zero.tnum"].width if tabular else self.opt(714, 738, 758)
            l, c, r = self.start("₾", advance - 2*self.side, dense=True, tabular=tabular)
            self.stroke((r, 354, "u"), (c, 650-self.b/2, "l"), (l, 326, "d"),
                        (c+20, self.b/2, "r"))
            self.box(6, 0, 2*c-36, self.b)
            t = self.opt(28, 64, 84)
            dx = (t+self.opt(100, 84, 62))/2
            for x in (c-dx, c+dx):
                self.box(x-t/2, 354, x+t/2, 746)


def inset_variable_joins(font):
    """Recess the hidden edge of a Georgian stroke cap into its partner.

    Some returning strokes end on the same line in the same direction.
    Keep one complete cap on the outside. Move the centre of the other
    cap five units into the ink to avoid drawing a coincident edge.
    """
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

    letters = "ჟფშცწჰ"
    cmap = font.getBestCmap()
    for char in letters + letters.upper():
        name = cmap[ord(char)]
        glyph = font["glyf"][name]
        if glyph.isComposite() or glyph.program:
            raise ValueError(f"Expected an unhinted simple glyph for {char}")
        points = list(glyph.coordinates)
        ends = glyph.endPtsOfContours
        seen = set()
        joins = []
        for i, (a, b) in enumerate(zip(points, points[1:])):
            if i in ends or not (glyph.flags[i] & glyph.flags[i + 1] & 1):
                continue
            if (a, b) in seen:
                joins.append(i)
            seen.add((a, b))
        for i in reversed(joins):
            (x, y), (u, v) = points[i:i + 2]
            mid = ((x + u + 1) // 2, (y + v + 1) // 2)
            # The caps point up (also in italic) or left. In TrueType
            # clockwise contours the interior lies to the right.
            if v - y > abs(u - x):
                inset = (mid[0] + 5, mid[1])
            elif x - u > abs(v - y):
                inset = (mid[0], mid[1] + 5)
            else:
                raise ValueError(f"Unexpected cap direction in {char}")
            points.insert(i + 1, inset)
            glyph.flags.insert(i + 1, 1)
            ends[:] = [end + (end > i) for end in ends]
            for var in font["gvar"].variations[name]:
                # Preserve the original interpolation spans when either
                # endpoint uses an inferred delta. Keep phantom points last.
                left, right = var.coordinates[i:i + 2]
                delta = None
                if left is not None and right is not None:
                    delta = tuple((a + b + 1) // 2 for a, b in zip(left, right))
                var.coordinates.insert(i + 1, delta)
        if joins:
            glyph.coordinates = GlyphCoordinates(points)


def clean_static_joins(font):
    """Collapse rounding artifacts on unhinted static Georgian stems.

    An intersection can round to a one-unit line or a tiny quadratic.
    Where it meets a long straight, keep that straight's endpoint.
    """
    glyf = font["glyf"]
    for letter in "მორუქყშწჭ":
        for char in (letter, letter.upper()):
            name = f"uni{ord(char):04X}"
            if name not in glyf:
                continue
            glyph = glyf[name]
            points, flags = glyph.coordinates, glyph.flags
            start = 0
            remove, ends = [], []
            for end in glyph.endPtsOfContours:
                knots = [i for i in range(start, end + 1) if flags[i] & 1]
                for k, i in enumerate(knots):
                    j = knots[(k + 1) % len(knots)]
                    a, b = complex(*points[i]), complex(*points[j])
                    if abs(a.real-b.real) > 1 or abs(a.imag-b.imag) > 2:
                        continue
                    # Only a line or a collapsed quadratic with its control
                    # between the rounded ends. Never trim a real curve.
                    span = (j-i) % (end-start+1)
                    if span == 2:
                        ctrl = complex(*points[start if i == end else i+1])
                        if (ctrl.real-a.real)*(ctrl.real-b.real) > 0 or (ctrl.imag-a.imag)*(ctrl.imag-b.imag) > 0:
                            continue
                    elif span != 1:
                        continue
                    prev = end if i == start else i-1
                    after = start if j == end else j+1
                    before = a - complex(*points[prev])
                    beyond = complex(*points[after]) - b
                    if min(abs(before), abs(beyond)) < 4:
                        continue
                    if not (flags[prev] & 1 or flags[after] & 1):
                        # Two curves can also meet on a stem tangent.
                        if before.imag * beyond.imag <= 0 or any(
                                abs(v.real) > .25 * abs(v.imag) for v in (before, beyond)):
                            continue
                    keep = points[i] if flags[prev] & 1 else points[j]
                    # Retain the first point, which carries the overlap flag.
                    points[i if j != start else j] = keep
                    remove.append(j if j != start else i)
                    if span == 2:
                        remove.append(start if i == end else i+1)
                ends.append(end - len(remove))
                start = end + 1
            for index in sorted(remove, reverse=True):
                del points[index], flags[index]
            glyph.endPtsOfContours = ends


def extend(masters, italic):
    for weight, font in masters.items():
        before = set(font.keys())
        for caps in (False, True):
            design = Georgian(font, weight, italic, caps)
            design.single_bowls()
            design.two_storeys()
            design.arches()
            design.tailed()
            design.descenders()
            design.branches()
            if caps:
                design.signs()
        font.glyphOrder = font.glyphOrder + sorted(set(font.keys()) - before)
        font.features.text = font.features.text.replace(
            "languagesystem DFLT dflt;", "languagesystem DFLT dflt;\nlanguagesystem geor dflt;", 1
        ).replace("} tnum;", "sub uni20BE by uni20BE.tnum;\n} tnum;", 1)
