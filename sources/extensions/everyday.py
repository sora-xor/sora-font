"""Currency, math, UI symbols and small figures in Sora's three optical masters."""

from copy import deepcopy
from math import cos, pi, sin, sqrt

from ufoLib2.objects import Component

from .finance import _Sign


_DIGITS = "zero one two three four five six seven eight nine".split()
_FRACTIONS = {"⅓": (1, 3), "⅔": (2, 3), "⅛": (1, 8), "⅜": (3, 8), "⅝": (5, 8), "⅞": (7, 8)}


def _new(font, char, tabular=False):
    name = f"uni{ord(char):04X}" + (".tnum" if tabular else "")
    if name in font:
        raise ValueError(f"Duplicate drawing for {name}")
    glyph = font.newGlyph(name)
    if not tabular:
        glyph.unicodes = [ord(char)]
    return glyph


def _small_figures(font, italic):
    # Follow ¹–⁴ and the existing denominator offsets. Keep the same numeral
    # artwork in Unicode text and in OpenType sups, subs and frac settings.
    sups, subs = [], []
    for n, name in enumerate(_DIGITS):
        numerator = name + ".numr"
        if n in (1, 2, 3, 4):
            upper = font[name + "superior"]
        else:
            upper = _new(font, chr(0x2070 + n))
            upper.width = font[numerator].width
            upper.components.append(Component(numerator, (1, 0, 0, 1, 0, 165)))
            sups.append(f"sub {name} by {upper.name};")

        lower = _new(font, chr(0x2080 + n))
        lower.width = font[numerator].width
        # Center the lowered italic beside a full-size number.
        lower.components.append(Component(numerator, (1, 0, 0, 1, -68 if italic else 0, -430)))
        subs.append(f"sub {name} by {lower.name};")

        # tnum and the alternate seven precede sups in the Glyphs sources.
        variants = [name + ".tnum"]
        if n == 7:
            variants += ["seven.salt", "seven.tnum.salt"]
        for variant in variants:
            sups.append(f"sub {variant} by {upper.name};")
            subs.append(f"sub {variant} by {lower.name};")

    if font.features.text.count("} sups;") != 1:
        raise ValueError("Expected one existing Sora superscript feature")
    font.features.text = font.features.text.replace(
        "} sups;", "\n".join(sups + ["} sups;", "feature subs {", *subs, "} subs;"])
    )
    for char, (top, bottom) in _FRACTIONS.items():
        glyph = _new(font, char)
        for part in (_DIGITS[top] + ".numr", "fraction", _DIGITS[bottom] + ".dnom"):
            glyph.components.append(Component(part, (1, 0, 0, 1, glyph.width, 0)))
            glyph.width += font[part].width


def _manat(d):
    w = d.width(754, 782, 830)
    c = w / 2
    x = d.opt(54, 42, 30)
    t, h = d.stem, d.opt(30, 80, 132)
    # The two legs taper toward the crown, crossed by one continuous stem.
    top = 638
    d.path((x, 0), (x + t, 0),
           (x + t, 376, c - 100, top - h, c, top - h),
           (c + 100, top - h, w - x - t, 376, w - x - t, 0),
           (w - x, 0),
           (w - x, 448, c + 142, top, c, top),
           (c - 142, top, x, 448, x, 0))
    d.rule(c - t / 2, 0, c + t / 2, 770)


def _dong(d):
    w = d.width(686, 716, 750)
    pad = d.opt(64, 52, 36)
    right = w - pad - d.opt(62, 60, 58)
    d.borrow("d", pad, right)
    center = d.opt(632, 642, 652)
    d.rule(right - d.opt(236, 272, 320), center - d.bar / 2, w - pad, center + d.bar / 2)
    d.rule(pad, -90 - d.bar, right, -90)


def _peso(d):
    w = d.width(702, 732, 794)
    pad = d.opt(54, 40, 24)
    d.borrow("P", pad + 92, w - pad - 70)
    # Two fine bars leave the upper and lower edges of the P distinct.
    t = d.opt(24, 46, 48)
    for y in (d.opt(444, 434, 420), d.opt(580, 554, 510)):
        d.rule(pad, y - t / 2, w - pad, y + t / 2)


def _naira(d):
    w = d.width(836, 884, 948)
    pad = d.opt(54, 38, 24)
    edge = pad + d.opt(94, 82, 66)
    d.borrow("N", edge, w - edge)
    gap = d.opt(94, 82, 70)
    for y in (365 - gap / 2 - d.bar, 365 + gap / 2):
        d.rule(pad, y, w - pad, y + d.bar)


def _cedi(d):
    w = d.width(762, 794, 820)
    pad = d.opt(66, 52, 35)
    d.borrow("C", pad, w - pad)
    d.rule((w - d.bar) / 2, -100, (w + d.bar) / 2, 828)


def _rupee(d):
    # The generic rupee sign is the Rs monogram, distinct from Indian ₹.
    w = d.width(1016, 1096, 1200)
    pad = d.opt(58, 48, 32) if not d.tabular else d.opt(38, 32, 24)
    gap = d.opt(60, 48, 36) if not d.tabular else d.opt(46, 40, 32)
    split = round(w * 0.56)
    d.borrow("R", pad, split - gap / 2)
    d.borrow("s", split + gap / 2, w - pad)


def _kip(d):
    w = d.width(710, 750, 817)
    pad = d.opt(54, 38, 24)
    d.borrow("K", pad + 90, w - pad)
    d.rule(pad, 365 - d.bar / 2, w - pad - 28, 365 + d.bar / 2)


_CURRENCY = {"₼": _manat, "₫": _dong, "₱": _peso, "₦": _naira, "₵": _cedi, "₨": _rupee, "₭": _kip}


def _compare(d, char):
    sign = d.font["equal.tnum" if d.tabular else "equal"]
    w = d.glyph.width = sign.width
    if char == "≠":
        d.glyph.contours = deepcopy(sign.contours)
        t = d.opt(30, 76, 126) / 2
        extent = d.opt(222, 254, 284)
        a, b = w / 2 - 120, w / 2 + 120
        d.path((a - t, 330 - extent), (a + t, 330 - extent),
               (b + t, 330 + extent), (b - t, 330 + extent))
        return
    x = d.opt(72, 56, 38) + (w - d.font["equal"].width) / 2
    t = d.opt(28, 72, 122)
    for offset in (-1, 1):
        y = 330 + offset * d.opt(92, 108, 130) - t / 2
        d.path((x, y - 34),
               (w / 2 - 66, y + 112, w / 2 + 66, y - 180, w - x, y - 34),
               (w - x, y - 34 + t),
               (w / 2 + 66, y - 180 + t, w / 2 - 66, y + 112 + t, x, y - 34 + t))


def _infinity(d):
    w = d.width(834, 890, 988)
    c, cy = w / 2, 340
    x, y = d.opt(52, 46, 32), d.opt(180, 196, 222)
    t = d.opt(30, 82, 140)
    # The crossing and counters share a single silhouette. A narrower
    # optical stroke at the waist keeps the two eyes open at ExtraBold.
    neck = 0.72 * t
    a = (x + c) / 2 - 10
    d.path((x, cy),
           (x, cy - 0.60 * y, a - 0.58 * y, cy - y, a, cy - y),
           (a + 94, cy - y, c - 72, cy - neck - 90, c, cy - neck),
           (c + 72, cy - neck - 90, w - a - 94, cy - y, w - a, cy - y),
           (w - a + 0.58 * y, cy - y, w - x, cy - 0.60 * y, w - x, cy),
           (w - x, cy + 0.60 * y, w - a + 0.58 * y, cy + y, w - a, cy + y),
           (w - a - 94, cy + y, c + 72, cy + neck + 90, c, cy + neck),
           (c - 72, cy + neck + 90, a + 94, cy + y, a, cy + y),
           (a - 0.58 * y, cy + y, x, cy + 0.60 * y, x, cy))
    h = y - 0.90 * t
    for side in (-1, 1):
        lx, mid, tip = c + side * (c - x - t), c + side * (c - a), c + side * neck
        dy = -side * h
        d.path((lx, cy),
               (lx, cy + 0.6 * dy, mid + 0.58 * side * h, cy + dy, mid, cy + dy),
               (mid - side * 0.53 * h, cy + dy, tip + side * 0.40 * h, cy + 0.50 * dy, tip, cy),
               (tip + side * 0.40 * h, cy - 0.50 * dy, mid - side * 0.53 * h, cy - dy, mid, cy - dy),
               (mid + 0.58 * side * h, cy - dy, lx, cy - 0.60 * dy, lx, cy))


def _radical(d):
    w = d.width(694, 736, 786)
    t = d.opt(30, 82, 144)
    pad = d.opt(54, 42, 27)
    c = w * 0.45
    d.path((pad, 314), (pad + 84, 314), (c - 0.5 * t, -48), (c + 0.5 * t, -48),
           (w - pad, 792), (w - pad - t, 792), (c, -48 + 1.86 * t),
           (pad + 84 + 0.72 * t, 314 + t), (pad, 314 + t))


def _sum(d):
    w = d.width(686, 722, 766)
    x = d.opt(64, 48, 36)
    h = d.opt(30, 82, 138)
    knee = w * 0.56
    d.path((x, -54), (w - x, -54), (w - x, -54 + h), (x + 1.42 * h, -54 + h),
           (knee + 0.5 * h, 340 - 0.25 * h), (knee + 0.5 * h, 340 + 0.25 * h),
           (x + 1.42 * h, 734 - h), (w - x, 734 - h), (w - x, 734), (x, 734),
           (x, 734 - 0.8 * h), (knee - 0.8 * h, 340), (x, -54 + 0.8 * h))


def _integral(d):
    w = d.width(468, 503, 552)
    c = w / 2
    t = d.opt(30, 86, 146)
    l, r = c - t / 2, c + t / 2
    h = d.opt(28, 76, 128)
    edge = d.opt(42, 36, 28)
    d.path((edge, -164), (r - 72, -164, r, -102, r, 40), (r, 632),
           (r, 730, w - edge - 74, 836 - h, w - edge, 836 - h), (w - edge, 836),
           (l + 72, 836, l, 774, l, 632), (l, 40),
           (l, -58, edge + 74, -164 + h, edge, -164 + h))


def _circle(d, filled):
    w = d.width(736, 756, 806)
    c = w / 2
    radius = d.opt(304, 328, 368)
    # Use Sora's optical weight and a common diameter for both states.
    for direction in ([1] if filled else [1, -1]):
        r = radius if direction == 1 else radius - d.opt(30, 82, 142)
        t = r * 0.552285
        d.path((c + r, 340),
               (c + r, 340 + direction * t, c + t, 340 + direction * r, c, 340 + direction * r),
               (c - t, 340 + direction * r, c - r, 340 + direction * t, c - r, 340),
               (c - r, 340 - direction * t, c - t, 340 - direction * r, c, 340 - direction * r),
               (c + t, 340 - direction * r, c + r, 340 - direction * t, c + r, 340))


def _arrow(d, char):
    # A single contour avoids seams at the head/shaft join. Rotate before
    # applying the common 9-degree italic lean.
    angle = {"→": 0, "←": pi, "↑": pi / 2, "↓": -pi / 2, "↗": pi / 4, "↔": 0}[char]
    w = d.width(848, 884, 936) if char in "←→↔" else d.width(676, 710, 786)
    length = d.opt(364, 398, 436)
    t = d.opt(28, 76, 128)
    rise = d.opt(226, 252, 290)
    upper = [(length - rise, rise), (length - rise - t / sqrt(2), rise - t / sqrt(2)),
             (length - (sqrt(2) + 0.5) * t, t / 2)]
    head = [(x, -y) for x, y in reversed(upper)] + [(length, 0), *upper]
    tail = [(-x, -y) for x, y in head] if char == "↔" else [(-length, t / 2), (-length, -t / 2)]
    points = head + tail
    d.path(*[(w / 2 + x * cos(angle) - y * sin(angle), 340 + x * sin(angle) + y * cos(angle))
             for x, y in points])


def _check(d):
    w = d.width(758, 800, 862)
    t = d.opt(28, 86, 152)
    x = d.opt(66, 56, 46)
    c = w * 0.39
    d.path((x, 348), (c, 64), (w - x, 650 - t * 0.55), (w - x - t * 0.83, 650),
           (c, 64 + t * 1.57), (x + t * 0.76, 348 + t * 0.65))


def _cross(d):
    w = d.width(714, 754, 808)
    t = d.opt(16, 46, 82) / sqrt(2)
    r = d.opt(246, 264, 292)
    stroke = [(-r + t, -r - t), (r + t, r - t), (r - t, r + t), (-r - t, -r + t)]
    d.path(*[(w / 2 + x, 340 + y) for x, y in stroke])
    d.path(*[(w / 2 - y, 340 + x) for x, y in stroke])


def extend(masters, italic):
    for weight, font in masters.items():
        # These share Sora's hyphen, kerning and case alternate. Line-break
        # semantics belong to the input characters, including U+2011.
        font["hyphen"].unicodes += [0x2010, 0x2011]
        _small_figures(font, italic)
        rules = []
        for char, draw in _CURRENCY.items():
            for tabular in (False, True):
                draw(_Sign(font, _new(font, char, tabular), weight, italic, tabular))
            rules.append(f"sub uni{ord(char):04X} by uni{ord(char):04X}.tnum;")
        for char in "≠≈":
            for tabular in (False, True):
                _compare(_Sign(font, _new(font, char, tabular), weight, italic, tabular), char)
            rules.append(f"sub uni{ord(char):04X} by uni{ord(char):04X}.tnum;")
        font.features.text = font.features.text.replace("} tnum;", "\n".join(rules) + "\n} tnum;")
        for char, draw in (("∞", _infinity), ("√", _radical), ("∑", _sum), ("∫", _integral),
                           ("✓", _check), ("✗", _cross)):
            draw(_Sign(font, _new(font, char), weight, italic, False))
        for char in "○●":
            _circle(_Sign(font, _new(font, char), weight, italic, False), char == "●")
        for char in "←↑→↓↔↗":
            _arrow(_Sign(font, _new(font, char), weight, italic, False), char)
