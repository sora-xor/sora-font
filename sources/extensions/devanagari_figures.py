"""Devanagari figures and their tabular and regional forms."""

from copy import deepcopy


# Space the narrow १ and ९ more closely than the spreading ४ and ७.
# Use the same advances for both styles, including localized Nepali forms.
_WIDTHS = (
    (536, 546, 588), (446, 470, 534), (510, 526, 580), (506, 522, 578),
    (544, 562, 608), (540, 568, 628), (532, 546, 592), (574, 586, 632),
    (510, 530, 592), (464, 494, 560),
)
_NEP_WIDTHS = {5: (496, 526, 578), 8: (550, 570, 610), 9: (538, 560, 608)}


def _zero(font, glyph, i, skew):
    # ० sits midway up the body. Fit Sora's o and its counter separately
    # so that reducing the diameter doesn't also reduce the stroke weight.
    w, h = (392, 432, 504)[i], (376, 406, 454)[i]
    stem, bar = (31, 92, 164)[i], (29, 79, 132)[i]
    glyph.clearContours()
    for j, contour in enumerate(deepcopy(font["o"].contours)):
        xs = [p.x - skew * (p.y - 365) for p in contour]
        ys = [p.y for p in contour]
        left, bottom = min(xs), min(ys)
        width, height = max(xs) - left, max(ys) - bottom
        for p, x, y in zip(contour, xs, ys):
            p.x = glyph.width / 2 + ((x - left) / width - .5) * (w - 2*j*stem)
            p.y = 320 + ((y - bottom) / height - .5) * (h - 2*j*bar)
        glyph.appendContour(contour)


def _shoulder(curve, tension):
    # From a horizontal tangent to a vertical one, as in Sora o.
    top, a, b, side = curve
    a.x = top.x + tension * (side.x - top.x)
    b.y = side.y + .52 * (top.y - side.y)


def _refine(glyph, digit, i):
    c = glyph[0]
    if digit in (1, 9):
        # Mirror the broad shoulders about each loop, leaving its diagonal
        # join and the two distinctive lower strokes intact.
        outer, inner = (0, 13) if digit == 1 else (7, 34)
        for top, tension in ((outer, .63), (inner, .60)):
            for step in (1, -1):
                _shoulder([c[top + step*k] for k in range(4)], tension)
    elif digit in (2, 3, 6):
        # Square-cut terminals, including the shorter middle arms of ३, ६.
        arms = {2: [(0, 27)], 3: [(0, 0), (0, 10)], 6: [(0, 10), (1, 17)]}
        for contour, index in arms[digit]:
            a, b = glyph[contour][index:index + 2]
            a.x = b.x = (a.x + b.x) / 2
    elif digit == 4:
        c[20].y = c[21].y = c[47].y = c[48].y = 616
        _shoulder(c[34:38], .64)
        _shoulder(c[31:35][::-1], .64)
    elif digit == 5:
        c[0].y = c[1].y = 0
    elif digit == 7:
        c[28].y = c[29].y = 616
        # Keep the eye open towards ExtraBold, and run the return stroke
        # into the right stem even at the lightest weight.
        space = (0, 5, 15)[i]
        for p in c[12:15]:
            p.x -= space
        for p in c[18:21]:
            p.x += space
        c[9].x = c[10].x = (c[0].x + c[19].x) / 2
    elif digit == 8:
        _shoulder(c[7:11], .62)
        _shoulder([c[0], c[-1], c[-2], c[-3]], .64)


def _regional(glyph, digit):
    c = glyph[0]
    if digit == 5:
        c[18].y = c[19].y = glyph[1][11].y = glyph[1][12].y = 616
    elif digit == 8:
        # Trim the turnbacks where the two curves meet the bar of Nepali ८.
        c[14].y = c[19].y = c[21].y = c[16].y
        del c[20], c[15]
    elif digit == 9:
        c[9].y = c[10].y = 616


def draw(font, weight, skew, digits):
    i = (100, 400, 800).index(weight)
    for digit, name in enumerate(digits):
        for variant in (name, name + ".NEP"):
            if variant not in font:
                continue
            glyph = font[variant]
            for contour in glyph:
                for p in contour:
                    p.x -= skew * (p.y - 365)
            if variant != name:
                _regional(glyph, digit)
            elif digit == 0:
                _zero(font, glyph, i, skew)
            else:
                _refine(glyph, digit, i)

            # Use identical shapes for tables, centred in the Latin column.
            bounds = glyph.getBounds(font)
            glyph.width = (_WIDTHS if variant == name else _NEP_WIDTHS)[digit][i]
            tabular = glyph.copy(name=variant + ".tnum")
            tabular.unicodes = []
            tabular.width = font["zero.tnum"].width
            for g in (glyph, tabular):
                dx = (g.width - bounds.xMin - bounds.xMax) / 2
                for contour in g:
                    for p in contour:
                        p.x = round(p.x + dx + skew * (p.y - 365))
                        p.y = round(p.y)
                for anchor in g.anchors:
                    anchor.x = round(anchor.x + dx)
            font.addGlyph(tabular)
