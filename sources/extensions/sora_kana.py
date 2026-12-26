"""Original Sora kana in optical full and half widths, including vertical forms."""

from unicodedata import normalize

from fontTools.misc.bezierTools import splitQuadratic
from fontTools.ttLib.tables._g_l_y_f import Glyph

from . import hiragana_a, hiragana_b, historic_kana, katakana
from .kana_pen import KanaPen


def _angular(d, char):
    """Outline the straight-sided designs directly in physical units."""
    opt, fit, pen = d.opt, d.fit, d.pen

    def contour(start, *segments):
        pen.moveTo(start)
        for p in segments:
            if len(p) == 2:
                pen.lineTo(p)
            else:
                pen.qCurveTo(p[:2], p[2:])
        pen.closePath()

    def rect(left, bottom, right, top):
        contour((left, bottom), (left, top), (right, top), (right, bottom))

    # Half-width drawings keep most of the stroke weight. The verticals
    # thin more than the horizontals to leave the counters open.
    c = fit(500, 250)
    s, h = d.s, d.h

    def rule(radius, y, thickness=h):
        rect(c - radius, y - thickness / 2, c + radius, y + thickness / 2)

    if char == "・":
        # Match the squared dot of Sora's i and period.
        side = fit(opt(116, 168, 228), opt(98, 132, 178))
        rule(side / 2, 365, side + 6)
    elif char == "ー":
        rule(fit(392, 198), 365, opt(28, 82, 136))
    elif char in "ロコヨ":
        # Small feet distinguish ロ from the enclosure radical.
        span = fit(opt(336, 354, 374), opt(174, 186, 196))
        left, right = c - span, c + span
        base = opt(20, 5, -10)
        foot = base + opt(25, 33, 39)
        top = 730 - foot
        if char == "ロ":
            contour((left, base), (left, top), (right, top), (right, base),
                    (right - s, base), (right - s, foot), (left + s, foot), (left + s, base))
            contour((left + s, foot + h), (right - s, foot + h),
                    (right - s, top - h), (left + s, top - h))
        else:
            middle = []
            if char == "ヨ":
                b = opt(14, 37, 61)
                inset = fit(20, 10)
                middle = [(right - s, 365 - b), (left + inset, 365 - b),
                          (left + inset, 365 + b), (right - s, 365 + b)]
            contour((left, top - h), (left, top), (right, top), (right, base),
                    (right - s, base), (right - s, foot), (left, foot), (left, foot + h),
                    (right - s, foot + h), *middle, (right - s, top - h))
    elif char in "ニエ":
        u, v = fit(320, 166), fit(395, 208)
        if char == "ニ":
            rule(u, 602)
            rule(v, 128)
        else:
            top, base = 607 + h / 2, 123 - h / 2
            left, right = c - s / 2, c + s / 2
            contour((c - u, top - h), (c - u, top), (c + u, top),
                    (c + u, top - h), (right, top - h), (right, base + h),
                    (c + v, base + h), (c + v, base), (c - v, base),
                    (c - v, base + h), (left, base + h), (left, top - h))
    elif char in "ソノ":
        # The two long strokes share a sweep, with different entry angles.
        if char == "ソ":
            top, foot = fit(164, 85), fit(340, 168)
            dx, dy = fit(.43, .48) * s, fit(.25, .14) * s
            contour((top - dx, 675 - dy), (top + dx, 675 + dy),
                    (foot + dx, 390 + dy), (foot - dx, 390 - dy))
            start, end = fit(801, 407), fit(289, 126)
        else:
            start, end = fit(776, 390), fit(169, 86)
        bend = start - fit(83, 54)
        dx, dy = fit(.18, .29) * s, fit(.46, .40) * s
        contour((start - .5 * s, 708 + .08 * s), (start + .5 * s, 708 - .08 * s),
                (bend + .45 * s, 190 - .35 * s, end + dx, 31 - dy),
                (end - dx, 31 + dy), (bend - .45 * s, 190 + .35 * s, start - .5 * s, 708 + .08 * s))
    elif char == "ラ":
        rule(fit(290, 148), 684)
        left, right = c - fit(374, 188), c + fit(374, 188)
        end, bend = fit(327, 128), fit(48, 12)
        dx, dy = fit(.12, .21) * s, fit(.46, .43) * s
        contour((left, 460 - h / 2), (left, 460 + h / 2), (right, 460 + h / 2),
                (right - bend, 123 - .37 * s, end + dx, 30 - dy),
                (end - dx, 30 + dy), (right - s - bend, 123 + .37 * s, right - s, 460 - h / 2))
    elif char in "リナ":
        # A vertical stem easing into a rounded foot, as in Sora J.
        x = fit(740, 375) if char == "リ" else fit(551, 278)
        left, right = x - s / 2, x + s / 2
        outside, inside = [], []
        if char == "リ":
            root = fit(258, 125)
            rect(root - s / 2, 304, root + s / 2, 720)
        else:
            u, v = 513 + h / 2, 513 - h / 2
            reach = fit(402, 206)
            outside = [(right, u), (c + reach, u), (c + reach, v), (right, v)]
            inside = [(left, v), (c - reach, v), (c - reach, u), (left, u)]
        end = fit(316, 137) if char == "リ" else fit(208, 82)
        dx, dy = fit(.14, .24) * s, fit(.46, .43) * s
        contour((left, 732), (right, 732), *outside, (right, 393),
                (right, 113 - .38 * s, end + dx, 30 - dy), (end - dx, 30 + dy),
                (left, 113 + .38 * s, left, 393), *inside)
    elif char == "ト":
        x, end = fit(354, 154), fit(832, 420)
        left, right = x - s / 2, x + s / 2
        dx = fit(.17, .24) * s
        contour((left, 0), (left, 730), (right, 730), (right, 483 + s / 2),
                (end + dx, 306 + .44 * s), (end - dx, 306 - .44 * s),
                (right, 483 - s / 2), (right, 0))
    elif char == "イ":
        # Split the lower edge where it meets the stem. This preserves
        # the tangents as the arm gets steeper in the half-width form.
        x, end, start = fit(549, 277), fit(110, 62), fit(822, 420)
        left, right = x - s / 2, x + s / 2
        dx, dy = fit(.38, .45) * s, fit(.31, .19) * s
        ex, ey = fit(.16, .25) * s, fit(.46, .42) * s
        bx, by = fit(.27, .4) * s, fit(.43, .31) * s
        bend = fit(583, 306)
        lower = (start + dx, 692 - dy), (bend + bx, 401 - by), (end + ex, 249 - ey)
        _, a, join_r = splitQuadratic(*lower, right, False)[0]
        join_l, b, tip = splitQuadratic(*lower, left, False)[1]
        contour((start - dx, 692 + dy), lower[0], (*a, *join_r),
                (right, 0), (left, 0), join_l, (*b, *tip), (end - ex, 249 + ey),
                (bend - bx, 401 + by, start - dx, 692 + dy))

    else:
        return False
    return True


def _special(d, char, vertical):
    """Ligatures, iteration signs and punctuation on the kana grid."""
    opt, fit = d.opt, d.fit
    if char == "ゟ":
        # Yori joins the sweeping entry and shoulder to an open, round bowl.
        d.stroke((594, 758), (528, 526, 371, 256, 147, 32), scale=.93)
        d.stroke((526, 556), (667, 547, 759, 532, 879, 492), scale=.89)
        d.stroke((318, 244), (412, 361, 501, 393, 602, 393),
                 (850, 393, 840, 22, 555, 22), (462, 22, 410, 52, 369, 92), scale=fit(.91, .80))
    elif char == "ヿ":
        x = fit(738, 767)
        d.rect(193, 699 - d.h / 2, x + d.s / (2 * d.factor), 699 + d.h / 2)
        d.rect(x - d.s / (2 * d.factor), -6, x + d.s / (2 * d.factor), 699)
    elif char == "゠" and vertical:
        offset = fit(78, 133)
        for x in (500 - offset, 500 + offset):
            d.stroke((x, 124), (x, 606), scale=.72)
    elif char == "゠":
        for y in (287, 443):
            d.stroke((d.fit(259, 170), y), (d.fit(741, 830), y), scale=.72)
    elif char in "ゝヽ":
        if char == "ゝ":
            x = fit(691, 730)
            a, b = d.s / (2 * d.factor), d.h / 2
            d.shape((290 - .68 * a, 604 - .75 * b),
                    (463 - .71 * a, 472 - .71 * b, x - 1.37 * a, 243 + .42 * b),
                    (395 - .43 * a, 126 + .94 * b), (395 + .43 * a, 126 - .94 * b),
                    (x + .91 * a, 243 - .51 * b), (x + .99 * a, 243 + .37 * b),
                    (471 + .74 * a, 471 + .71 * b, 290 + .68 * a, 604 + .75 * b))
        else:
            d.stroke((fit(261, 197), 610), (496, 434, fit(727, 793), 150))
    elif char == "ー" and vertical:
        d.stroke((500, -27), (500, 757))
    elif char == "。":
        _ring(d, 196, 107, 270, opt(27, 65, 101))
    elif char == "、":
        d.stroke((92 / d.factor, 201), (283 / d.factor, 4))
    elif char in "「」":
        s, h = d.s * .85 / d.factor, d.h * .88
        if char == "「":
            x = fit(612, 208)
            d.rect(x, 305, x + s, 795)
            d.rect(x, 795 - h, fit(938, 892), 795)
        else:
            x = fit(388, 792)
            d.rect(x - s, -65, x, 425)
            d.rect(fit(62, 108), -65, x, -65 + h)
    else:
        return False
    return True


def _ring(d, x, y, diameter, thickness):
    """Two circles in physical units keep handakuten round at either width."""
    for counter, r in ((False, diameter / 2), (True, diameter / 2 - thickness)):
        a, b = r / d.factor, r * .552285
        c, u = x / d.factor, b / d.factor
        d.shape((c, y + r), (c + u, y + r, c + a, y + b, c + a, y),
                (c + a, y - b, c + u, y - r, c, y - r),
                (c - u, y - r, c - a, y - b, c - a, y),
                (c - a, y + b, c - u, y + r, c, y + r), counter=counter)


def _mark(d, mark, x, y, size=1):
    """Pair of parallel cuts, or a circular counter echoing Sora's o."""
    if mark == '゚':
        _ring(d, x, y, d.opt(159, 188, 212) * size, d.opt(26, 53, 70) * size)
    else:
        dx = d.opt(53, 61, 73) * size
        for center in (x - dx, x + dx):
            a, b = 38 * size, 61 * size
            d.stroke(((center - a) / d.factor, y + b), ((center + a) / d.factor, y - b),
                     scale=d.opt(1, .81, .59) * size * (1 / d.fit(1, .79)))


SMALL = dict(zip("ぁぃぅぇぉっゃゅょゎゕゖァィゥェォッャュョヮヵヶㇰㇱㇲㇳㇴㇵㇶㇷㇸㇹㇺㇻㇼㇽㇾㇿ",
                 "あいうえおつやゆよわかけアイウエオツヤユヨワカケクシストヌハヒフヘホムラリルレロ", strict=True))


SMALL.update(historic_kana.SMALL)
SUPPLEMENT = historic_kana.CHARS


def is_kana(char):
    return char and (char in SUPPLEMENT or char in "。「」、" or "ぁ" <= char <= "ヿ" or "ㇰ" <= char <= "ㇿ" or "｡" <= char <= "ﾟ")


def draw(char: str, weight: int, *, half=False, vertical=False) -> Glyph:
    """Build a kana master, including small, voiced and JIS combining forms."""
    if "｡" <= char <= "ﾟ":
        half = True
        char = {"ﾞ": "゛", "ﾟ": "゜"}.get(char, normalize("NFKC", char))
    d = KanaPen(weight, half)
    if char in "゙゚゛゜":
        mark = "゙" if char in "゙゛" else "゚"
        if char in "゙゚":
            _mark(d, mark, -154, 768)
        elif vertical:
            _mark(d, mark, 838, 81)
        else:
            _mark(d, mark, d.fit(166, 135), 733, d.fit(1, .89))
        return d.glyph()

    base, *marks = normalize("NFD", char)
    small = base in SMALL
    base = SMALL.get(base, base)
    if small:
        # Counteract optical thinning when lowering the body of small kana.
        d.s *= d.fit(1.10, 1.04)
        d.h *= 1.10
    if not (_special(d, base, vertical) or _angular(d, base) or katakana.draw(d, base)
            or hiragana_a.draw(d, base) or hiragana_b.draw(d, base) or historic_kana.draw(d, base)):
        raise ValueError(f"Missing Sora kana drawing for {char}")

    if vertical and base in "。、":
        d.pen.points = [(x + d.fit(606, 116), y + 550) for x, y in d.pen.points]
    elif vertical and base in "「」":
        # Rotate about the cell center. Opening brackets hug the bottom
        # of the preceding cell, closing brackets the top of the next.
        shift = d.fit(135, -300 if base == "「" else 70)
        top = d.fit(865, 415 if base == "「" else 815)
        d.pen.points = [(y + shift, top - x) for x, y in d.pen.points]

    # Large shoulders and upper crossbars share a higher accent line.
    high = base in "あいうえおきくけこさすせそてはひほアイエオキクコサスソタチツテハヒフワヰヱヲ"
    if small or marks:
        if small:
            sx, sy = d.fit(.785, .844), .795
            dx, dy = (d.fit(117, 78), 138) if vertical else (0, -6)
        else:
            sx, sy, dx, dy = d.fit(.96, .945), .96, -21, 0
        # Leave a clear pocket for voicing marks above horizontal crossbars.
        if marks and high and not small:
            sy = d.fit(.91, .89)
        d.pen.points = [((x - 500 * d.factor) * sx + (500 + dx) * d.factor, sy * y + dy)
                        for x, y in d.pen.points]
    if marks:
        mark, = marks
        y = d.opt(782, 808, 836) if high else d.opt(741, 763, 788)
        if small:
            y = 741
        _mark(d, mark, d.fit(832, 386), y, d.fit(1, .72))
    return d.glyph()
