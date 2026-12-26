"""Sora currency symbols and slashed figures, drawn in the master UFOs.

Coordinates are in design units, with a common cap height of 730. Optical
adjustments are given in the order Thin, Regular, ExtraBold.
"""

from copy import deepcopy
from math import radians, tan

from fontTools.misc.bezierTools import splitCubicAtT

# Both Sora styles use the same drawing space. Italic stems pivot at mid cap.
_SKEW = tan(radians(9))


class _Sign:
    """A small drawing pen with the master's stem weights and slant."""

    def __init__(self, font, glyph, weight, italic, tabular):
        self.font = font
        self.glyph = glyph
        self.index = (100, 400, 800).index(weight)
        self.skew = _SKEW if italic else 0
        self.tabular = tabular
        self.stem = self.opt(30, 92, 170)
        self.bar = self.opt(28, 66, 94)

    def opt(self, thin, regular, extra_bold):
        return (thin, regular, extra_bold)[self.index]

    def width(self, thin, regular, extra_bold):
        w = self.font["zero.tnum"].width if self.tabular else self.opt(thin, regular, extra_bold)
        self.glyph.width = w
        return w

    def point(self, x, y):
        return round(x + self.skew * (y - 365)), round(y)

    def path(self, start, *segments):
        pen = self.glyph.getPen()
        pen.moveTo(self.point(*start))
        for segment in segments:
            if len(segment) == 2:
                pen.lineTo(self.point(*segment))
            else:
                x1, y1, x2, y2, x3, y3 = segment
                pen.curveTo(self.point(x1, y1), self.point(x2, y2), self.point(x3, y3))
        pen.closePath()

    def rule(self, left, bottom, right, top):
        self.path((left, bottom), (right, bottom), (right, top), (left, top))

    def borrow(self, letter, left, right, lift=0):
        """Reuse the optically corrected bowls of this style's B or P.

        Scale in upright coordinates to preserve the italic angle. The bowl
        lift applies above the baseline only, leaving the stem grounded.
        """
        letter = self.font[letter]
        contours = deepcopy(letter.contours)
        xs = [p.x - self.skew * (p.y - 365) for c in contours for p in c]
        xmin, xmax = min(xs), max(xs)
        for contour in contours:
            for p in contour:
                x = p.x - self.skew * (p.y - 365)
                y = p.y + (lift * (730 - p.y) / 730 if p.y > 0 else 0)
                p.x, p.y = self.point(left + (x - xmin) * (right - left) / (xmax - xmin), y)
            self.glyph.appendContour(contour)
        return contours


def _lira(d):
    """The lira's two rising strokes clear the curved terminal."""
    w = d.width(594, 618, 652)
    x = d.opt(190, 168, 142) + (w - 620) / 2
    out = w - (d.opt(74, 50, 28) if not d.tabular else d.opt(100, 72, 44))
    t = d.stem
    h = d.opt(30, 84, 144)
    d.path((x, 0), (x + t, 0),
           (out - 112, 0, out, 124, out, 318),
           (out - t, 318),
           (out - t, 186 + h / 2, out - t - 58, h, x + t, h),
           (x + t, 730), (x, 730))
    left, right = x - d.opt(132, 122, 106), x + d.opt(222, 254, 300)
    for y in (d.opt(308, 276, 232), d.opt(432, 420, 388)):
        rise = 0.37 * (right - left)
        d.path((left, y), (right, y + rise), (right, y + rise + d.bar), (left, y + d.bar))


def _ruble(d):
    w = d.width(650, 678, 710)
    left = d.opt(56, 40, 26) + (w - 676) / 2
    stem = left + d.opt(118, 110, 98)
    bowl, _ = d.borrow("P", stem, w - d.opt(72, 48, 28), d.opt(28, 68, 112))
    # Extend the lower edge of the bowl to form the upper cross stroke.
    for p in (bowl[0], bowl[-1]):
        p.x = d.point(left, p.y)[0]
    y = d.opt(166, 132, 104)
    d.rule(left, y, w - d.opt(200, 180, 158), y + d.bar)


def _tenge(d):
    w = d.width(580, 614, 652)
    gap = d.opt(104, 82, 68)
    x = (w - d.opt(498, 548, 602)) / 2
    h = d.opt(30, 82, 132)
    d.rule(x, 730 - h, w - x, 730)
    y = 730 - h - gap
    d.rule(x, y - h, w - x, y)
    d.rule((w - d.stem) / 2, 0, (w + d.stem) / 2, y - h / 2)


def _tugrik(d):
    """Keep Sora's capital T and center two rising bars below its crossbar."""
    tee = d.font["T"]
    w = d.width(596, 618, 652)
    for contour in deepcopy(tee.contours):
        contour.move(((w - tee.width) / 2, 0))
        d.glyph.appendContour(contour)

    extent = d.opt(178, 196, 214)
    left, right = w / 2 - extent, w / 2 + extent
    rise = 0.37 * extent  # Same angle as the lira strokes.
    center = d.opt(350, 321, 284)
    gap = d.opt(104, 82, 64)
    for y in (center - gap / 2 - d.bar, center + gap / 2):
        d.path((left, y - rise), (right, y + rise),
               (right, y + rise + d.bar), (left, y - rise + d.bar))


def _hryvnia(d):
    # The spine of a reversed S must remain diagonal between both bars.
    w = d.width(662, 690, 716)
    c = w / 2
    t = d.opt(32, 94, 156)
    h = d.opt(30, 82, 130)
    top, bottom = d.opt(744, 746, 748), d.opt(-14, -16, -18)
    left, right = c - d.opt(224, 244, 276), c + d.opt(208, 226, 252)
    # Keep the terminals level and use a little extra tension in the spine
    # to maintain its apparent thickness on the diagonal.
    long, short = 196 + 0.32 * t, 196 - 0.32 * t
    low, high = 182, 548

    def quadrant(x, y, apex, inward=False):
        # One quarter of either bowl, tangent to its vertical and horizontal.
        a = c + 0.59 * (x - c)
        b = y + 0.59 * (apex - y)
        return (x, b, a, apex, c, apex) if inward else (a, apex, x, b, x, y)

    d.path((c, bottom),
           quadrant(right + 30, low, bottom),
           (right + 30 - t, low),
           quadrant(right + 30 - t, low, bottom + h, inward=True),
           quadrant(left + t, low, bottom + h),
           (left + t, low + short, right, high - long, right, high),
           quadrant(right, high, top, inward=True),
           quadrant(left + 20, high, top),
           (left + 20 + t, high),
           quadrant(left + 20 + t, high, top - h, inward=True),
           quadrant(right - t, high, top - h),
           (right - t, high - short, left, low + long, left, low),
           quadrant(left, low, bottom, inward=True))
    extent = d.opt(265, 292, 314)
    bar = d.opt(26, 58, 76)
    gap = d.opt(94, 74, 62)
    for y in (365 - gap / 2 - bar, 365 + gap / 2):
        d.rule(c - extent, y, c + extent, y + bar)


def _rupee(d):
    w = d.width(580, 604, 646)
    x = (w - d.opt(474, 518, 578)) / 2
    y = d.opt(350, 322, 286)
    top, middle = d.opt(30, 76, 108), d.opt(28, 66, 94)
    end = w - x - d.opt(78, 82, 68)
    inner = end - d.stem
    join = x + d.opt(156, 164, 182)
    d.path((x, y), (join, y),
           (end - 80, y, end, y + 84, end, 536),
           (end, 648, end - 84, 730, join, 730),
           (x, 730), (x, 730 - top), (join, 730 - top),
           (inner - 48, 730 - top, inner, 608, inner, 536),
           (inner, 458, inner - 48, y + top, join, y + top),
           (x, y + top))
    d.rule(join - 24, 730 - top, w - x, 730)
    midline = d.opt(536, 524, 510)
    d.rule(x, midline - middle / 2, w - x, midline + middle / 2)
    leg = d.opt(308, 292, 276)
    d.path((x, y), (x + leg, 0), (x + leg + d.opt(42, 126, 212), 0),
           (x + d.opt(34, 116, 186), y + 8), (x, y + 8))


def _won(d):
    w = d.width(926, 970, 1022)
    # A narrower, separately weighted drawing keeps both counters open
    # when the symbol occupies just one column of tabular figures.
    pad = d.opt(54, 44, 30) if not d.tabular else d.opt(30, 24, 18)
    outer = d.opt(32, 90, 144) if not d.tabular else d.opt(30, 72, 102)
    cap = d.opt(27, 54, 82) if not d.tabular else d.opt(24, 44, 56)
    c = w / 2
    foot = c - (c - pad) * 0.51
    flat = d.opt(41, 70, 96) if not d.tabular else d.opt(35, 55, 68)
    base = d.opt(30, 84, 132)
    opening = d.opt(15, 13, 12) if not d.tabular else d.opt(11, 10, 8)
    left = [(c - cap, 698), (foot + opening, base), (foot - opening, base),
            (pad + outer, 730), (pad, 730), (foot - flat, 0), (foot + flat, 0),
            (c - opening, 698 - base)]
    d.path(*left, *((w - x, y) for x, y in reversed(left)))
    edge = d.opt(32, 24, 18) if not d.tabular else d.opt(20, 16, 12)
    gap = d.opt(92, 76, 60)
    bar = d.opt(26, 56, 78) if not d.tabular else d.opt(24, 50, 68)
    for y in (365 - gap / 2 - bar, 365 + gap / 2):
        d.rule(edge, y, w - edge, y + bar)


def _bitcoin(d):
    w = d.width(682, 714, 752)
    left = d.opt(68, 50, 30) + (w - 676) * 0.18
    stem = left + d.opt(94, 90, 80)
    base, _, top = d.borrow("B", stem, w - left)
    # Extend the left ends of B's bottom and top horizontals into serifs.
    for p in (base[0], base[-1], top[9], top[10]):
        p.x = d.point(left, p.y)[0]
    stroke = d.opt(28, 68, 88)
    for x in (w / 2 - 90, w / 2 + 64):
        d.rule(x - stroke / 2, -112, x + stroke / 2, 10)
        d.rule(x - stroke / 2, 720, x + stroke / 2, 828)


_SIGNS = {
    0x20A9: _won,
    0x20AE: _tugrik,
    0x20B4: _hryvnia,
    0x20B8: _tenge,
    0x20B9: _rupee,
    0x20BA: _lira,
    0x20BD: _ruble,
    0x20BF: _bitcoin,
}


def _slashed_zero(d, source):
    """Cut the slash out of the counter, without overlaps or a protruding bar."""
    zero = d.font[source]
    d.glyph.width = zero.width
    outer, counter = zero.contours
    d.glyph.appendContour(deepcopy(outer))
    # The four cubic arcs start at six o'clock and run clockwise.
    pts = [(p.x, p.y) for p in counter]
    arcs = [pts[i:i + 4] for i in (0, 3, 6)] + [pts[9:] + pts[:1]]
    cx, cy = (pts[0][0] + pts[6][0]) / 2, (pts[0][1] + pts[6][1]) / 2
    slope = d.skew + (0.50 if d.tabular else 0.61)
    half = d.opt(14, 36, 48) if d.tabular else d.opt(14, 40, 58)

    def split(arc, offset):
        # The first and third arcs each cross both edges of the slash.
        lo, hi = 0.0, 1.0
        for _ in range(16):
            left, right = splitCubicAtT(*arcs[arc], (lo + hi) / 2)
            x, y = left[-1]
            if (x - cx - slope * (y - cy) > offset) == (arc == 0):
                lo = (lo + hi) / 2
            else:
                hi = (lo + hi) / 2
        return left, right

    pen = d.glyph.getPen()
    for start, end, offset in [(0, 2, -half), (2, 0, half)]:
        _, first = split(start, offset)
        last, _ = split(end, offset)
        pen.moveTo(first[0])
        for arc in (first, arcs[start + 1], last):
            pen.curveTo(*arc[1:])
        pen.closePath()


def extend(masters, italic):
    """Add the signs and feature rules to all three master UFOs in place."""
    for weight, font in masters.items():
        for tabular in (False, True):
            suffix = ".tnum" if tabular else ""
            for cp, draw in _SIGNS.items():
                glyph = font.newGlyph(f"uni{cp:04X}{suffix}")
                if not tabular:
                    glyph.unicodes = [cp]
                draw(_Sign(font, glyph, weight, italic, tabular))
            source = "zero" + suffix
            glyph = font.newGlyph(source + ".zero")
            _slashed_zero(_Sign(font, glyph, weight, italic, tabular), source)

        # Both lookup orders work, so enabling either option preserves the other.
        rules = [f"sub uni{cp:04X} by uni{cp:04X}.tnum;" for cp in _SIGNS]
        rules.append("sub zero.zero by zero.tnum.zero;")
        if font.features.text.count("} tnum;") != 1:
            raise ValueError("Expected one tabular figure feature in the Glyphs sources")
        font.features.text = font.features.text.replace(
            "} tnum;", "\n".join(rules) + "\n} tnum;", 1
        )
        font.features.text += """
feature zero {
    sub zero by zero.zero;
    sub zero.tnum by zero.tnum.zero;
} zero;
"""
