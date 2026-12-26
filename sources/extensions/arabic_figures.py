"""Arabic-Indic figures and punctuation on Sora's 1000-unit grid."""

from math import cos, sin, tau

from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.roundingPen import RoundingPen
from fontTools.pens.transformPen import TransformPen

from .finance import _Sign


def _dot(d, x, y, r):
    # The broad shoulders and slightly flattened sides of Sora's i dot.
    a, b, h = r * .67, r * .56, r * .95
    d.path((x, y - h),
           (x + a, y - h, x + r, y - b, x + r, y),
           (x + r, y + b, x + a, y + h, x, y + h),
           (x - a, y + h, x - r, y + b, x - r, y),
           (x - r, y - b, x - a, y - h, x, y - h))


def _zero(d):
    _dot(d, d.width(308, 344, 396) / 2, 320, d.opt(58, 92, 134))


def _one(d):
    c = d.width(324, 356, 400) / 2
    t = d.opt(32, 96, 182) / 2
    d.path((c + 42 - t, 0), (c + 42 + t, 0),
           (c + 28 + t, 274, c + 2 + t, 531, c - 42 + t, 730),
           (c - 42 - t, 730), (c + 2 - t, 531, c + 28 - t, 274, c + 42 - t, 0))


def _teeth(d, double):
    # Two and three share a descending stem. Give three shallower bowls
    # and thinner internal strokes so both openings survive in the bold.
    if double:
        w = d.width(662, 694, 742)
        t, h = d.opt(31, 88, 134), d.opt(29, 79, 126)
        bottom = 430
    else:
        w = d.width(560, 594, 628)
        t, h = d.opt(32, 95, 168), d.opt(30, 84, 144)
        bottom = 406
    side = d.opt(58, 44, 28)
    left, right = side, w - side
    mid = (left + right) / 2
    foot = left + d.opt(124, 110, 88)
    join = bottom + d.opt(56, 57, 44)
    pinch = bottom + d.opt(116, 82, 54)

    def inset(a, b):
        # Follow the top edge of one bowl, from right to left.
        y = bottom + h
        c = (a + b) / 2
        return [(b - 1, y + 51, c + .32 * (b - a), y, c, y),
                (c - .32 * (b - a), y, a + 13, y + 54, a, 730)]

    outer, inner = [], []
    if double:
        c = (left + t + 42 + mid) / 2 - 14
        outer += [(left + t + 58, bottom + 13, c - 24, bottom, c, bottom),
                  (c + 50, bottom, mid - 21, bottom + 29, mid, pinch)]
        inner += inset(mid + t / 2, right - t) + [(mid - t / 2, 730)]
        inner += inset(left + t, mid - t / 2)
        c = (mid + right) / 2
        outer += [(mid + 21, bottom + 29, c - 50, bottom, c, bottom)]
    else:
        inner += inset(left + t, right - t)
        c = mid + 16
        outer += [(left + t + 74, bottom + 19, c - 65, bottom, c, bottom)]
    outer += [(c + .69 * (right - c), bottom, right, bottom + 76, right, 730)]
    d.path((foot, 0), (foot + t, 0),
           (foot + t - 15, 197, left + t + 68, 342, left + t + 42, join),
           *outer, (right - t, 730), *inner, (left, 730),
           (left + 54, 503, foot - 20, 267, foot, 0))


def _four(d):
    w = d.width(530, 570, 618)
    c = w / 2
    r = c + d.opt(196, 232, 278)
    l = c - d.opt(192, 230, 274)
    t, h = d.opt(32, 96, 168), d.opt(30, 84, 143)
    top = r - 66
    m = 376
    center = c + 26
    base = d.opt(-15, -18, -20)
    d.path((r, 39), (r, 39 + h),
           (r - 59, 4 + h, center + 52, base + h, center, base + h),
           (center - 132 + t * .58, base + h, l + t, 55 + h * .65, l + t, 163 + h * .23),
           (l + t, 252 + h * .1, c - 30, m - h / 2 - 34, top, m - h / 2),
           (top, m + h / 2),
           (c - 28 + t * .52, m + h / 2 + 10, l + t + 8, 430 + h * .38, l + t + 8, 525),
           (l + t + 8, 608 - h * .35, c - 56 + t * .52, 667 - h * .88, top + 14, 740 - h),
           (top + 14, 740),
           (c - 56, 667, l + 8, 608, l + 8, 525),
           (l + 8, 443, l + 57, 396, c - 57, m - 2),
           (l + 58, 314, l, 254, l, 163),
           (l, 55, center - 132, base, center, base),
           (center + 52, base, r - 59, 4, r, 39))


def _five(d):
    # Lower, fuller bowl than Latin zero, narrowing towards the crown.
    c = d.width(608, 642, 676) / 2
    radius = d.opt(225, 261, 302)
    t, h = d.opt(32, 96, 172), d.opt(30, 84, 148)
    top, base = d.opt(623, 643, 668), d.opt(-16, -18, -22)
    y = 244

    # Negative radius winds the counter in the opposite direction.
    for r, high, low in ((radius, top, base), (t - radius, top - h, base + h)):
        shoulder = y + .53 * (high - y)
        d.path((c, low),
               (c + .59 * r, low, c + r, low + 83, c + r, y),
               (c + r, shoulder, c + .58 * r, high, c, high),
               (c - .58 * r, high, c - r, shoulder, c - r, y),
               (c - r, low + 83, c - .59 * r, low, c, low))


def _six(d):
    c = d.width(542, 586, 636) / 2
    t, h = d.opt(32, 96, 180), d.opt(30, 84, 150)
    r = c + d.opt(188, 222, 271)
    l = c - d.opt(192, 230, 282)
    d.path((r - t, 0), (r, 0), (r - 68, 730), (l, 730),
           (l, 730 - h), (r - 68 - t + h * 68 / 730, 730 - h))


def _chevron(d, inverted):
    # Retain the flat vertex and level ends of the Latin V.
    c = d.width(626, 662, 718) / 2
    r = c - d.opt(42, 30, 21)
    t = d.opt(34, 100, 184)
    flat, h = d.opt(36, 74, 132), d.opt(30, 86, 150)
    path = [(c - flat, 0), (c + flat, 0), (c + r, 730),
            (c + r - t, 730), (c + 13, h), (c - 13, h),
            (c - r + t, 730), (c - r, 730)]
    if inverted:
        path = [(x, 730 - y) for x, y in reversed(path)]
    d.path(*path)


def _nine(d):
    c = d.width(600, 640, 686) / 2
    t, h = d.opt(32, 94, 164), d.opt(30, 84, 144)
    top = d.opt(744, 748, 752)
    bottom = d.opt(334, 306, 264)
    x = c - 46
    l = c - d.opt(222, 254, 302)
    r = c + d.opt(220, 253, 298)
    d.path((r - t, 0), (r, 0), (r - 38, 432),
           (r - 56, 636, x + 135, top, x, top),
           (x - 118, top, l, 646, l, 513),
           (l, 402, l + 68, bottom, x, bottom),
           (x + 55, bottom, r - t - 70, bottom + 19, r - t - 30, bottom + 64))
    end = r - t - 38 - h * .14
    d.path((end, 432 + h * .43),
           (end - 29, bottom + h + 23, x + 49, bottom + h, x, bottom + h),
           (x - 118 + t * .45, bottom + h, l + t, 402 + h * .46, l + t, 513),
           (l + t, 646 - h * .52, x - 118 + t * .52, top - h, x, top - h),
           (x + 135 - t * .6, top - h, r - 56 - t, 636 - h * .45, end, 432 + h * .43))


def _question(d):
    # Mirror the actual question mark in upright coordinates. Undo the
    # italic slant before reflecting, then put it back about mid-cap.
    g = d.font["question"]
    d.glyph.width = g.width
    pen = ReverseContourPen(RoundingPen(d.glyph.getPen()))
    g.draw(TransformPen(pen, (-1, 0, 2 * d.skew, 1, g.width - 730 * d.skew, 0)))


def _percent(d):
    c = d.width(636, 708, 804) / 2
    t = d.opt(30, 78, 142) / 2
    radius = d.opt(42, 74, 114)
    dx = d.opt(184, 206, 244)
    _dot(d, c - dx, 578, radius)
    _dot(d, c + dx, 152, radius)
    d.path((c - 215 - t, 0), (c - 215 + t, 0),
           (c + 215 + t, 730), (c + 215 - t, 730))


def _punctuation(d, cp):
    c = d.width(250, 280, 316) / 2
    t, h = d.opt(32, 84, 142), d.opt(206, 244, 282)
    if cp == 0x066B:  # Decimal comma bends underneath the baseline.
        d.path((c - 64 - t / 2, -152), (c - 64 + t / 2, -152),
               (c + 17 + t / 2, -42, c + 34 + t / 2, 52, c + 34 + t / 2, 130),
               (c + 34 - t / 2, 130),
               (c + 34 - t / 2, 54, c + 14 - t / 2, -42, c - 64 - t / 2, -152))
        return
    if cp == 0x061B:
        size = d.opt(52, 116, 178)
        d.rule(c - size / 2, 0, c + size / 2, size)
        y = d.opt(298, 270, 256)
    else:
        y = -155 if cp == 0x066C else 0
    d.path((c - 40 - t / 2, y), (c - 40 + t / 2, y),
           (c + 40 + t / 2, y + h), (c + 40 - t / 2, y + h))


def _star(d):
    # Five flared rays around an open centre, like the Sora asterisk.
    c = d.width(568, 588, 618) / 2
    tip, root = d.opt(20, 48, 76), d.opt(15, 30, 45)
    for i in range(5):
        theta = tau * i / 5
        co, si = cos(theta), sin(theta)
        d.path(*((c + x * co - y * si, 328 + x * si + y * co)
                 for x, y in ((-root, 72), (root, 72), (tip, 252), (-tip, 252))))


_DIGITS = (_zero, _one, lambda d: _teeth(d, False), lambda d: _teeth(d, True),
           _four, _five, _six, lambda d: _chevron(d, False), lambda d: _chevron(d, True), _nine)


def extend(masters, italic):
    for weight, font in masters.items():
        rules = []
        for index, draw in enumerate(_DIGITS):
            cp = 0x0660 + index
            name = f"uni{cp:04X}"
            for tabular in (False, True):
                glyph = font.newGlyph(name + (".tnum" if tabular else ""))
                if not tabular:
                    glyph.unicodes = [cp]
                draw(_Sign(font, glyph, weight, italic, tabular))
            rules.append(f"sub {name} by {name}.tnum;")
        font.features.text = font.features.text.replace("} tnum;", "\n".join(rules) + "\n} tnum;", 1)

        for cp in (0x060C, 0x061B, 0x061F, 0x066A, 0x066B, 0x066C, 0x066D):
            if f"uni{cp:04X}" in font:
                continue
            glyph = font.newGlyph(f"uni{cp:04X}")
            glyph.unicodes = [cp]
            d = _Sign(font, glyph, weight, italic, False)
            if cp == 0x061F:
                _question(d)
            elif cp == 0x066A:
                _percent(d)
            elif cp == 0x066D:
                _star(d)
            else:
                _punctuation(d, cp)
