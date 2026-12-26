"""Hangul drawings on Sora's 1000-unit grid.

A block uses two or three independently weighted drawings. A leading ㄱ
turns down to the left beside ㅏ, but has a square corner over ㅗ or below
a vowel. Dense rows need different stroke widths from tall, open forms.
"""

from math import hypot

from fontTools.misc.bezierTools import splitQuadratic
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple


INITIALS = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
VOWELS = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
FINALS = "ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"
PAIRS = dict(zip("ㄲㄳㄵㄶㄸㄺㄻㄼㄽㄾㄿㅀㅃㅄㅆㅉ",
                 ("ㄱㄱ", "ㄱㅅ", "ㄴㅈ", "ㄴㅎ", "ㄷㄷ", "ㄹㄱ", "ㄹㅁ", "ㄹㅂ",
                  "ㄹㅅ", "ㄹㅌ", "ㄹㅍ", "ㄹㅎ", "ㅂㅂ", "ㅂㅅ", "ㅅㅅ", "ㅈㅈ"), strict=True))
COMPOUNDS = dict(zip("ㅘㅙㅚㅝㅞㅟㅢ", ("ㅗㅏ", "ㅗㅐ", "ㅗㅣ", "ㅜㅓ", "ㅜㅔ", "ㅜㅣ", "ㅡㅣ"),
                     strict=True))
HORIZONTAL = "ㅗㅛㅜㅠㅡ"
BRACKETS = "〈〉《》「」『』"
# Right edge of the initial and x of the first vertical.
SIDE = {
    "ㅏ": (560, 730), "ㅑ": (560, 730), "ㅐ": (494, 631), "ㅒ": (494, 631),
    "ㅓ": (527, 865), "ㅕ": (527, 865), "ㅔ": (417, 658), "ㅖ": (417, 658),
    "ㅣ": (612, 848),
}


def vowel_parts(vowel):
    """Return the horizontal and vertical parts in reading order."""
    if vowel in COMPOUNDS:
        return COMPOUNDS[vowel]
    return (None, vowel) if vowel in SIDE else (vowel, None)


def positions(vowel):
    """Group vowels that leave the same room for an initial or a final."""
    _, side = vowel_parts(vowel)
    # The second arm of a y-vowel fits in the same space as the first.
    initial = {"ㅑ": "ㅏ", "ㅒ": "ㅐ", "ㅕ": "ㅓ", "ㅖ": "ㅔ", "ㅛ": "ㅗ", "ㅠ": "ㅜ"}.get(vowel, vowel)
    # A right-facing arm pulls the bottom row left.
    center = 472 if side in ("ㅏ", "ㅑ") else 516 if side else 500
    return initial, center


def bowl_model(glyph_set, skew):
    """Fit the outside and counter of the actual Sora o independently.

    Remove the lean before fitting so a wide final ㅇ has the same italic
    angle as a narrow initial. Retain the short flat sides of the original.
    """
    pen = TTGlyphPen(glyph_set)
    glyph_set["o"].draw(pen)
    if len(pen.endPts) != 2:
        raise ValueError("Expected the two contours of Sora o")
    contours = []
    start = 0
    for end in pen.endPts:
        points = [(x - skew * y, y) for x, y in pen.points[start:end + 1]]
        xs, ys = zip(*points)
        l, b, r, t = min(xs), min(ys), max(xs), max(ys)
        unit = [((x - l) / (r - l), (y - b) / (t - b)) for x, y in points]
        contours.append((unit, pen.types[start:end + 1]))
        start = end + 1
    return contours


class Drawing:
    def __init__(self, weight, bowl):
        self.index = (100, 400, 800).index(weight)
        self.s = self.opt(31, 86, 148)
        self.h = self.opt(29, 75, 124)
        self.bowl = bowl
        self.pen = TTGlyphPen(None)

    def opt(self, thin, regular, heavy):
        return (thin, regular, heavy)[self.index]

    def glyph(self, skew):
        if skew:
            self.pen.points = [(x + skew * (y - 365), y) for x, y in self.pen.points]
        result = self.pen.glyph()
        if result.numberOfContours > 1:
            result.flags[0] |= flagOverlapSimple
        return result

    def path(self, start, *steps):
        self.pen.moveTo(start)
        for step in steps:
            if len(step) == 2:
                self.pen.lineTo(step)
            else:
                self.pen.qCurveTo(step[:2], step[2:])
        self.pen.closePath()

    def rect(self, l, b, r, t):
        self.path((l, b), (l, t), (r, t), (r, b))

    def ring(self, l, b, r, t, s, h):
        s = min(s, .32 * (r - l))
        for i, (points, flags) in enumerate(self.bowl):
            x, y = l + i * s, b + i * h
            w, height = r - l - 2 * i * s, t - b - 2 * i * h
            self.pen.points.extend((x + u * w, y + v * height) for u, v in points)
            self.pen.types.extend(flags)
            self.pen.endPts.append(len(self.pen.points) - 1)

    def branches(self, l, b, r, t, s, h):
        """A short, flat crown opening out to the two cut terminals of ㅅ."""
        c, height = (l + r) / 2, t - b
        # Offset a quadratic spine along its normal. Direct interpolation
        # of the fork would pinch the diagonals of Thin and clog ExtraBold.
        start = t - .07 * height
        s = min(s, .33 * (r - l))
        h = min(h, .43 * height)
        v = .31 * height
        slope = v / (r - c)
        cut = (h + (s - h) * slope ** 2 / (1 + slope ** 2)) / hypot(1, slope)
        u = r - c - .5 * slope * cut
        y = b + cut / 2

        def inside(q):
            p = 1 - q
            dy = p * (start - y - v) + q * v
            dx = q * u
            length = hypot(dx, dy)
            offset = .5 * (h + (s - h) * (dy / length) ** 2) / length
            return complex(q * q * u - dy * offset, y + p * p * (start - y) + 2 * p * q * v - dx * offset)

        # Walk back from the cut terminal just to the center of the fork.
        lo, hi = 0, 1
        for _ in range(16):
            q = (lo + hi) / 2
            if inside(q).real < 0:
                lo = q
            else:
                hi = q
        samples = [inside(hi + (1 - hi) * i / 6) for i in range(7)]
        # Give the outside a true vertical tangent, including the very
        # flat ㅊ under a vowel where a parallel curve would fold back.
        a = s / 2
        ctrl = b + cut + v * (r - c - a) / u
        self.path((c - a, t), (c + a, t), (c + a, start),
                  (c + a, ctrl, r, b + cut), (c + samples[-1].real, b),
                  *self._fork(samples, c), (l, b + cut), (c - a, ctrl, c - a, start))

    @staticmethod
    def _fork(samples, center):
        for direction in (1, -1):
            points = samples[::-1] if direction == 1 else samples
            for i in range(0, len(points) - 1, 2):
                x, mid, end = points[i:i + 3]
                ctrl = 2 * mid - .5 * (x + end)
                yield center + direction * ctrl.real, ctrl.imag, center + direction * end.real, end.imag

    def consonant(self, ch, l, b, r, t, *, sweep=False, paired=False):
        if ch in PAIRS:
            left, right = PAIRS[ch]
            gap = min((r - l) * .13, self.opt(70, 55, 42))
            self.consonant(left, l, b, (l + r - gap) / 2, t, sweep=sweep, paired=True)
            self.consonant(right, (l + r + gap) / 2, b, r, t, sweep=sweep, paired=True)
            return

        w, height = r - l, t - b
        c, m = (l + r) / 2, (b + t) / 2
        # Preserve an aperture even for a doubled ㅂ next to a two-stem vowel.
        s = min(self.s * (.90 if paired else 1), w * (.35 if ch in "ㅁㅂ" else .45))
        h = min(self.h * (.93 if paired else 1), height * .343)
        if ch in "ㄹㅌㅋ":
            h = min(h, height * .244)
        if ch in "ㄱㅋ":
            if sweep:
                # Keep the corner crisp, then accelerate into the downstroke.
                v = height * .30
                dx, dy = h * v / hypot(w, v), h * w / hypot(w, v)
                inside = [(r - s, b + v + .74 * dy, r - s, t - h)]
                if ch == "ㅋ":
                    # Cut into the sweep itself so the arm meets it cleanly
                    # at every weight, even in the short form above a final.
                    low, high = m - .24 * h, m + .76 * h
                    curve = (l, b + dy), (r - s, b + v + .74 * dy), (r - s, t - h)
                    first, _ = splitQuadratic(*curve, low, True)
                    _, last = splitQuadratic(*curve, high, True)
                    inside = [(*first[1], *first[2]), (l, low), (l, high), last[0], (*last[1], *last[2])]
                self.path((l, t - h), (l, t), (r, t),
                          (r, b + v, l + dx, b), (l, b + dy), *inside)
            else:
                self.path((l, t - h), (l, t), (r, t), (r, b), (r - s, b), (r - s, t - h))
                if ch == "ㅋ":
                    self.rect(l, m - h / 2, r - s / 2, m + h / 2)
        elif ch == "ㄴ":
            self.path((l, b), (l, t), (l + s, t), (l + s, b + h), (r, b + h), (r, b))
        elif ch in "ㄷㅌ":
            self.path((l, b), (l, t), (r, t), (r, t - h), (l + s, t - h),
                      (l + s, b + h), (r, b + h), (r, b))
            if ch == "ㅌ":
                self.rect(l + s / 2, m - h / 2, r - w * .05, m + h / 2)
        elif ch == "ㄹ":
            self.path((l, t - h), (l, t), (r, t), (r, m - h / 2), (l + s, m - h / 2),
                      (l + s, b + h), (r + .03 * w, b + h), (r + .03 * w, b),
                      (l, b), (l, m + h / 2), (r - s, m + h / 2), (r - s, t - h))
        elif ch in "ㅁㅂ":
            y = t if ch == "ㅁ" else t - .34 * height
            h = min(h, (y - b) * .355)
            self.rect(l, b, l + s, t)
            self.rect(r - s, b, r, t)
            self.rect(l + s / 2, y - h, r - s / 2, y)
            self.rect(l + s / 2, b, r - s / 2, b + h)
        elif ch == "ㅍ":
            inset = .13 * w
            s = min(s, .26 * w)
            self.rect(l, t - h, r, t)
            self.rect(l, b, r, b + h)
            for x in (l + inset, r - inset - s):
                self.rect(x, b + h / 2, x + s, t - h / 2)
        elif ch == "ㅇ":
            self.ring(l, b, r, t, s, h)
        elif ch in "ㅅㅈㅊㅎ":
            if ch in "ㅊㅎ":
                # A short square-ended cap, with clear air above the long bar.
                h = min(h, height * (.165 if ch == "ㅎ" else .193))
                self.rect(c - w * .228, t - h, c + w * .228, t)
                t -= h + min(63, height * self.opt(.125, .105, .093))
            if ch != "ㅅ":
                inset = .05 * w if ch != "ㅎ" else 0
                h = min(h, (t - b) * .31)
                self.rect(l + inset, t - h, r - inset, t)
                t -= h
            if ch == "ㅎ":
                t -= min(55, height * self.opt(.104, .078, .064))
                self.ring(l + w * .085, b, r - w * .085, t, s, min(self.h, (t - b) * .337))
            else:
                self.branches(l, b, r, t + (0 if ch == "ㅅ" else h * .25), s, h)
        else:
            raise ValueError(f"Unknown Hangul consonant {ch}")

    def initial(self, ch, vowel, closed):
        expand = self.opt(-14, 0, 16)
        if vowel in SIDE:
            right = SIDE[vowel][0]
            left = 89 if vowel != "ㅣ" else 113
            bottom, top = (315, 753) if closed else (99, 690)
            if ch in "ㅇㅅㅈㅊㅎ":
                left -= 16
                right += 12
                bottom -= 12
            if ch in "ㅊㅎ":
                top += 49 if closed else 73
            if ch in PAIRS:
                left -= 25
                right += 12
                if not closed:
                    bottom += 28
            self.consonant(ch, left - expand, bottom - expand, right + expand, top + expand,
                           sweep=True)
        else:
            row, side = vowel_parts(vowel)
            if side:
                left, right = 96, SIDE[side][0] - 15
            else:
                left, right = 171, 829
            if ch in PAIRS or ch in "ㅅㅈㅊㅎ":
                left -= 26
                right += 26
            if ch == "ㅇ" and not side:
                left += 30
                right -= 30
            if row == "ㅡ":
                bottom = 464 if closed else 257
            elif row in "ㅗㅛ":
                bottom = 506 if closed else 339
            else:
                bottom = 511 if closed else 375
            top = 783 if closed else 740
            if ch in "ㅊㅎ":
                top += 34 if closed else 55
            self.consonant(ch, left - expand, bottom - expand / 2, right + expand, top + expand)

    def medial(self, vowel, closed):
        row, side = vowel_parts(vowel)
        s, h = self.s, self.h
        if side:
            edge, x = SIDE[side]
            b, t = (279, 798) if closed else (-59, 792)
            y = (545 if closed else 393) + (19 if row else 0)
            if side in "ㅐㅒㅔㅖ":
                s *= .92
                self.rect(870 - s / 2, b - 10, 870 + s / 2, t + 10)
                b += 16
                t -= 13
            self.rect(x - s / 2, b, x + s / 2, t)
            if side != "ㅣ":
                if side in "ㅏㅑ":
                    l, r = x, 946
                elif side in "ㅐㅒ":
                    l, r = x, 870
                else:
                    l, r = edge + (68 if side in "ㅔㅖ" else 100), x
                if side in "ㅑㅒㅕㅖ":
                    offset = 93 if closed else 126
                    h *= .93
                    for mid in (y - offset, y + offset):
                        self.rect(l, mid - h / 2, r, mid + h / 2)
                else:
                    self.rect(l, y - h / 2, r, y + h / 2)
        if row:
            l, r = (55, SIDE[side][0] + 33) if side else (63, 937)
            c = (l + r) / 2
            if row in "ㅗㅛ":
                y, end = (312, 457) if closed else (99, 275)
            elif row in "ㅜㅠ":
                y, end = (402, 263) if closed else (241, -54)
            else:
                y = 322 if closed else 69
            if closed:
                h = min(h, 104)
            self.rect(l, y - h / 2, r, y + h / 2)
            if row != "ㅡ":
                centres = (c - 148, c + 148) if row in "ㅛㅠ" else (c,)
                for x in centres:
                    self.rect(x - s / 2, min(y, end), x + s / 2, max(y, end))

    def final(self, ch, center):
        # Compound finals need more of the em, especially ㄹ beside ㅁ, ㅂ, ㅍ or ㅎ.
        span = 354 if ch in PAIRS or ch in "ㅅㅈㅊㅎ" else 316
        span += self.opt(-14, 0, 18)
        b, t = -66, 207
        if ch in "ㅇㅅㅆㅈㅊㅎ":
            b -= 12
        if ch in "ㄱㄲㄴㅋ":
            t -= 17
        if ch in "ㄹㄺㄻㄼㄽㄾㄿㅀㅌ":
            b -= 13
        if center != 500:
            t += 16
        self.consonant(ch, center - span, b, center + span, t)

    def standalone(self, ch):
        if ch in HORIZONTAL:
            y = {"ㅗ": 195, "ㅛ": 195, "ㅜ": 535, "ㅠ": 535, "ㅡ": 365}[ch]
            self.rect(99, y - self.h / 2, 901, y + self.h / 2)
            if ch != "ㅡ":
                for x in ((355, 645) if ch in "ㅛㅠ" else (500,)):
                    self.rect(x - self.s / 2, min(y, 730 - y), x + self.s / 2, max(y, 730 - y))
        elif ch in VOWELS:
            self.medial(ch, False)
            xs, ys = zip(*self.pen.points)
            dx, dy = 500 - (min(xs) + max(xs)) / 2, 365 - (min(ys) + max(ys)) / 2
            self.pen.points = [(x + dx, y + dy) for x, y in self.pen.points]
        else:
            radius = 374 if ch in PAIRS else 293
            height = 353 if ch in "ㅎㅊ" else 282
            self.consonant(ch, 500 - radius, 365 - height, 500 + radius, 365 + height)

    def bracket(self, ch):
        """Half-em angle and corner brackets for titles in running text."""
        if ch in "〈〉《》":
            double = ch in "《》"
            s = self.opt(25, 59, 90) if double else self.s
            run = 140 if double else 184
            for center in ((181, 319) if double else (250,)):
                x = center - (run + s) / 2
                self.path((x, 346), (x, 384), (x + run, 780), (x + run + s, 780),
                          (x + s, 365), (x + run + s, -50), (x + run, -50))
        elif ch in "「」":
            self.path((112, 303), (112, 781), (424, 781), (424, 781 - self.h),
                      (112 + self.s, 781 - self.h), (112 + self.s, 303))
        else:
            s = self.opt(24, 51, 74)
            self.path((82, 291), (82, 781), (454, 781), (454, 580), (283, 580), (283, 291))
            self.path((82 + s, 291 + s), (283 - s, 291 + s), (283 - s, 580 + s),
                      (454 - s, 580 + s), (454 - s, 781 - s), (82 + s, 781 - s))
        if ch in "〉》」』":
            self.pen.points = [(500 - x, 730 - y) for x, y in self.pen.points]
