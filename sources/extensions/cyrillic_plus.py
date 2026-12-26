"""Regional Cyrillic forms built on Sora's upright and oblique drawings."""

from .cyrillic import _Forms, _name


# Use the same bases, mark outlines and attachment points as decomposed text.
_ACCENTS = (
    ("Ӑ", "А", "breve"),
    ("Ӗ", "Е", "breve"),
    ("Ӝ", "Ж", "dieresis"),
    ("Ӟ", "З", "dieresis"),
    ("Ӥ", "И", "dieresis"),
    ("Ӧ", "О", "dieresis"),
    ("Ӱ", "У", "dieresis"),
    ("Ӳ", "У", "hungarumlaut"),
    ("Ӵ", "Ч", "dieresis"),
)


class _Regional(_Forms):
    def ghe_hook(self):
        # Sakha Ҕ. Its open hook turns back under the baseline, distinct
        # from both the closed counter of Б and the straight arm of Ғ.
        h, v, b, l = self.h, self.v, self.bar, self.side
        w = self.val(648, 686, 732) if self.caps else self.val(544, 586, 630)
        self.new("Ҕ", w, right=self.o)
        r = w - self.round
        m = (l + v + r) / 2
        t = self.bowl_bar()
        shoulder = self.shoulder()
        bottom = -self.val(104, 118, 132)
        center = (shoulder + bottom) / 2
        # Keep the implied quadratic point on the baseline in Regular ҕ.
        # The inner hook then crosses at the same height in both slants.
        inner = center - (.62 if self.caps else .595) * (center - bottom - t)
        self.box(l, 0, l + v, h)
        self.box(l + v / 2, h - b, r - 38, h)
        self.draw((l + v / 2, shoulder), (m, shoulder),
                  (m + .68 * (r - m), shoulder, r, shoulder - .39 * (shoulder - center), r, center),
                  (r, center - .67 * (center - bottom), m + .55 * (r - m), bottom, m - 24, bottom),
                  (m - 24, bottom + t),
                  (m + .52 * (r - v - m), bottom + t, r - v, inner, r - v, center),
                  (r - v, center + .63 * (shoulder - t - center), m + .64 * (r - v - m),
                   shoulder - t, m, shoulder - t),
                  (l + v / 2, shoulder - t))

    def ka_stroke(self):
        # Extend К at its waist to give the extra stroke its own space.
        k = "K" if self.caps else "k"
        arm = self.val(146, 180, 232) if self.caps else self.val(120, 158, 204)
        width = self.font[_name("К" if self.caps else "к")].width + arm
        self.new("Ҝ", width, right=k)
        v, l, h = self.v, self.side, self.h
        self.copy(k, x=arm, contours=[0])
        self.box(l, 0, l + v, h)
        mid = h * .486
        t = self.bar * .41
        self.box(l + v * .6, mid - t, l + v + arm + self.val(36, 42, 58), mid + t)
        x = l + v + arm * .42
        self.box(x - t, mid - h * .236, x + t, mid + h * .236)

    def en_ghe(self):
        # The second stem of Н doubles as the upright of Г.
        width = self.width
        r = width - self.side
        arm = self.val(266, 270, 274) if self.caps else self.val(192, 196, 202)
        self.new("Ҥ", r + arm + self.clear, right="T" if self.caps else "v")
        self.copy("H" if self.caps else _name("н"))
        self.box(r - self.v / 2, self.h - self.bar, r + arm, self.h)

    def che_stroke(self):
        name = _name("Ч" if self.caps else "ч")
        width = self.font[name].width
        self.new("Ҹ", width)
        self.copy(name)
        x = width / 2 - 8
        y = (self.val(246, 237, 206) if self.caps else self.val(168, 160, 142)) + self.bar / 2
        # Leave air on each side of the short stroke, even in bold ҹ.
        t = min(self.v * .38, width / 2 - self.side + 8 - self.v - self.clear)
        self.box(x - t, y - self.h * .256, x + t, y + self.h * .256)

    def en_tail(self):
        # Mongolian ӊ has an inward turn rather than the short straight
        # descender of ң. Continue the right stem with the same tangent.
        self.new("Ӊ", self.width)
        self.copy("H" if self.caps else _name("н"))
        r = self.width - self.side
        v, t = self.v, self.bowl_bar()
        x = r - v - self.val(140, 132, 116)
        end = -self.val(192, 204, 220)
        self.draw((r - v, 18), (r, 18), (r, 0),
                  (r, .73 * end, x + .65 * (r - x), end, x + 34, end),
                  (x, end), (x, end + t), (x + 24, end + t),
                  (r - v - 30, end + t, r - v, .64 * (end + t), r - v, 0))

    def yat(self):
        # Ѣ and ѣ share a tall stem. The lowercase crossbar sits at x-height.
        cap = self.font.info.capHeight
        l = self.val(192, 186, 178) if self.caps else self.val(160, 148, 134)
        r = l + (self.val(438, 502, 566) if self.caps else self.val(368, 422, 486))
        self.new("Ѣ", r + self.round, right=self.o, top=l + self.v / 2)
        t = self.bowl_bar()
        y = cap - self.val(100, 98, 94) if self.caps else self.h
        self.box(l, 0, l + self.v, cap)
        self.box(self.clear, y - t, r - 112, y)
        self.bowl(l + self.v * .56, r, 0, self.shoulder() - (36 if self.caps else 0), t)
        anchor = next(a for a in self.g.anchors if a.name == "top")
        anchor.x += round(self.slant * (cap - self.h))
        anchor.y = cap

    def big_yus(self):
        # Broad triangular head, flat crown and three legs. Keep the two
        # inner slopes away from the central leg at ExtraBold.
        h = self.h
        w = self.val(864, 924, 1012) if self.caps else self.val(728, 788, 894)
        self.new("Ѫ", w)
        v = self.v * .92
        x = w / 2
        l = self.val(88, 72, 54) if self.caps else self.val(76, 60, 44)
        r = w - l
        waist = h * .44
        t = self.bowl_bar() * .89
        peak = self.val(52, 86, 126)
        self.draw((l, 0), (l + v, 0), (l + v, waist - t / 2),
                  (r - v, waist - t / 2), (r - v, 0), (r, 0),
                  (r, waist + t / 2), (x + peak, h), (x - peak, h), (l, waist + t / 2))
        inset = self.val(44, 116, 194)
        self.draw((l + inset, waist + t / 2), (x - 12, h - t),
                  (x + 12, h - t), (r - inset, waist + t / 2), hole=True)
        self.box(x - v / 2, 0, x + v / 2, waist)


def extend(masters, italic):
    """Populate only missing codepoints, retaining existing master drawings."""
    for weight, font in masters.items():
        before = set(font.keys())
        encoded = {cp for glyph in font for cp in glyph.unicodes}
        for caps in (True, False):
            pen = _Regional(font, weight, italic, caps)

            def missing(ch):
                letter = ch if caps else ch.lower()
                return ord(letter) not in encoded and _name(letter) not in before

            for ch, base, mark in _ACCENTS:
                if missing(ch):
                    pen.accent(ch, base, mark)
            if missing("Ӕ"):
                pen.alias("Ӕ", "AE" if caps else "ae")
                if caps:
                    # Clear the diagonal foot in ХӔ at the heavy end.
                    pad = pen.val(0, 0, 26)
                    pen.g.move((pad, 0))
                    pen.g.width += pad
            if missing("Ӏ"):
                # The lowercase palochka is also a full ascender.
                pen.alias("Ӏ", "I")
            for ch, draw in (
                ("Ҕ", pen.ghe_hook), ("Ҝ", pen.ka_stroke),
                ("Ҥ", pen.en_ghe), ("Ҹ", pen.che_stroke),
                ("Ӊ", pen.en_tail), ("Ѣ", pen.yat), ("Ѫ", pen.big_yus),
            ):
                if missing(ch):
                    draw()
        font.glyphOrder = font.glyphOrder + sorted(set(font.keys()) - before)
