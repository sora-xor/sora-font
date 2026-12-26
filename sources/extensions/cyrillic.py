"""Cyrillic outlines for Sora's three weight masters.

The two scripts share their round, diagonal, and stem constructions. Custom
outlines below use the upright design grid, then follow the lean of H and n.
Distances are in 1000 upem units. A triple gives Thin, Regular, ExtraBold.
"""

from math import tan, radians

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.transformPen import TransformPen


def _name(ch):
    return f"uni{ord(ch):04X}"


class _Forms:
    def __init__(self, font, weight, italic, caps):
        self.font = font
        self.index = (100, 400, 800).index(weight)
        self.slant = tan(radians(9)) if italic else 0
        self.caps = caps
        self.h = font.info.capHeight if caps else font.info.xHeight
        self.v = self.val(32, 98, 186) if caps else self.val(32, 96, 182)
        self.bar = self.val(30, 88, 162) if caps else self.val(30, 86, 152)
        self.side = self.val(130, 106, 74) if caps else self.val(108, 92, 66)
        self.round = self.val(70, 56, 38) if caps else self.val(62, 52, 34)
        self.over = self.val(16, 18, 20)
        self.clear = self.val(36, 28, 22)
        self.short = self.val(134, 146, 166) if caps else self.val(120, 138, 160)
        self.stem = "H" if caps else "n"
        self.o = "O" if caps else "o"
        self.width = font[self.stem].width
        self.groups = {1: {}, 2: {}}
        for key, members in font.groups.items():
            if key.startswith(("public.kern1.", "public.kern2.")):
                self.groups[int(key[11])].update(dict.fromkeys(members, key))

    def val(self, *values):
        return values[self.index]

    def new(self, ch, width, left=None, right=None, top=None):
        """Assign the left and right profiles separately for class kerning."""
        if not self.caps:
            ch = ch.lower()
        name = _name(ch)
        self.g = self.font.newGlyph(name)
        self.g.width = round(width)
        self.g.unicodes = [ord(ch)]
        self.g.appendAnchor(dict(name="top", x=round((top or width / 2) + self.slant * self.h / 2),
                                 y=self.h))
        self.g.appendAnchor(dict(name="bottom", x=round(width / 2 - self.slant * self.h / 2), y=0))
        for side, source in ((2, left or self.stem), (1, right or self.stem)):
            group = self.groups[side].get(source)
            if group:
                self.font.groups[group].append(name)
                self.groups[side][name] = group
        return self.g

    def alias(self, ch, source):
        glyph = self.font[source]
        self.new(ch, glyph.width, source, source)
        # A Latin source can have just a top anchor. Preserve the default
        # bottom attachment in that case, including on derived forms like Ӑ.
        source_anchors = {a.name: a for a in glyph.anchors}
        for anchor in self.g.anchors:
            if anchor.name in source_anchors:
                original = source_anchors[anchor.name]
                anchor.x, anchor.y = original.x, original.y
        self.g.getPen().addComponent(source, (1, 0, 0, 1, 0, 0))

    def accent(self, ch, base, mark):
        """Re-use Sora's combining marks, including their italic correction."""
        source = _name(base if self.caps else base.lower())
        glyph = self.font[source]
        mark += "comb.case" if self.caps else "comb"
        def anchor(g, name):
            return next(a for a in g.anchors if a.name == name)
        at = anchor(glyph, "top")
        attach = anchor(self.font[mark], "_top")
        dx, dy = (round(at.x - attach.x), round(at.y - attach.y))
        self.alias(ch, source)
        self.g.getPen().addComponent(mark, (1, 0, 0, 1, dx, dy))
        top = anchor(self.g, "top")
        origin = anchor(self.font[mark], "top")
        top.x, top.y = round(origin.x + dx), round(origin.y + dy)

    def copy(self, source, x=0, y=0, sx=1, sy=1, *, height=None, contours=None):
        # Unslant the original before any reflection. This keeps angled
        # counterparts such as И and Я leaning the same way as N and R.
        h0 = self.h if height is None else height
        s = self.slant
        transform = (sx, 0, s * (sy - sx), sy,
                     x + s * (sx * h0 / 2 + y - self.h / 2), y)
        pen = self.g.getPen()
        if sx * sy < 0:
            pen = ReverseContourPen(pen)
        pen = TransformPen(pen, transform)
        glyph = self.font[source]
        if contours is None:
            glyph.draw(pen)
        else:
            for i in contours:
                glyph.contours[i].draw(pen)

    def draw(self, *points, hole=False):
        """Pairs are straight vertices. Six values form one cubic segment."""
        def xy(x, y):
            return round(x + self.slant * (y - self.h / 2)), round(y)
        path = RecordingPen()
        path.moveTo(xy(*points[0]))
        for pt in points[1:]:
            if len(pt) == 2:
                path.lineTo(xy(*pt))
            else:
                path.curveTo(xy(*pt[:2]), xy(*pt[2:4]), xy(*pt[4:]))
        path.closePath()
        area = AreaPen()
        path.replay(area)
        pen = self.g.getPen()
        if (area.value < 0) != hole:
            pen = ReverseContourPen(pen)
        path.replay(pen)

    def box(self, l, b, r, t):
        self.draw((l, b), (r, b), (r, t), (l, t))

    def tail(self, edge, *, centered=False):
        v = self.v
        end = edge if centered else edge + self.val(66, 68, 80)
        self.box(end - v, -self.short, end, self.bar)
        if not centered:
            self.box(edge - v * .6, 0, end - v * .4, self.bar)

    def bowl(self, start, end, low, high, thickness, *, mirror=False):
        """One open counter, in the style of the P and B bowls."""
        breadth = end - start
        v = self.v
        mid = (low + high) / 2
        top = high - thickness
        bottom = low + thickness
        radius = min(max((high - low) * .54, v * 1.25), breadth * .77)
        flat = end - radius
        width = radius * .64
        end_in = end - v
        inside = end_in - min((top - bottom) * .53, (end_in - start) * .65)
        points = [
            (start, low), (flat, low),
            (flat + width, low, end, low + (mid - low) * .37, end, mid),
            (end, mid + (high - mid) * .63, flat + width, high, flat, high),
            (start, high), (start, top), (inside, top),
            (inside + (end_in - inside) * .66, top, end_in, mid + (top - mid) * .62, end_in, mid),
            (end_in, mid - (mid - bottom) * .62, inside + (end_in - inside) * .66, bottom, inside, bottom),
            (start, bottom)
        ]
        if mirror:
            points = [tuple(start + end - n if i % 2 == 0 else n for i, n in enumerate(pt))
                      for pt in points]
        self.draw(*points)

    def yi(self):
        # Ukrainian її must leave a gap between the adjacent pairs of dots.
        # The Latin dieresis extends well beyond the narrow I in heavy weights.
        base = "I" if self.caps else "idotless"
        mark = "dieresiscomb.case" if self.caps else "dieresiscomb"
        pad = self.val(0, 6, 12)
        w = self.font[base].width + 2 * pad
        self.new("Ї", w, "H" if self.caps else "h")
        self.copy(base, x=pad)
        accent = self.font[mark]
        lo, bottom, hi, top = accent.getBounds(self.font)
        s = self.val(242, 274, 318) / (hi - lo)
        center = (top + bottom) / 2
        x = w / 2 + self.slant * (center - self.h / 2)
        transform = (s, 0, 0, s, x - s * (lo + hi) / 2, center * (1 - s))
        dots = DecomposingRecordingPen(self.font)
        accent.draw(dots)
        dots.replay(TransformPen(self.g.getPen(), transform))
        anchor = next(a for a in self.g.anchors if a.name == "top")
        anchor.y = round(center + s * (top - center))
        anchor.x = round(w / 2 + self.slant * (anchor.y - self.h / 2))

    def common(self):
        # Sora's obliques preserve upright letterforms. In particular, keep
        # the Cyrillic т and п distinct from their Serbian cursive variants.
        originals = {
            "А": "A", "В": "B", "Е": "E", "Ё": "Edieresis",
            "М": "M", "Н": "H", "О": "O", "Р": "P", "С": "C", "Т": "T",
            "Х": "X", "І": "I", "Ј": "J", "Ѕ": "S",
            "Ѐ": "Egrave",
        } if self.caps else {
            "а": "a", "е": "e", "ё": "edieresis", "о": "o", "р": "p",
            "с": "c", "х": "x", "і": "i",
            "ј": "j", "ѕ": "s", "һ": "h", "ѐ": "egrave",
        }
        for ch, name in originals.items():
            self.alias(ch, name)
        if not self.caps:
            # The lower point projects into a following capital Х or А
            # because their italic stems pivot higher up the design grid.
            self.font[_name("х")].width += self.val(0, 0, 20)
        self.yi()
        h, v, b, l = self.h, self.v, self.bar, self.side
        w = self.width
        r = w - l
        if not self.caps:
            self.new("Н", w)
            self.box(l, 0, l + v, h)
            self.box(r - v, 0, r, h)
            self.box(l + v * .6, (h - b) / 2, r - v * .6, (h + b) / 2)
            w_t = self.val(460, 494, 536)
            self.new("Т", w_t, "v", "v")
            self.box((w_t - v) / 2, 0, (w_t + v) / 2, h - b / 2)
            self.box(self.clear, h - b, w_t - self.clear, h)
            self.new("М", self.val(754, 782, 864))
            # Preserve the high, blunt vertex that gives Sora M its silhouette.
            rw = self.g.width - l
            center = self.g.width / 2
            cap = self.val(39, 120, 224)
            foot = self.val(23, 57, 80)
            mid = self.val(110, 104, 98)
            self.draw((l, 0), (l + v * .92, 0), (l + v * .92, h - b * 1.27),
                      (l + v * .82, h - b * 1.27), (center - foot, mid), (center + foot, mid),
                      (rw - v * .88, h - b * 1.27), (rw - v, h - b * 1.27),
                      (rw - v, 0), (rw, 0), (rw, h), (rw - cap, h),
                      (center + 6, mid + b * 1.05), (center - 6, mid + b * 1.05),
                      (l + cap, h), (l, h))
            self.new("В", self.val(548, 574, 606), right="o")
            # Keep the smaller upper counter open at reading sizes.
            t = self.val(28, 72, 104)
            self.box(l, 0, l + v, h)
            self.bowl(l + .65 * v, self.g.width - self.round, 0, h / 2 + t * .51, t)
            self.bowl(l + .65 * v, self.g.width - self.round - 23, h / 2 - t * .32, h, t)
        self.new("И", self.font["N"].width if self.caps else w + self.val(12, 28, 40))
        if self.caps:
            self.copy("N", x=self.g.width, sx=-1)
        else:
            r = self.g.width - l
            shoulder = self.val(56, 146, 268)
            t = v * .95
            self.draw((r, 0), (r - t, 0), (r - t, h - b * .8),
                      (r - t * .86, h - b), (r - t * .86 - 22, h - b),
                      (l + shoulder, 0), (l, 0), (l, h), (l + t, h), (l + t, b * .8),
                      (l + t * .86, b), (l + t * .86 + 22, b), (r - shoulder, h), (r, h))
        self.accent("Й", "И", "breve")
        self.accent("Ѝ", "И", "grave")
        self.accent("Ӣ", "И", "macron")

    def stems(self):
        h, v, b, l = self.h, self.v, self.bar, self.side
        w = self.width
        r = w - l
        for ch in "ПЦЏШЩҢ":
            n = 3 if ch in "ШЩ" else 2
            width = w if n == 2 else (
                self.val(1098, 1100, 1106) if self.caps else self.val(888, 908, 952))
            r = width - l
            offset = self.val(18, 30, 60) if ch in "ЦЩҢ" else 0
            self.new(ch, width + offset)
            for i in range(n):
                x = l + i * (r - l - v) / (n - 1)
                self.box(x, 0, x + v, h)
            y = {"П": h - b, "Ң": (h - b) / 2}.get(ch, 0)
            self.box(l + v / 2, y, r - v / 2, y + b)
            if ch == "Џ":
                self.tail((width + v) / 2, centered=True)
            elif ch in "ЦЩҢ":
                self.tail(r)
        # Г and regional forms with raised or stroked bars.
        for ch in "ГҐҒ":
            w = self.val(568, 570, 592) if self.caps else self.val(442, 460, 486)
            r = w - self.clear
            self.new(ch, w, right="T" if self.caps else "v", top=(l + r) / 2)
            self.box(l, 0, l + v, h)
            self.box(l + v / 2, h - b, r, h)
            if ch == "Ґ":
                self.box(r - v, h - b / 2, r, h + self.val(124, 130, 140))
            if ch == "Ғ":
                self.box(l - self.val(90, 84, 66), .51 * h - b * .42,
                         r - 64, .51 * h + b * .42)
        self.accent("Ѓ", "Г", "acute")

    def diagonals(self):
        h, l, v = self.h, self.side, self.v
        k = "K" if self.caps else "k"
        key = "X" if self.caps else "x"
        width = self.font[k].width
        pad = self.val(44, 40, 34) if self.caps else self.val(20, 22, 24)
        self.new("К", width + pad, right=k)
        self.box(l, 0, l + v, h)
        self.copy(k, contours=[0])
        self.accent("Ќ", "К", "acute")
        # Bashkir Ҡ has a short arm at the top left. Move the whole К
        # right to make room, keeping the Latin K/k diagonals and spacing.
        arm = self.val(130, 142, 154) if self.caps else self.val(108, 118, 130)
        shift = self.clear + 12 + arm - l
        self.new("Ҡ", width + pad + shift, right=k)
        self.copy(_name("К" if self.caps else "к"), x=shift)
        self.box(l + shift - arm, h - self.bar, l + shift + v / 2, h)
        self.new("Ж", 2 * (width + pad - l) - v, key, key)
        center = self.g.width / 2
        self.box(center - v / 2, 0, center + v / 2, h)
        self.copy(k, x=width + pad - 2 * l - v, contours=[0])
        self.copy(k, x=width + pad, sx=-1, contours=[0])
        self.new("Қ", width + self.val(60, 84, 112), right=None)
        self.copy(k, contours=[0])
        self.box(l, 0, l + v, h)
        foot = width + self.val(26, 42, 66)
        self.box(foot - v, -self.short, foot, self.bar)
        self.box(width - v * .9, 0, foot, self.bar)
        self.new("Ҳ", self.font[key].width + self.val(34, 52, 76) + 24, key)
        self.copy(key)
        foot = self.g.width - self.clear - 24
        self.box(foot - v, -self.short, foot, self.bar)
        self.box(foot - v - 44, 0, foot, self.bar)

    def legs(self):
        h, v, b, l = self.h, self.v, self.bar, self.side
        # A rising curved left leg, with a short flat exit like Sora's y.
        for ch in "ЛДЉ":
            fold = ch == "Д"
            lead = self.clear
            run = self.val(138, 158, 176) if self.caps else self.val(100, 116, 122)
            if fold and not self.caps:
                # The crossbar closes the space between the legs of д.
                # Bring its shoulder left without moving either foot.
                run = self.val(100, 116, 50)
            r = self.width - l
            start = lead + (110 if fold else 56)
            x = start + run
            extra = 0
            if ch == "Љ":
                extra = self.val(346, 366, 378) if self.caps else self.val(280, 296, 322)
            if fold:
                r += 22
            self.new(ch, r + l + extra + (self.val(32, 48, 82) if fold else 0), "A" if self.caps else "x",
                     self.o if ch == "Љ" else self.stem)
            shoulder = 145 if fold and not self.caps and self.index == 2 else v * .95
            self.draw((start - 32, 0), (start + 12, 0),
                      (x + shoulder - 44, 0, x + shoulder - 30, h * .25, x + shoulder - 18, h * .46),
                      (x + shoulder, h - b), (r - v * .62, h - b),
                      (r - v * .62, h), (x, h),
                      (x - 18, h * .48),
                      (x - 26, h * .24, x - 40, b, start, b),
                      (start - 32, b))
            self.box(r - v, 0, r, h)
            if fold:
                end = r + self.val(86, 88, 96)
                self.box(lead, 0, end, b)
                self.box(lead, -self.short, lead + v, b * .5)
                self.box(end - v, -self.short, end, b * .5)
            if ch == "Љ":
                self.bowl(r - .42 * v, r + extra + l - self.round,
                          0, self.shoulder(), self.bowl_bar())

    def shoulder(self):
        return self.val(412, 438, 478) if self.caps else self.val(302, 332, 370)

    def bowl_bar(self):
        return self.val(30, 85, 144) if self.caps else self.val(30, 77, 127)

    def bowls(self):
        h, v, b, l = self.h, self.v, self.bar, self.side
        t = self.bowl_bar()
        w = self.font["R"].width
        if self.caps:
            self.new("Я", w, "X")
            self.copy("R", x=w, sx=-1)
        else:
            w = self.val(546, 594, 648)
            self.new("Я", w, "x")
            r = w - l
            self.box(r - v, 0, r, h)
            head = self.val(214, 205, 186)
            self.bowl(self.round, r - .42 * v, head, h, t, mirror=True)
            base = self.val(26, 18, 10)
            thick = self.val(44, 113, 201)
            distance = self.val(166, 139, 110)
            self.draw((base, 0), (base + thick, 0),
                      (base + thick + distance, head + t * .5),
                      (base + distance, head + t * .5))
        for ch in ("Ь", "Ъ", "Ы", "Њ", "Б"):
            if ch == "Б" and not self.caps:
                continue
            x = l
            if ch == "Ъ":
                x = self.val(238, 224, 212) if self.caps else self.val(194, 178, 166)
            elif ch == "Њ":
                x = self.width - l - v
            bowl_width = self.val(438, 502, 566) if self.caps else self.val(368, 422, 486)
            if ch == "Њ":
                bowl_width -= 22
            right = x + bowl_width
            width = right + self.round
            if ch == "Ы":
                width = right + self.val(148, 122, 84) + v + l
            self.new(ch, width, "T" if ch == "Ъ" and self.caps else self.stem,
                     self.stem if ch == "Ы" else self.o)
            self.box(x, 0, x + v, h)
            if ch == "Њ":
                self.box(l, 0, l + v, h)
                self.box(l + .5 * v, self.shoulder() - t, x + .5 * v, self.shoulder())
            if ch == "Ъ":
                self.box(self.clear, h - b, x + v * .5, h)
            if ch == "Ы":
                self.box(width - l - v, 0, width - l, h)
            if ch == "Б":
                self.box(x + .5 * v, h - b, right - 44, h)
            self.bowl(x + v * .56, right, 0, self.shoulder(), t)
        if not self.caps:
            # Lowercase б has a continuous sweep above the bowl. A short
            # shoulder projects beyond the curve into the right sidebearing.
            w = self.font["o"].width
            self.new("Б", w, "b", "o")
            self.copy("o")
            l = self.round
            t = self.val(29, 82, 136)
            top = self.val(730, 752, 792)
            far = w - self.val(106, 90, 78)
            turn = top - self.val(38, 34, 22)
            self.draw((l, h * .49), (l + v * .93, h * .52),
                      (l + v * .93, turn - t - 52, w * .36, turn - t - 28, w * .54, turn - t - 18),
                      (w * .79, turn - t - 4, far - 34, top - t - 16, far, top - t),
                      (far, top), (far - 44, top - 20, w * .76, turn - 3, w * .5, turn - 20),
                      (w * .29, turn - 34, l, turn - 100, l, h * .49))

    def round_forms(self):
        h, v, b, l = self.h, self.v, self.bar, self.side
        ow = self.font[self.o].width
        c = "C" if self.caps else "c"
        ww = self.font[c].width
        for ch in ("Э", "Є"):
            self.new(ch, ww, "S" if ch == "Э" and self.caps else self.o,
                     c if ch == "Є" else self.o)
            x = ww if ch == "Э" else 0
            self.copy(c, x=x, sx=-1 if ch == "Э" else 1)
            edge = self.round + v * .56
            reach = ww * (.65 if self.caps else self.val(.67, .64, .565))
            if ch == "Э":
                edge, reach = ww - reach, ww - edge
            self.box(edge, h / 2 - b * .43, reach, h / 2 + b * .43)
        self.new("Ө", ow, self.o, self.o)
        self.copy(self.o)
        # Lowercase ө has two very shallow counters in ExtraBold.
        half = 48 if not self.caps and self.index == 2 else b * .42
        self.box(self.round + v * .55, h / 2 - half,
                 ow - self.round - v * .55, h / 2 + half)
        if self.caps:
            self.new("Ә", ww + 12, "S", "O")
            # Capital schwa. Draw its lower bowl separately, as the
            # crossbar is also the upper boundary of its closed counter.
            o = self.over
            mid = h * .50
            r = ww + 12 - self.round
            x = self.round
            center = (x + r) / 2
            top = h + o
            t = b * .86
            self.draw((x, mid + t / 2), (r - v, mid + t / 2),
                      (r - v, top - b - 90, center + 114, top - b, center, top - b),
                      (center - 95, top - b, x + v + 44, top - b - 43, x + v + 22, h * .65),
                      (x + 22, h * .65), (x + 36, h * .86, center - 178, top, center, top),
                      (r - 112, top, r, h * .79, r, mid),
                      (r, h * .22, r - 120, -o, center, -o),
                      (x + 122, -o, x, h * .19, x, mid - 12))
            self.draw((x + v, mid - t / 2),
                      (x + v + 5, h * .17, center - 107, b - o, center, b - o),
                      (center + 102, b - o, r - v - 8, h * .17, r - v, mid - t / 2), hole=True)
        else:
            w = self.font["e"].width
            self.new("Ә", w, "o", "o")
            self.copy("e", x=w, y=h, sx=-1, sy=-1)
        # Ю joins the standard round to a left stem.
        x = l + v + self.val(60, 58, 46)
        self.new("Ю", ow + x, right=self.o)
        self.copy(self.o, x=x)
        self.box(l, 0, l + v, h)
        self.box(l + v * .62, (h - b) / 2,
                 x + self.round + v * .5, (h + b) / 2)
        # Ф is vertically symmetric, with its through-stroke extending
        # above and below the bowl.
        w = self.val(942, 984, 1036) if self.caps else self.val(824, 866, 920)
        self.new("Ф", w, self.o, self.o)
        base = self.val(86, 84, 86) if self.caps else -self.over
        top = h - base
        x, y = w / 2, h / 2
        t = b * .92
        def oval(rx, ry, hole=False):
            k = .595
            self.draw((x - rx, y),
                      (x - rx, y + k * ry, x - rx * k, y + ry, x, y + ry),
                      (x + rx * k, y + ry, x + rx, y + k * ry, x + rx, y),
                      (x + rx, y - k * ry, x + rx * k, y - ry, x, y - ry),
                      (x - rx * k, y - ry, x - rx, y - k * ry, x - rx, y), hole=hole)
        oval(x - self.round, top - y)
        oval(x - self.round - v, top - y - t, True)
        self.box(x - v / 2, -20 if self.caps else -200, x + v / 2, 750 if self.caps else 730)

    def ze(self):
        # The horizontal terminals of З echo C/c. The central bridge is
        # slightly lighter than the two outer arcs to keep both counters open.
        w = self.val(636, 654, 684) if self.caps else self.val(538, 560, 592)
        self.new("З", w, "S" if self.caps else "s", self.o)
        h, v = self.h, self.v
        t = self.val(30, 84, 138) if self.caps else self.val(28, 71, 113)
        l = self.round - 6
        r = w - self.round
        m = w * .49
        b = -self.over
        a = h + self.over
        y = h * .51
        left = w * .37
        x = r - 22
        waist = t * .44
        low = h * .235
        high = h * .778
        self.draw((l, low),
                  (l + 10, b + low * .39, l + (m - l) * .35, b, m, b),
                  (r - (r - m) * .31, b, r, low * .38, r, low),
                  (r, low + (y - low) * .57, r - .12 * w, y - 12, r - .25 * w, y),
                  (x - .09 * w, y + 14, x, high - (high - y) * .53, x, high),
                  (x, a - (a - high) * .37, m + (x - m) * .61, a, m, a),
                  (l + (m - l) * .4, a, l + 32, a - (a - high) * .38, l + 18, high),
                  (l + 18 + .91 * v, high),
                  (l + 26 + .91 * v, high + (a - t - high) * .66,
                   m - (m - l - v) * .52, a - t, m, a - t),
                  (m + (x - v - m) * .64, a - t, x - v, high + (a - t - high) * .64, x - v, high),
                  (x - v, high - (high - y - waist) * .62, m + (x - v - m) * .6, y + waist, m, y + waist),
                  (left, y + waist), (left, y - waist), (m, y - waist),
                  (m + (r - v - m) * .64, y - waist, r - v, low + (y - waist - low) * .64, r - v, low),
                  (r - v, low - (low - b - t) * .62, m + (r - v - m) * .62, b + t, m, b + t),
                  (m - (m - l - v) * .6, b + t, l + v + 6, low - (low - b - t) * .58, l + v, low))

    def bashkir_hooks(self):
        # Turn the Latin ogonek to the right under each bowl. Its italic
        # slant pivots at the baseline, unlike the letters above it.
        for ch, base in (("Ҙ", _name("З" if self.caps else "з")),
                         ("Ҫ", "C" if self.caps else "c")):
            glyph = self.font[base]
            self.new(ch, glyph.width, base, base)
            self.copy(base)
            bottom = min((p for p in glyph.contours[0] if p.type), key=lambda p: p.y)
            center = bottom.x - self.slant * (bottom.y - self.h / 2)
            self.copy("ogonekcomb", x=center + 150, y=-8, sx=-1, sy=.9, height=0)

    def che(self):
        h, v, l = self.h, self.v, self.side
        w = self.width - (64 if self.caps else 34)
        r = w - l
        x = l - 16
        y = self.val(246, 237, 206) if self.caps else self.val(168, 160, 142)
        t = self.bar
        m = w * .46
        center = y + (h - y) * .48
        for ch in "ЧҶ":
            self.new(ch, w + (self.val(32, 40, 58) if ch == "Ҷ" else 0))
            self.box(r - v, 0, r, h)
            self.draw((x, h), (x, center),
                      (x, y + (center - y) * .32, x + (m - x) * .36, y, m, y),
                      (m + (r - m) * .32, y, r - v * .9, y + .055 * h, r - .5 * v, y + .1 * h),
                      (r - .5 * v, y + t + h * .1),
                      (r - v * .9, y + t + h * .035, m + (r - m) * .27, y + t, m, y + t),
                      (x + v + (m - x - v) * .36, y + t, x + v, center - (center - y - t) * .59,
                       x + v, center), (x + v, h))
            if ch == "Ҷ":
                self.tail(r)
        if self.caps:
            self.new("Һ", w)
            self.copy(_name("Ч"), x=w, y=h, sx=-1, sy=-1)

    def descenders(self):
        # Open the sidebearings of the dark masters so уу and үү do
        # not join at the x-height in Mongolian and Kyrgyz text.
        pad = self.val(0, 2, 12)
        if self.caps:
            sx = self.val(1.19, 1.16, 1.13)
            xh = self.font.info.xHeight
            sy = self.h / (xh + self.val(202, 208, 220))
            self.new("У", self.font["y"].width * sx + 2 * pad, "Y", "Y")
            self.copy("y", x=pad, y=self.h - sy * xh, sx=sx, sy=sy, height=xh)
        else:
            self.new("У", self.font["y"].width + 2 * pad, "y", "y")
            self.copy("y", x=pad)
        self.accent("Ў", "У", "breve")
        self.accent("Ӯ", "У", "macron")
        # Ү and Ұ have a straight stem. The lowercase forms descend;
        # keep the horizontal cut of Ұ distinct from the fork.
        sx = 1 if self.caps else .91
        width = self.font["Y"].width * sx + 2 * pad
        drop = self.h - self.font.info.capHeight
        partner = "Y" if self.caps else "v"
        for ch in "ҮҰ":
            self.new(ch, width, partner, partner)
            self.copy("Y", x=pad, y=drop, sx=sx, height=self.font.info.capHeight)
        x = width * .51
        y = drop + 144
        self.box(x - width * .29, y - self.bar * .36, x + width * .29, y + self.bar * .36)
        # Tatar Zhe with descender.
        source = _name("Ж" if self.caps else "ж")
        width = self.font[source].width
        key = "X" if self.caps else "x"
        self.new("Җ", width, key, key)
        self.copy(source)
        self.tail((width + self.v) / 2, centered=True)

    def south_slavic(self):
        v = self.v
        t = self.val(29, 76, 125)
        for ch in "ЋЂ":
            if self.caps:
                w = self.width
                l = self.val(201, 184, 156)
                r = w - self.round
                top = self.val(470, 464, 440)
                self.new(ch, w, "T", "O" if ch == "Ђ" else "H")
                self.box(self.clear, self.h - self.bar, w * .69, self.h)
                self.box(l, 0, l + v, self.h - self.bar * .5)
                y = top * .49
                m = (l + v + r) * .5
                self.draw((l + v * .66, top - .16 * self.h),
                          (l + v, top - .06 * self.h, m - 70, top, m, top),
                          (m + (r - m) * .7, top, r, y + (top - y) * .65, r, y),
                          (r, 0 if ch == "Ћ" else y * .9), (r - v, 0 if ch == "Ћ" else y * .9),
                          (r - v, y), (r - v, y + (top - y - t) * .61, m + (r - v - m) * .6, top - t, m, top - t),
                          (m - 46, top - t, l + v, top - t - 32, l + v * .66, top - t - .16 * self.h))
                if ch == "Ђ":
                    self.draw((r, y), (r, 68, r - 104, -12, m - 70, -12),
                              (m - 70, t - 12), (r - v - 60, t - 12, r - v, t + 36, r - v, y))
            else:
                w = self.font["h"].width
                self.new(ch, w, "h", "n")
                self.copy("h")
                self.box(8, 626 - .4 * t, w * .57, 626 + .4 * t)
                if ch == "Ђ":
                    r = w - self.val(102, 84, 56)
                    self.draw((r, 24), (r, -20), (r, -146, r - 64, -208, r - 202, -208),
                              (r - 246, -208), (r - 246, t - 208),
                              (r - 212, t - 208), (r - v - 16, t - 208, r - v, t - 166, r - v, -18),
                              (r - v, 24))

    def symbols(self):
        if _name("ʼ") not in self.font:
            self.alias("ʼ", "quoteright")
        if _name("№") not in self.font:
            x = self.font["N"].width - self.side + self.val(24, 32, 24)
            scale = self.val(.54, .55, .6)
            end = x + self.font["o"].width * scale
            self.new("№", end, "N", "H")
            self.copy("N")
            self.copy("o", x=x, y=self.h - self.font.info.xHeight * scale,
                      sx=scale, sy=scale, height=self.font.info.xHeight)
            self.box(x + 28, 288 - .73 * self.bar, end - 28, 288)


def extend(masters, italic):
    """Build both cases in a stable order, before designspace interpolation."""
    for weight, font in masters.items():
        before = set(font.keys())
        for caps in (True, False):
            forms = _Forms(font, weight, italic, caps)
            forms.common()
            forms.stems()
            forms.diagonals()
            forms.legs()
            forms.bowls()
            forms.round_forms()
            forms.ze()
            forms.bashkir_hooks()
            forms.che()
            forms.descenders()
            forms.south_slavic()
            if caps:
                forms.symbols()
        font.glyphOrder = font.glyphOrder + sorted(set(font.keys()) - before)
        if italic:
            # A preceding dash can touch the left end of Ғ's crossbar.
            # Commas and semicolons also need room for the leftward lean
            # at the baseline. Keep the inherited classes for other pairs.
            for left in ("endash", "emdash", "endash.case", "emdash.case"):
                font.kerning[left, _name("Ғ")] = forms.val(0, 8, 36)
            font.kerning["semicolon", _name("Ғ")] = forms.val(0, 4, 28)
            for left in ("comma", "semicolon"):
                font.kerning[left, _name("Д")] = forms.val(0, 4, 36)
            for right in "ЗҘ":
                font.kerning["comma", _name(right)] = forms.val(-22, -16, 20)
            font.kerning["comma", _name("У")] = forms.val(-68, -58, -36)
            for right, values in (("Д", (54, 60, 66)), ("д", (36, 44, 52)), ("у", (-34, 20, -8))):
                font.kerning["underscore", _name(right)] = forms.val(*values)
            # Keep a comma below clear of the right-hand descender.
            for letter in "дцң":
                for anchor in font[_name(letter)].anchors:
                    if anchor.name == "bottom":
                        anchor.x -= forms.val(0, 16, 66)
