"""Urdu extensions to Sora's shared Arabic-script forms.

Run extend(masters, italic) after arabic.extend. The common base shapes,
joining stroke, harakat and lam-alef substitutions belong to arabic.py.
Here we draw the Urdu forms (including Persian letters), add Urdu marks,
and register the Urdu language system and localized Eastern numerals.
nastaliq.py supplies the descending forms after contextual joining.
"""

from . import arabic, nastaliq, urdu_numbers


def _retroflex(d, x, y):
    """The miniature tah of tteh, ddal and rreh. Keep a real aperture at 800."""
    stem, bar = d.opt(22, 43, 65), d.opt(20, 39, 57)
    y += d.opt(73, 60, 48)
    height = d.opt(202, 221, 254)
    left, right = x - d.opt(104, 120, 148), x + d.opt(108, 124, 151)
    shoulder = y + d.opt(132, 151, 177)
    mid = x + d.opt(47, 49, 53)
    # The curved shoulder meets the stem above the base on the inside.
    d.rect(left + 36, y, left + 36 + stem, y + height)
    d.path((left, y), (mid, y),
           (right - 23, y, right, y + 30, right, y + .5 * (shoulder - y)),
           (right, shoulder - 31, mid + 40, shoulder, mid, shoulder),
           (mid - 52, shoulder, left + 67, shoulder - 47, left + 36, y + bar),
           (left, y + bar))
    d.path((left + 46 + stem, y + bar),
           (left + 70 + stem, y + bar + 32, mid - 27, shoulder - bar, mid, shoulder - bar),
           (mid + 24, shoulder - bar, right - stem, shoulder - bar - 13, right - stem, (shoulder + y) / 2),
           (right - stem, y + bar + 10, mid + 20, y + bar, mid, y + bar), counter=True)
    return y + height


def _keheh(d, gaf):
    """A low curving seat and a flat cut at the tip of the rising stroke."""
    s, h = d.s, d.h
    # In joining forms only the left part of the seat disappears.
    knee = d.opt(84, 93, 106) if d.left else d.opt(333, 349, 374)
    side = d.side
    r = knee + d.opt(337, 373, 432)
    end = r + d.opt(12, 8, 0)
    top = d.opt(721, 735, 748)
    ledge = d.opt(509, 526, 544)
    corner = ledge - h
    bend = d.opt(143, 158, 194)
    x = r - d.opt(180, 211, 256)
    w = round(r + (d.opt(134, 148, 176) if d.right else side + 20))
    d.glyph.width = w
    d.path((x, 0), (r - 65, 0, r, bend - 61, r, bend),
           (r, bend + 89, r - 85, bend + 143, knee + 1.13 * s, corner + .52 * s),
           (end, top - h * 1.09), (end, top), (knee, ledge), (knee, corner),
           (knee + 124, corner - 99, r - s, bend + 57, r - s, bend),
           (r - s, bend - 46, x + 54, h, x, h))
    if d.left:
        d.rect(-14, 0, x + 6, h)
    else:
        y = d.tooth - 22
        q = side + d.opt(228, 248, 277)
        d.path((x + 6, 0), (q, 0), (side + 88, 0, side, 59, side, 214),
               (side, y), (side + s, y), (side + s, 214),
               (side + s, h + 27, q - 93, h, q, h), (x + 6, h))
    if d.right:
        d.path((r - s, bend), (r - 46, 30, r + 15, 0, w - 21, 0),
               (w + 14, 0), (w + 14, h), (w - 21, h),
               (w - 105, h, r + 16, bend + 26, r - 44, bend + 93))
    if gaf:
        gap, bar = d.opt(61, 53, 44), d.opt(26, 54, 86)
        d.path((knee, ledge + gap), (end, top + gap),
               (end, top + gap + bar), (knee, ledge + gap + bar))
        top += gap + bar
    return (knee + end) / 2, top, 0


def _barree(d):
    """Long yeh. Fold the final stroke under the join, shortening its return."""
    s, h = d.s, d.h
    l = d.side
    if d.right:
        w = d.opt(606, 651, 717)
        d.glyph.width = w
        b = -d.opt(201, 227, 271)
        m = (b + h) / 2
        x = l + d.opt(173, 191, 230)
        end = w - 79
        d.path((w + 14, h), (x, h), (l + 54, h, l, m + 59, l, m),
               (l, m - 68, l + 49, b, x, b), (end, b),
               (end, b + h), (x, b + h), (x - 68, b + h, l + s, m - 29, l + s, m),
               (l + s, m + 32, x - 64, 0, x, 0), (w + 14, 0))
        return w * .47, h, b

    w = d.opt(794, 831, 902)
    d.glyph.width = w
    top = d.opt(405, 444, 492)
    c = d.opt(344, 366, 393)
    right = c + d.opt(113, 132, 163)
    base = d.opt(205, 245, 314)
    end = w - d.side
    cusp = d.opt(112, 136, 173)
    d.path((end, 0), (base, 0), (l + 46, 0, l, 42, l, cusp),
           (l, cusp + 119, c - 113, top, c, top),
           (right - 47, top, right - 19, top - 25, right + 14, top - 63),
           (right + 14 - .68 * s, top - 63 - .72 * h),
           (right - .68 * s - 16, top - h - 11, c + 29, top - h, c, top - h),
           (c - 61, top - h, l + s, cusp + 69, l + s, cusp),
           (l + s, h + 12, base - 51, h, base, h), (end, h))
    return c, top, 0


def _goal(d):
    """Round heh goal in isolation, with a short open ending after a join."""
    h, s = d.h, d.s
    if d.left:
        # The small inverted comma stays visible under a medial tooth.
        x = d.opt(139, 151, 174)
        d.turn(x, d.tooth, -14)
        d.entry(x)
        r = d.opt(28, 47, 65)
        b = -d.opt(235, 255, 278)
        t = d.opt(25, 44, 65)
        d.oval(x + 3, b + r, r, r)
        d.path((x + 3 - r, b + r), (x - r, b + 87, x - 24, -91, x + 14, -52),
               (x + 14 + t, -52), (x - 15 + t, -115, x + 3 - r + t, b + 80, x + 3 - r + t, b + r))
        return x, d.tooth, b
    if d.right:
        w = d.opt(513, 555, 633)
        d.glyph.width = w
        m = d.opt(244, 258, 282)
        top = d.opt(216, 245, 293)
        start = d.opt(31, 29, 26)
        d.path((w + 14, 0), (w - 69, 0),
               (w - 192, 0, m + 79, top - h, m, top - h),
               (m - 56, top - h, start + .76 * s + 66, 74 - .48 * h, start + .76 * s, -.43 * h),
               (start, .42 * h),
               (start + 101, 102 + .54 * h, m - 91, top, m, top),
               (m + 110, top, w - 174, h, w - 69, h), (w + 14, h))
        return m, top, -.43 * h

    w = d.opt(427, 490, 586)
    d.glyph.width = w
    c, l, r = w / 2, d.side, w - d.side
    top = d.opt(428, 462, 515)
    b, y = -10, d.opt(147, 162, 204)
    edge = d.opt(16, 35, 61)
    d.path((c, b), (r - 59, b, r, y - 69, r, y),
           (r, y + 102, c + edge + 74, top - 70, c + edge, top),
           (c - edge, top), (c - edge - 74, top - 70, l, y + 102, l, y),
           (l, y - 69, l + 59, b, c, b))
    d.path((c, b + h), (r - s - 44, b + h, r - s, y - 44, r - s, y),
           (r - s, y + 62, c + 42, top - 1.29 * h - 47, c, top - 1.29 * h),
           (c - 42, top - 1.29 * h - 47, l + s, y + 62, l + s, y),
           (l + s, y - 44, l + s + 44, b + h, c, b + h), counter=True)
    return c, top, b


def _doachashmee(d):
    """Two eyes. They sit beside each other, then turn vertically at word end."""
    h, s = d.h, d.s
    if d.right and not d.left:
        c = d.opt(257, 285, 329)
        r = 2 * c - d.side
        w = d.glyph.width = r + d.opt(96, 107, 126)
        top, b = d.opt(363, 417, 493), -d.opt(224, 245, 282)
        # The lower eye has less space below the writing line.
        bar = d.opt(29, 69, 110)
        l = d.side
        t, u = (top + h) / 2, b / 2
        d.rect(l + 8, 0, w + 14, h)
        d.path((l, h), (l, top - 130, c - 104, top, c + 22, top),
               (r - 62, top, r, t + 84, r, t),
               (r, h + 53, r - 64, 0, c, 0), (l, 0))
        d.path((l + s, h), (l + s + 6, t, c - 52, top - h, c + 14, top - h),
               (r - s - 35, top - h, r - s, t + 27, r - s, t),
               (r - s, h + 28, r - s - 41, h, c, h), counter=True)
        d.path((l + 4, 0), (l + 14, b + 54, c - 109, b, c + 34, b),
               (r - 67, b, r, u - 67, r, u), (r, 14, r - 54, h, c, h), (l + 4, h))
        d.path((l + s, 0), (l + s + 21, b - u, c - 32, b + bar, c + 30, b + bar),
               (r - s - 27, b + bar, r - s, u - 19, r - s, u),
               (r - s, -34, r - s - 31, 0, c, 0), counter=True)
        return c, top, b

    start = -14 if d.left else d.side
    l = start + d.opt(117, 127, 148)
    t = d.opt(437, 466, 528)
    a = l + d.opt(165, 182, 220)
    r = l + d.opt(474, 550, 673)
    w = d.glyph.width = r + (d.opt(81, 92, 118) if d.right else d.side)
    end = r - d.opt(160, 192, 234)
    y = d.opt(142, 169, 201)
    d.path((start, 0), (end, 0), (r - 48, 0, r, y - 67, r, y),
           (r, t - 139, l + 237, t - 32, l - 12, t), (l - 12, t - h),
           (l + 47, t - h - 9),
           (l - 38, t - h - 94, l - 19, h + 73, l + 41, h), (start, h))
    rx = d.opt(123, 99, 73)
    high = t - h - d.opt(32, 42, 51)
    d.oval(a - 9, (h + high) / 2, rx, (high - h) / 2, counter=True)
    edge = a + rx + .76 * s
    d.path((edge - 12, h), (end, h),
           (r - s - 33, h, r - s, h + 18, r - s, y),
           (r - s, y + 56, edge + 97, high - 86, edge - 14, high - d.opt(70, 42, 32)),
           (edge + 25, high - 102, edge + 23, h + 46, edge - 12, h), counter=True)
    if d.right:
        d.rect(end - 7, 0, w + 14, h)
    return (l + r) / 2, t, 0


def _cluster(d, x, y, size, pitch):
    """A triangle pointing down. y is the centre of the pair."""
    radius = size / 2
    for dx in (-pitch / 2, pitch / 2):
        d.oval(x + dx, y, 1.04 * radius, radius)
    d.oval(x, y - .87 * pitch, 1.04 * radius, radius)
    return y - .87 * pitch - radius


class _Urdu(arabic.Drawing):
    """Draw the common Arabic skeleton before setting the Urdu vowel anchors."""

    def anchors(self, x, top, bottom):
        # Reserve space for letter-specific signs before slanting the anchors.
        self.ink = x, top, bottom

    def letter(self, char):
        if char in "کگ":
            self.ink = _keheh(self, char == "گ")
        elif char == "ھ":
            self.ink = _doachashmee(self)
        elif char in "ہۂۃ":
            self.ink = _goal(self)
        elif char in "ےۓ":
            self.ink = _barree(self)
        elif char == "ی":
            # The initial and medial forms retain the two dots.
            arabic._yeh(self, "ي" if self.left else "ى")
        elif char == "چ":
            arabic._jeem(self, "ح")
        elif char == "ڈ":
            arabic._dal(self, "د")
        elif char in "ڑژ":
            arabic._reh(self, "ر")
        elif char == "ں" and not self.left:
            l = self.side + self.s / 2
            r = l + self.opt(478, 501, 526)
            self.bowl(l, r, self.opt(188, 195, 212), self.tooth, -self.depth)
            self.entry(r)
            self.ink = (l + r) / 2, self.tooth, -self.depth
        else:
            arabic._teeth(self, char)

        x, top, bottom = self.ink
        if char in "ٹڈڑ":
            if char == "ٹ" and not self.left:
                top -= 81
            if char == "ڑ":
                x -= 46
            top = _retroflex(self, x, top)
        elif char == "ژ":
            x -= 46
            top = self.dots(x, top, 3)
        elif char == "ۃ":
            top = self.dots(x, top, 2)
        elif char in "ۂۓ":
            top = arabic._hamza(self, x, top + 52)
        elif char == "چ" and not self.left:
            # Set all three dots inside the aperture of the long form.
            _cluster(self, x + (self.opt(20, 36, 56) if not self.right else self.opt(14, 8, -25)), self.opt(62, 62, 59),
                     self.opt(49, 73, 88), self.opt(92, 105, 111))
        elif char in "پچ":
            # At display weights the normal three dots would descend past
            # the descender. Tighten their pitch while retaining white space.
            bottom = _cluster(self, x, -self.opt(101, 105, 103),
                              self.opt(58, 94, 118), self.opt(120, 132, 145))
        elif char == "ٽ":
            size, pitch = self.opt(58, 99, 116), self.opt(120, 139, 164)
            top += 52 + .87 * pitch + size
            _cluster(self, x, top - size / 2, size, pitch)
        elif char in "ٺٻ":
            size = self.opt(57, 91, 109)
            pitch = self.opt(113, 128, 136)
            sign = 1 if char == "ٺ" else -1
            y = (top if sign > 0 else bottom) + sign * (45 + size / 2)
            for cy in (y, y + sign * pitch):
                self.oval(x, cy, size * .52, size / 2)
            if sign > 0:
                top = y + pitch + size / 2
            else:
                bottom = y - pitch - size / 2
        elif char == "ټ":
            radius, stroke = self.opt(71, 87, 98), self.opt(23, 44, 58)
            y = -radius + 5
            self.oval(x, y, radius, radius)
            self.oval(x, y, radius - stroke, radius - stroke, counter=True)
            bottom = y - radius
        super().anchors(x, top, bottom)


def _vowels(font, weight, italic):
    # Subscript alef, inverted damma and mark noon ghunna.
    for cp in (0x0656, 0x0657, 0x0658):
        d = arabic.Drawing(font, weight, italic, f"uni{cp:04X}", cp)
        d.categories[d.glyph.name] = "mark"
        d.glyph.width = 0
        s = d.opt(23, 45, 65)
        if cp == 0x0656:
            height = d.opt(166, 191, 214)
            d.rect(-s / 2, -height, s / 2, 0)
            d.anchor("_arabBottom", 0, 0)
            d.anchor("arabBottom", 0, -height - 32)
            continue
        if cp == 0x0657:
            r = d.opt(67, 82, 99)
            height = d.opt(198, 224, 259)
            c = d.opt(-38, -42, -49)
            d.oval(c, r, r, r)
            d.oval(c, r, r - s, r - s, counter=True)
            d.path((c - r, r), (c - r, height - 34, 9, height - 5, r + 39, height),
                   (r + 39, height - s), (22, height - s - 5, c - r + s, r + 42, c - r + s, r))
        else:
            r = d.opt(94, 114, 139)
            height = d.opt(135, 157, 183)
            d.path((-r, height), (-r, r), (-r, .39 * r, -.61 * r, 0, 0, 0),
                   (.61 * r, 0, r, .39 * r, r, r), (r, height), (r - s, height),
                   (r - s, r), (r - s, s + 17, 42, s, 0, s),
                   (-42, s, s - r, s + 17, s - r, r), (s - r, height))
        d.anchor("_arabTop", 0, 0)
        d.anchor("arabTop", 0, height + 32)

    # Give unattached vowels a useful fallback position in renderers that
    # omit mark attachment. Clear a deep bowl below or an alef above. Move
    # both anchors with the outline so mark and mkmk still place it exactly.
    for cp in (*range(0x064B, 0x0659), 0x0670):
        below = cp in (0x064D, 0x0650, 0x0655, 0x0656)
        y = -d.depth - 58 if below else 730 + 58
        font[f"uni{cp:04X}"].move((round(y * d.skew), y))


def _signs(font, weight, italic):
    """The four Urdu number, date and annotation signs in the CLDR auxiliaries."""
    for cp in range(0x0600, 0x0604):
        d = arabic.Drawing(font, weight, italic, f"uni{cp:04X}", cp)
        w = d.glyph.width = 780
        s, h = d.opt(29, 66, 103), d.opt(27, 58, 91)
        l, r = d.side, w - d.side
        if cp == 0x0600:
            d.rect(l, 0, r, h)
            d.path((r - 125, 0), (r - 232, 0, r - 281, 78, r - 281, 155),
                   (r - 281, 264, r - 203, 325, r - 107, 325),
                   (r - 56, 325, r - 29, 316, r, 305), (r, 305 - h),
                   (r - 28, 316 - h, r - 54, 325 - h, r - 105, 325 - h),
                   (r - 188, 325 - h, r - 281 + s, 206, r - 281 + s, 155),
                   (r - 281 + s, 86, r - 188, h, r - 125, h))
        elif cp == 0x0601:
            d.rect(l + 327, 0, r, h)
            d.rect(l + 324, 0, l + 324 + s, 192)
            d.path((l, 0), (l + 115, 131, l + 148, 193, l + 217, 193),
                   (l + 302, 193, l + 264, h, l + 365, h), (l + 365, 0),
                   (l + 229, 0, l + 262, 193 - h, l + 217, 193 - h),
                   (l + 182, 193 - h, l + 126, 41, l + .7 * s, -h * .8))
        elif cp == 0x0602:
            d.rect(l + 145, 0, r, h)
            d.oval(l + 147, 151, 147, 151)
            d.oval(l + 147, 151, 147 - s, 151 - h, counter=True)
        else:
            x = r - 305
            d.rect(l, 0, r - 136, h)
            d.rect(x - 68, 0, x - 68 + s, 185)
            d.path((x, h), (x + 54, 209, r - 211, 302, r - 124, 302),
                   (r - 52, 302, r, 243, r, 143), (r, 55, r - 45, 0, r - 136, 0), (x, 0))
            d.path((x + s, h), (x + s + 39, 152, r - 166, 302 - h, r - 124, 302 - h),
                   (r - s, 302 - h, r - s, 186, r - s, 143),
                   (r - s, h + 24, r - s - 6, h, r - 136, h), counter=True)


def _space_figures(font):
    """Move slanted digits inside their advances, retaining the tabular grid."""
    for cp in (*range(0x0660, 0x066A), *range(0x06F0, 0x06FA)):
        for suffix in ("", ".tnum"):
            glyph = font[f"uni{cp:04X}" + suffix]
            if glyph.components:
                # Shared Eastern figures reference the adjusted Arabic digit.
                glyph.width = font[glyph.components[0].baseGlyph].width
                continue
            lo, _, hi, _ = glyph.getBounds()
            if min(lo, glyph.width - hi) >= 20:
                continue
            if not suffix:
                glyph.width = max(glyph.width, round(hi - lo) + 40)
            glyph.move((round((glyph.width - lo - hi) / 2), 0))


def _stacked_vowels(font, weight, italic):
    """Place the outer marks of tall and deep stacks at their own heights.

    Android can measure the first and last lines from unpositioned outline
    bounds. Move the attachment anchors with each mark, so GPOS still puts
    it in the same place on the page. Keep the usual standalone forms.
    """
    from metadata import URDU_ASCENT, URDU_DESCENT

    for base, alternate, edge in (("uni064F", "uni064F.stack", URDU_ASCENT),
                                  ("uni064D", "uni064D.deep", -URDU_DESCENT)):
        glyph = font.newGlyph(alternate)
        glyph.copyDataFromGlyph(font[base])
        glyph.unicodes = []
        font.lib["public.openTypeCategories"][alternate] = "mark"
        box = glyph.getBounds(font)
        glyph.move((0, edge - round(box.yMax if edge > 0 else box.yMin)))

    # Clear the raised tips of Arabic heh and kaf without moving the
    # madda toward neighbouring vowels on other letters.
    madda = font.newGlyph("uni0653.high")
    madda.copyDataFromGlyph(font["uni0653"])
    madda.unicodes = []
    font.lib["public.openTypeCategories"][madda.name] = "mark"
    attach = next(a for a in madda.anchors if a.name == "_arabTop")
    attach.y -= 40

    # A joined feh or qaf can carry a dot, shadda, fatha and superscript
    # alef above the 335-unit rise. Keep the two outer marks legible at
    # heavy weights without lowering the dot or changing the line metrics.
    for code in (0x064E, 0x0670):
        d = arabic.Drawing(font, weight, italic, f"uni{code:04X}.high")
        d.categories[d.glyph.name] = "mark"
        d.glyph.width = 0
        if code == 0x064E:
            half = d.opt(99, 112, 127)
            rise, stroke = d.opt(54, 60, 40), d.opt(23, 49, 73)
            d.path((-half, 0), (half, rise), (half, rise + stroke), (-half, stroke))
            height = rise + stroke
        else:
            half, height = d.opt(12, 25, 37), d.opt(166, 177, 150)
            d.rect(-half, 0, half, height)
        d.anchor("_arabTop", 0, d.opt(0, 0, 8))
        d.anchor("arabTop", 0, height + 32)
        d.glyph.move((round(788 * d.skew), 788))

    font.features.text += """
feature ccmp {
    script arab;
    language dflt;
    lookup UrduStackedVowels {
        lookupflag 0;
        sub uni0651 uni064F' by uni064F.stack;
        sub uni067E uni064D' by uni064D.deep;
        sub [uni0647 uni0643] uni0653' by uni0653.high;
        sub [uni0641 uni0642] uni0651 uni064E' uni0670 by uni064E.high;
        sub uni064E.high uni0670' by uni0670.high;
    } UrduStackedVowels;
    language URD;
    language ARA;
} ccmp;
"""


def extend(masters, italic, *, default_urdu=False):
    for weight, font in masters.items():
        before = set(font.keys())
        rules = {form: [] for form in ("init", "medi", "fina")}
        for char in "ٹٺٻټٽپچڈڑژکگںھہۂۃیےۓ":
            cp = ord(char)
            name = f"uni{cp:04X}"
            _Urdu(font, weight, italic, name, cp).letter(char)
            for form in rules:
                if char in "ڈڑژۃےۓ" and form != "fina":
                    continue
                alt = f"{name}.{form}"
                _Urdu(font, weight, italic, alt, form=form).letter(char)
                rules[form].append(f"sub {name} by {alt};")

        _vowels(font, weight, italic)
        _signs(font, weight, italic)
        urdu_numbers.extend(font, weight, italic)
        for cp in (0x061C, 0x200C, 0x200D, 0x200E, 0x200F):
            if f"uni{cp:04X}" not in font:
                glyph = font.newGlyph(f"uni{cp:04X}")
                glyph.unicodes = [cp]
                glyph.width = 0
        # Select the same joining forms first in both languages. Explicit
        # Arabic keeps these outlines even in the Urdu-first compact build.
        fea = font.features.text
        default = "languagesystem arab dflt;"
        if default not in fea:
            raise ValueError("Urdu requires Sora's Arabic script extension")
        fea = fea.replace(default, default + "\nlanguagesystem arab ARA;\nlanguagesystem arab URD;", 1)
        for tag in (*rules, "rlig"):
            # Bengali also defines init and rlig. Only the Arabic blocks
            # should inherit Urdu joining forms and the ARA / URD records.
            start = fea.index(f"feature {tag} {{\nscript arab;")
            end = fea.index("} " + tag + ";", start)
            fea = fea[:end] + "\n".join(rules.get(tag, [])) + "\nlanguage ARA;\nlanguage URD;\n" + fea[end:]
        font.features.text = fea
        nastaliq.extend(font, weight, italic, default_urdu)
        if default_urdu:
            _stacked_vowels(font, weight, italic)
            _space_figures(font)
            # Keep italic punctuation inside the advance at line endings.
            for char in "ء،؛؟۔٫٬؍":
                glyph = font[f"uni{ord(char):04X}"]
                lo, _, hi, _ = glyph.getBounds()
                left = max(0, 25 - int(lo))
                glyph.move((left, 0))
                glyph.width += left + max(0, int(hi) + 25 - glyph.width)
        font.glyphOrder = font.glyphOrder + sorted(set(font.keys()) - before)
    if default_urdu:
        nastaliq.space_vowels(masters)
