"""Arabic vowel marks and their stacking anchors, on Sora's 1000-unit grid."""


def _bars(d, double):
    # Fatha and kasra share one rising stroke with vertical cuts.
    half = d.opt(99, 112, 127)
    rise = d.opt(54, 60, 66)
    h = d.opt(23, 49, 73)
    pitch = h + d.opt(47, 40, 34)
    for y in (0, pitch) if double else (0,):
        d.path((-half, y), (half, y + rise), (half, y + rise + h), (-half, y + h))
    return rise + h + (pitch if double else 0)


def _damma(d, double):
    # A small waw with an open return under the eye. Widen the tail to
    # accommodate the second hook of dammatan without shrinking the counter.
    r = d.opt(65, 78, 93)
    s = d.opt(22, 42, 58)
    h = d.opt(22, 44, 62)
    top = d.opt(191, 217, 250)
    y = top - r
    right = d.opt(126, 143, 168) if double else d.opt(102, 116, 134)
    c = right - r
    left = -right + (44 if double else 0)
    eye = [(left + 108, 9, right, y * .32, right, y),
           (right, y + r * .58, c + r * .58, top, c, top),
           (c - r * .58, top, c - r, y + r * .58, c - r, y),
           (c - r, y - r * .47, c - r * .65, y - r * .74, c - r * .16, y - r * .81)]
    if double:
        hook = c - r - d.opt(30, 27, 23)
        mid = h + 29
        high = top - 42
        d.path((left, 0), *eye,
               (c - r * .53, h + 28, hook + 18, h + 19, hook - 8, h + 14),
               (hook - 3, h + 20, hook, mid - 8, hook, mid),
               (hook, high - 27, hook - 34, high, -right + 23, high),
               (-right, high), (-right, high - h), (-right + 23, high - h),
               (hook - s - 16, high - h, hook - s, mid + 15, hook - s, mid),
               (hook - s, mid - 16, left + 6, h + 5, left, h))
    else:
        d.path((left, 0), *eye, (c - r * .64, h + 13, left + 36, h + 4, left, h))
    d.oval(c, y, r - s, r - s, counter=True)
    return top


def _shadda(d):
    # Two round cups with a shared stem and staggered, level terminals.
    s = d.opt(22, 44, 62)
    h = d.opt(21, 41, 57)
    pitch = d.opt(89, 106, 122)
    top = d.opt(139, 164, 190)
    a, b = (pitch + s) / 2, (pitch - s) / 2
    mid = pitch / 2
    y = a + 9
    tip = y * .66
    right = pitch + s / 2
    d.path((-right, top - 29), (-right, y),
           (-right, y - a * .74, -mid - a * .62, 0, -mid, 0),
           (-mid * .47, 0, -s * .17, tip * .42, 0, tip),
           (s * .16, tip * .42 + 14, mid * .42, 14, mid, 14),
           (mid + a * .62, 14, right, y + 14 - a * .74, right, y + 14),
           (right, top), (right - s, top), (right - s, y + 14),
           (right - s, h + 14 + b * .39, mid + b * .66, h + 14, mid, h + 14),
           (mid - b * .66, h + 14, s / 2, h + 14 + b * .39, s / 2, y + 14),
           (s / 2, top - 14), (-s / 2, top - 14), (-s / 2, y),
           (-s / 2, h + b * .39, -mid + b * .66, h, -mid, h),
           (-mid - b * .66, h, s - right, h + b * .39, s - right, y),
           (s - right, top - 29))
    return top


def extend(font, weight, italic):
    from .arabic import Drawing, _hamza, _madda

    for cp in (*range(0x064B, 0x0656), 0x0670):
        d = Drawing(font, weight, italic, f"uni{cp:04X}", cp)
        d.categories[d.glyph.name] = "mark"
        d.glyph.width = 0
        if cp in (0x064B, 0x064D, 0x064E, 0x0650):
            height = _bars(d, cp in (0x064B, 0x064D))
        elif cp in (0x064C, 0x064F):
            height = _damma(d, cp == 0x064C)
        elif cp == 0x0651:
            height = _shadda(d)
        elif cp == 0x0652:  # Sukun
            r, s = d.opt(73, 89, 105), d.opt(22, 44, 63)
            d.oval(0, r, r * 1.04, r)
            d.oval(0, r, r * 1.04 - s, r - s, counter=True)
            height = 2 * r
        elif cp == 0x0653:
            height = _madda(d, 0, 0)
        elif cp in (0x0654, 0x0655):
            height = _hamza(d, 0, 0)
        else:  # Superscript alef
            half, height = d.opt(12, 25, 37), d.opt(166, 191, 214)
            d.rect(-half, 0, half, height)

        if cp in (0x064D, 0x0650, 0x0655):
            d.glyph.move((round(-d.skew * height), -height))
            d.anchor("_arabBottom", 0, 0)
            d.anchor("arabBottom", 0, -height - 32)
        else:
            d.anchor("_arabTop", 0, 0)
            d.anchor("arabTop", 0, height + 32)
