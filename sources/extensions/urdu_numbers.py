"""Urdu numerals and punctuation on Sora's 730-unit lining figure grid."""

from .finance import _Sign


def _four(d):
    # Two arches meet above the stem, with a level cut at the right shoulder.
    c = d.width(552, 592, 660) / 2
    r = d.opt(208, 246, 294)
    left, right = c - r, c + r
    s, h = d.opt(32, 94, 160), d.opt(30, 82, 139)
    x = left + .70 * r
    y = d.opt(594, 566, 551)
    foot = left + d.opt(132, 121, 110)
    dip = d.opt(473, 451, 413)
    join = left + 1.35 * r
    a, b = join - s / 2, join + s / 2
    outer = d.opt(553, 598, 613)
    d.path((foot, 0), (foot + s, 0),
           (left + s + 44, 337, left + s, y - 87, left + s, y),
           (left + s, y + .64 * (744 - h - y), x - .55 * (x - left - s), 744 - h, x, 744 - h),
           (x + .62 * (a - x), 744 - h, a, dip + 117, a, dip),
           (b, dip),
           (b, dip + 129, right - .72 * (right - b), 730 - h, right, 730 - h),
           (right, 730),
           (right - .55 * (right - join), 730, join + 35, 687, join, outer),
           (join - 32, 687, x + .4 * r, 744, x, 744),
           (x - .4 * r, 744, left, 684, left, y),
           (left, y - 95, left + 44, 337, foot, 0))


def _five(d):
    # Inverted heart. Keep both lobes open as the central spur gets heavier.
    c = d.width(602, 635, 683) / 2
    r = d.opt(228, 265, 300)
    s, h = d.opt(32, 94, 159), d.opt(30, 82, 133)
    floor = d.opt(-16, -18, -20)
    apex = d.opt(17, 45, 73)
    notch, shoulder = d.opt(57, 45, 34), d.opt(183, 199, 220)
    d.path((c, notch),
           (c + 24, 10, c + .3 * r, floor, c + .52 * r, floor),
           (c + .84 * r, floor, c + r, 64, c + r, shoulder),
           (c + r, 408, c + .67 * r, 586, c + apex, 730),
           (c - apex, 730),
           (c - .67 * r, 586, c - r, 408, c - r, shoulder),
           (c - r, 64, c - .84 * r, floor, c - .52 * r, floor),
           (c - .3 * r, floor, c - 24, 10, c, notch))
    inside = r - s
    spur = d.opt(15, 38, 55)
    tip, bottom = d.opt(690, 622, 568), floor + h
    d.path((c, tip),
           (c + .69 * inside, tip - 154, c + inside, 377, c + inside, shoulder),
           (c + inside, bottom + 56, c + .83 * inside, bottom, c + .56 * inside, bottom),
           (c + .37 * inside, bottom, c + spur, bottom + 34, c + spur, 211),
           (c - spur, 211),
           (c - spur, bottom + 34, c - .37 * inside, bottom, c - .56 * inside, bottom),
           (c - .83 * inside, bottom, c - inside, bottom + 56, c - inside, shoulder),
           (c - inside, 377, c - .69 * inside, tip - 154, c, tip))


def _six(d):
    c = d.width(526, 563, 610) / 2
    r = d.opt(192, 229, 269)
    s, h = d.opt(32, 94, 168), d.opt(30, 84, 146)
    x = c + r - 74
    d.path((c + r - s, 0), (c + r, 0),
           (c + r - 41, 277, x + 16, 513, x, 730),
           (x - 124, 712, c - r + 121, 712, c - r, 730),
           (c - r, 730 - h),
           (c - r + 82, 715 - h, x - s - 68, 715 - h, x - s + 8, 722 - h),
           (x - s + 24, 443, c + r - s - 40, 267, c + r - s, 0))


def _seven(d):
    c = d.width(564, 601, 646) / 2
    r = d.opt(208, 250, 290)
    s, h = d.opt(32, 94, 165), d.opt(30, 84, 144)
    top = c + r - d.opt(45, 25, 5)
    bend = d.opt(199, 221, 240)
    start = c - r
    diagonal = d.opt(42, 120, 207)
    d.path((c + r, 0), (c + r, h), (c - 27, h),
           (start + s + 35, h, start + s, h + 34, start + s, bend),
           (start + s, bend + 129, top - 130, 557, top, 730),
           (top - diagonal, 730),
           (top - diagonal - 130, 557, start, bend + 129 + s * .23, start, bend),
           (start, 78, start + 68, 0, c - 27, 0))


def _date_separator(d):
    c = d.width(384, 408, 440) / 2
    s = d.opt(36, 102, 179)
    d.path((c - 114 - s / 2, -44), (c - 114 + s / 2, -44),
           (c + 114 + s / 2, 394), (c + 114 - s / 2, 394))


def _full_stop(d):
    c = d.width(444, 458, 482) / 2
    r = d.opt(141, 165, 198)
    d.rule(c - r, 28, c + r, 28 + d.opt(36, 88, 155))


_FORMS = {4: _four, 5: _five, 6: _six, 7: _seven}


def extend(font, weight, italic):
    """Add Eastern digits to one master after arabic_figures.extend.

    U+06F0–06F9 use Urdu forms by default, including in untagged number
    runs. Six shapes share the Arabic-Indic outlines at both widths.
    """
    rules = []
    for index in range(10):
        code = 0x06F0 + index
        name = f"uni{code:04X}"
        for suffix in ("", ".tnum"):
            glyph = font.newGlyph(name + suffix)
            if not suffix:
                glyph.unicodes = [code]
            if index in _FORMS:
                _FORMS[index](_Sign(font, glyph, weight, italic, bool(suffix)))
            else:
                base = f"uni{0x0660 + index:04X}" + suffix
                glyph.width = font[base].width
                glyph.getPen().addComponent(base, (1, 0, 0, 1, 0, 0))
        rules.append(f"sub {name} by {name}.tnum;")
    for code, draw in ((0x060D, _date_separator), (0x06D4, _full_stop)):
        glyph = font.newGlyph(f"uni{code:04X}")
        glyph.unicodes = [code]
        draw(_Sign(font, glyph, weight, italic, False))
    font.features.text = font.features.text.replace("} tnum;", "\n".join(rules) + "\n} tnum;", 1)
