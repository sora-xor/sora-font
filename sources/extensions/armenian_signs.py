"""Armenian punctuation, eternity signs and dram on Sora's currency grid."""

from math import acos, cos, pi, sin, tan

from fontTools.pens.reverseContourPen import ReverseContourPen

from .finance import _Sign


def _dram(d):
    """An open arch with the shoulders of U and the twin bars of the lira."""
    w = d.width(682, 716, 762)
    side = d.opt(62, 44, 30)
    right = w - side - d.opt(110, 96, 80)
    center = (side + right) / 2
    top = d.opt(746, 748, 750)
    inside = top - d.opt(30, 84, 148)
    y = d.opt(478, 468, 458)
    t = d.stem
    outer, inner = .65 * (center - side), .64 * (center - side - t)
    high, low = y + .61 * (top - y), y + .62 * (inside - y)
    d.path((right - t, 0), (right, 0), (right, y),
           (right, high, center + outer, top, center, top),
           (center - outer, top, side, high, side, y),
           (side, 364), (side + t, 364), (side + t, y),
           (side + t, low, center - inner, inside, center, inside),
           (center + inner, inside, right - t, low, right - t, y))
    for y in (d.opt(146, 130, 116), d.opt(272, 270, 278)):
        d.rule(center - 10, y - d.bar / 2, w - side, y + d.bar / 2)


def _eternity(d, mirror):
    """Eight circular lobes. Cut the crescents out of a single silhouette
    so the joins stay clean as the spokes thicken through the weight axis.
    """
    w = d.width(904, 880, 852)
    r = d.opt(191, 192, 193)
    inner = r - d.opt(24, 56, 88)
    step = pi / 4
    # At the intersection of adjacent lobes, the two radii and the
    # distance between centers form a triangle. Its angles locate the
    # tips of each crescent, shared by both curved edges.
    distance = 2 * r * sin(step / 2)
    a = acos((inner**2 + distance**2 - r**2) / (2 * inner * distance))
    b = acos((r**2 + distance**2 - inner**2) / (2 * r * distance))
    pen = d.glyph.getPen()
    if mirror:
        pen = ReverseContourPen(pen)

    def arc(angle, radius, start, sweep, move=False):
        x, y = r * cos(angle), r * sin(angle)
        k = 4 / 3 * tan(sweep / 8)

        def point(theta, tangent=0):
            px = x + radius * (cos(theta) - tangent * sin(theta))
            py = y + radius * (sin(theta) + tangent * cos(theta))
            return d.point(w / 2 + (-px if mirror else px), 365 + py)

        if move:
            pen.moveTo(point(start))
        mid, end = start + sweep / 2, start + sweep
        pen.curveTo(point(start, k), point(mid, -k), point(mid))
        pen.curveTo(point(mid, k), point(end, -k), point(end))

    for i in range(8):
        theta = i * step
        arc(theta, r, theta - step, 2 * step, move=i == 0)
    pen.closePath()
    for i in range(8):
        theta = i * step
        direction = theta - pi / 2 - step / 2
        arc(theta, inner, direction - a, -2 * (pi - a), move=True)
        arc(theta - step, r, direction + pi - b, 2 * b)
        pen.closePath()


def signs(font, weight, italic):
    def new(char, tabular=False):
        name = f"uni{ord(char):04X}"
        glyph = font.newGlyph(name + (".tnum" if tabular else ""))
        if not tabular:
            glyph.unicodes = [ord(char)]
        return _Sign(font, glyph, weight, italic, tabular)

    for char, source in (("՚", "quoteright"), ("։", "colon")):
        d = new(char)
        d.glyph.width = font[source].width
        d.glyph.getPen().addComponent(source, (1, 0, 0, 1, 0, 0))

    # The emphasis and comma are spacing signs. Keep the existing Latin
    # accent slopes, adding bearings on either side of each drawing.
    for char, source, span in (("՛", "acutecomb", (118, 189, 276)),
                               ("՝", "gravecomb", (128, 192, 278))):
        d = new(char)
        pad = d.opt(48, 36, 28)
        d.glyph.width = d.opt(*span) + 2 * pad
        d.glyph.getPen().addComponent(source, (1, 0, 0, 1, pad, 0))

    d = new("ՙ")
    w = d.width(260, 284, 316)
    x = d.opt(54, 46, 38)
    t = d.opt(30, 76, 118)
    r = w - x
    y = 590
    h = d.opt(136, 150, 168)
    d.path((r, y + h), (x + 52, y + h, x, y + .61 * h, x, y),
           (x, y - .61 * h, x + 52, y - h, r, y - h), (r, y - h + t),
           (x + t + 36, y - h + t, x + t, y - .61 * (h - t), x + t, y),
           (x + t, y + .61 * (h - t), x + t + 36, y + h - t, r, y + h - t))

    # The three raised signs start on the same line as the Latin acute.
    left = d.opt(40, 32, 26)
    bottom = 612

    d = new("՜")
    w = d.width(282, 312, 356)
    right = w - left
    t = d.opt(28, 70, 108)
    top = d.opt(796, 810, 824)
    low, high = (top + bottom - t) / 2, (top + bottom + t) / 2
    mid = w / 2
    d.path((left, bottom), (left + t, bottom),
           (left + t, low - 16, mid - 26, low, mid, low),
           (right - 34, low, right, low + 42, right, top), (right - t, top),
           (right - t, high + 16, mid + 26, high, mid, high),
           (left + 34, high, left, high - 42, left, bottom))

    # The inward curl keeps an open mouth even at ExtraBold.
    d = new("՞")
    w = d.width(316, 350, 398)
    t = d.opt(28, 70, 100)
    top = d.opt(820, 844, 868)
    mid, right = w / 2, w - left
    y = (top + bottom) / 2
    d.path((left, bottom), (left + t, bottom),
           (left + t, y + 12, mid - 42, top - t, mid, top - t),
           (right - t - 12, top - t, right - t, y + 18, right - t, y),
           (right - t, y - 18, mid + 38, bottom + t, mid + 12, bottom + t),
           (mid + 12, bottom), (right - 52, bottom, right, bottom + 38, right, y),
           (right, top - 50, right - 44, top, mid, top),
           (left + 48, top, left, y + 22, left, bottom))

    d = new("՟")
    w = d.width(332, 368, 414)
    x = left + d.opt(92, 124, 154)
    top = d.opt(756, 778, 800)
    d.path((left, top), (left, bottom + 36, left + 28, bottom, x, bottom),
           (w - left, bottom), (w - left, bottom + t), (x, bottom + t),
           (left + t + 12, bottom + t, left + t, bottom + t + 12, left + t, top))

    # A shallow upturn distinguishes the Armenian hyphen from the Latin one.
    d = new("֊")
    w = d.width(430, 466, 510)
    x = d.opt(66, 52, 36)
    t = d.opt(28, 78, 132)
    y = 246 - t / 2
    mid = w / 2
    d.path((x, y + t + 94), (x, y + 40, x + 40, y, mid, y),
           (mid + 62, y, w - x - 44, y + 6, w - x, y + 20),
           (w - x, y + t + 20), (w - x - 44, y + t + 6, mid + 62, y + t, mid, y + t),
           (x + t + 18, y + t, x + t, y + t + 18, x + t, y + t + 94))

    _eternity(new("֍"), mirror=False)
    _eternity(new("֎"), mirror=True)
    _dram(new("֏"))
    _dram(new("֏", tabular=True))
    font.features.text = font.features.text.replace(
        "} tnum;", "sub uni058F by uni058F.tnum;\n} tnum;", 1)
