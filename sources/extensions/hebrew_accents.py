"""Cantillation for the three Sora Hebrew masters.

Above accents start at y=0 and rise. Below accents descend from y=0.
heCantAbove and heCantBelow are centered. heCantLeft and heCantRight
sit over the respective edges. heCantBefore sits below the right edge.
"""


def _turn(d, thickness, *, x=0, width=124, side=1, up=1):
    """A quarter bowl. The two cuts stay square under reflection."""
    h, t = 156, thickness
    left, right = x - side * width / 2, x + side * width / 2
    inset = left + side * t
    d.draw((left, 0),
           (left, up * h * .71, left + side * width * .28, up * h, right, up * h),
           (right, up * (h - t)),
           (inset + side * (width - t) * .29, up * (h - t),
            inset, up * (h - t) * .68, inset, 0))


def _cup(d, thickness, *, inverted=False, tail=True):
    t = thickness
    r = d.val(68, 78, 87)
    y = -108 if tail else -121
    # The little stem leaves the crown of etnahta and the foot of atnah hafukh.
    def at(x, height):
        return x, -158 - height if inverted else height
    inner = r - t
    d.draw(at(-r, 0), at(-r, -24),
           (*at(-r, y + 32), *at(-.64 * r, y), *at(0, y)),
           (*at(.64 * r, y), *at(r, y + 32), *at(r, -24)),
           at(r, 0), at(inner, 0), at(inner, -24),
           (*at(inner, y + t + 19), *at(.65 * inner, y + t), *at(0, y + t)),
           (*at(-.65 * inner, y + t), *at(-inner, y + t + 19), *at(-inner, -24)),
           at(-inner, 0))
    if tail:
        if inverted:
            d.box(-t / 2, -50 - t / 2, t / 2, 0)
        else:
            d.box(-t / 2, -158, t / 2, y + t / 2)


def _circle(d, x, y, r, t):
    for radius, hole in ((r, False), (r - t, True)):
        k = radius * .59
        d.draw((x, y - radius),
               (x + k, y - radius, x + radius, y - k, x + radius, y),
               (x + radius, y + k, x + k, y + radius, x, y + radius),
               (x - k, y + radius, x - radius, y + k, x - radius, y),
               (x - radius, y - k, x - k, y - radius, x, y - radius), hole=hole)


def _telisha(d, x, side, paired=False):
    # Two smaller opposing heads share one advance in qarney para.
    r = 49 if paired else 62
    t = d.val(15, 24, 28) if paired else d.val(19, 30, 38)
    y = 164 - r
    _circle(d, x, y, r, t)
    slope = .36 if paired else .83
    start = (r - .45 * t) / (1 + slope ** 2) ** .5
    end = slope * y
    a = start * slope
    d.draw((x + side * (a - .5 * t), y - start),
           (x + side * (end - .6 * t), 0), (x + side * (end + .6 * t), 0),
           (x + side * (a + .5 * t), y - start))


def _wave(d):
    # Rotate the left half around the center of the diagonal for the right.
    t = d.val(18, 29, 36)
    x = d.val(108, 118, 126)
    c = x - 59
    d.draw((-c, 0), (-c, t),
           (-x + t + 9, t, -x + t, 41, -x + t, 64),
           (-x + t, 86, -x + t + 8, 128 - t, -c, 128 - t),
           (-17, 128 - t, -14, 0, c, 0),
           (x - 22, 0, x, 25, x, 64),
           (x, 103, x - 23, 128, c, 128), (c, 128 - t),
           (x - t - 9, 128 - t, x - t, 87, x - t, 64),
           (x - t, 42, x - t - 8, t, c, t),
           (17, t, 14, 128, -c, 128),
           (-x + 22, 128, -x, 103, -x, 64),
           (-x, 25, -x + 23, 0, -c, 0))


def accents(d):
    """Draw the 31 marks from U+0591 through U+05AF in Unicode order."""
    above, below = "heCantAbove", "heCantBelow"
    left, right, before = "heCantLeft", "heCantRight", "heCantBefore"
    t = d.val(23, 40, 51)
    r = d.val(21, 30, 36)
    d.mark(0x0591, below)  # Etnahta
    _cup(d, t, inverted=True)
    d.mark(0x0592, above)  # Segol
    for x, y in ((-49, r), (49, r), (0, 158 - r)):
        d.dot(x, y, r)

    d.mark(0x0593, above)  # Shalshelet
    # Narrow the diagonals to keep five folds open even at ExtraBold.
    half = d.val(40, 48, 54)
    stroke = d.val(13, 18, 22)
    step = (174 - stroke) / 5
    inner = -half + half * stroke / step
    edge = [(-half, 0), (half, step), (half, step + stroke),
            (inner, 2 * step + stroke / 2), (half, 3 * step),
            (half, 3 * step + stroke), (inner, 4 * step + stroke / 2),
            (half, 5 * step)]
    d.draw(*edge, *((-x, 174 - y) for x, y in edge))

    for cp, x in ((0x0594, 0), (0x0595, 43)):  # Zaqef qatan, zaqef gadol
        d.mark(cp, above)
        d.dot(x, r, r)
        d.dot(x, 164 - r, r)
        if x:
            d.box(-55 - t / 2, 0, -55 + t / 2, 164)

    d.mark(0x0596, below)  # Tipeha
    _turn(d, t, up=-1)
    d.mark(0x0597, above)  # Revia
    b = d.val(40, 59, 72)
    d.draw((0, 0), (b, b * 1.16), (0, b * 2.32), (-b, b * 1.16))
    d.mark(0x0598, above)  # Zarqa
    _wave(d)
    d.mark(0x0599, left)  # Pashta
    _turn(d, t, side=-1)

    def angle(direction):
        opening = d.val(35, 59, 74)
        d.draw((61, 0), (61 - opening, 0), (-69, direction * 78),
               (61 - opening, direction * 156), (61, direction * 156),
               (-69 + opening, direction * 78))

    d.mark(0x059A, before)  # Yetiv
    angle(-1)
    d.mark(0x059B, below)  # Tevir
    _turn(d, t, x=9, width=157, side=-1, up=-1)
    d.dot(-52, -39, r)
    for cp, anchor in ((0x059C, above), (0x059D, right)):  # Geresh, geresh muqdam
        d.mark(cp, anchor)
        _turn(d, t)

    narrow = d.val(21, 33, 41)
    d.mark(0x059E, above)  # Gershayim
    for x in (-51, 51):
        _turn(d, narrow, x=x, width=100)
    d.mark(0x059F, above)  # Qarney para
    _telisha(d, -68, 1, paired=True)
    _telisha(d, 68, -1, paired=True)
    d.mark(0x05A0, right)  # Telisha gedola
    _telisha(d, 14, -1)

    d.mark(0x05A1, above)  # Pazer
    w = d.val(64, 78, 88)
    d.draw((-w, 0), (-w, 168), (-w + t, 168), (-w + t, 126),
           (-w + t, 81 + t * .6, -.56 * (w - t), 51 + t, 0, 51 + t),
           (.6 * (w - t), 51 + t, w - t, 81 + t * .6, w - t, 126),
           (w - t, 168), (w, 168), (w, 126),
           (w, 77, .57 * w, 51, 0, 51),
           (-.48 * (w - t), 51, -w + t + 9, 58, -w + t, 72),
           (-w + t, 0))
    d.mark(0x05A2, below)  # Atnah hafukh
    _cup(d, t)
    d.mark(0x05A3, below)  # Munah
    d.draw((60, 0), (60, -156), (-60, -156), (-60, t - 156), (60 - t, t - 156), (60 - t, 0))
    d.mark(0x05A4, below)  # Mahapakh
    angle(-1)
    d.mark(0x05A5, below)  # Merkha
    _turn(d, t, side=-1, up=-1)
    d.mark(0x05A6, below)  # Merkha kefula
    for x in (-51, 51):
        _turn(d, narrow, x=x, width=100, side=-1, up=-1)

    d.mark(0x05A7, below)  # Darga
    t1 = d.val(23, 36, 43)
    d.draw((62, 0), (-62, -32), (-62, -32 - t1 * .5),
           (65 - 1.95 * t1, -126 + .71 * t1), (-62, -158 + t1), (-62, -158),
           (62, -126), (62, -126 + t1 * .5), (-65 + 1.95 * t1, -32 - .71 * t1),
           (62, -t1))
    d.mark(0x05A8, above)  # Qadma
    _turn(d, t, side=-1)
    d.mark(0x05A9, left)  # Telisha qetana
    _telisha(d, -14, 1)
    d.mark(0x05AA, below)  # Yerah ben yomo
    _cup(d, t, tail=False)
    d.mark(0x05AB, above)  # Ole
    angle(1)
    d.mark(0x05AC, above)  # Iluy
    d.draw((60, 156), (60, 0), (-60, 0), (-60, t), (60 - t, t), (60 - t, 156))
    d.mark(0x05AD, before)  # Dehi
    _turn(d, t, up=-1)
    d.mark(0x05AE, left)  # Zinor
    _wave(d)
    d.mark(0x05AF, above)  # Masora circle
    _circle(d, 0, 65, 65, d.val(18, 29, 36))
