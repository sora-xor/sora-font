"""Small master corrections and compatible outlines for the core family."""

from copy import deepcopy
from math import radians, tan


def _sharp_s(font, weight, italic):
    """An open capital eszett with a straight diagonal and a full lower bowl.

    The original glyph duplicates two full-width S outlines. Use the stem
    and left bearing of H, and space the new capital like B.
    """
    glyph = font["Germandbls"]
    glyph.clearContours()
    index = {100: 0, 400: 1, 800: 2}[weight]
    stem = font["H"].contours[1]
    width = font["B"].width + (24, 28, 48)[index]
    left = (font["H"].width - (550, 592, 650)[index]) / 2
    inside = left + stem[1].x - stem[0].x
    glyph.width = width
    lean = tan(radians(9)) if italic else 0
    pen = glyph.getPen()

    def pt(x, y):
        if isinstance(x, tuple):
            x = x[index]
        if isinstance(y, tuple):
            y = y[index]
        return round(x + (y - 365) * lean), y

    # Values in each triple are for Thin, Regular and ExtraBold.
    pen.moveTo(pt(left, 0))
    pen.lineTo(pt(inside, 0))
    pen.lineTo(pt(inside, (498, 486, 474)))
    pen.curveTo(pt(inside, (645, 601, 546)), pt((239, 263, 293), (715, 659, 588)),
                pt((372, 380, 376), (715, 659, 588)))
    pen.curveTo(pt((447, 431, 417), (715, 659, 588)), pt((507, 478, 453), (693, 646, 576)),
                pt((553, 508, 476), (654, 619, 559)))
    pen.lineTo(pt((335, 320, 313), (410, 402, 382)))
    pen.lineTo(pt((335, 320, 313), (387, 343, 285)))
    pen.lineTo(pt((370, 367, 367), (387, 343, 285)))
    pen.curveTo(pt((514, 492, 445), (387, 343, 285)), pt((585, 547, 485), (315, 286, 263)),
                pt((585, 547, 485), (198, 211, 209)))
    pen.curveTo(pt((585, 547, 485), (74, 119, 162)), pt((500, 481, 451), (16, 75, 141)),
                pt((375, 372, 385), (16, 75, 141)))
    pen.curveTo(pt((324, 330, 362), (16, 75, 141)), pt((281, 295, 343), (24, 79, 144)),
                pt((243, 273, 324), (38, 86, 149)))
    pen.lineTo(pt((243, 273, 324), (6, 0, -11)))
    pen.curveTo(pt((285, 304, 346), (-8, -9, -17)), pt((331, 345, 379), (-14, -16, -20)),
                pt((375, 389, 414), (-14, -16, -20)))
    pen.curveTo(pt((524, 549, 575), (-14, -16, -20)), pt((617, 647, 675), (62, 62, 57)),
                pt((617, 647, 675), (198, 211, 208)))
    pen.curveTo(pt((617, 647, 675), (322, 327, 306)), pt((539, 566, 615), (403, 403, 382)),
                pt((377, 437, 515), (415, 416, 415)))
    pen.lineTo(pt((596, 627, 692), (654, 632, 614)))
    pen.curveTo(pt((548, 575, 626), (712, 706, 709)), pt((467, 488, 531), (745, 746, 750)),
                pt((372, 380, 376), (745, 746, 750)))
    pen.curveTo(pt((224, 211, 181), (745, 746, 750)), pt(left, (658, 645, 649)),
                pt(left, (498, 486, 474)))
    pen.closePath()
    for members in font.groups.values():
        if glyph.name in members:
            members.remove(glyph.name)
        if "B" in members:
            members.append(glyph.name)
    for anchor in glyph.anchors:
        anchor.x = round(width / 2 + (anchor.y - 365) * lean)


def _asterisk(font):
    # Preserve the original three separated chevrons as a stylistic alternate.
    # The text form continues the inward edges until adjacent arms meet.
    star = font["asterisk"]
    alt = font.newGlyph("asterisk.salt")
    alt.width = star.width
    alt.contours = deepcopy(star.contours)
    star.clearContours()
    pen = star.getPen()
    for i, arm in enumerate(alt.contours):
        for j, point in enumerate(arm.points[:6]):
            draw = pen.moveTo if i == j == 0 else pen.lineTo
            draw((round(point.x), round(point.y)))
        a, b = arm[5], arm[6]
        adjacent = alt.contours[(i + 1) % 3]
        c, d = adjacent[0], adjacent[7]
        u, v = b.x - a.x, b.y - a.y
        x, y = d.x - c.x, d.y - c.y
        t = ((c.x - a.x) * y - (c.y - a.y) * x) / (u * y - v * x)
        pen.lineTo((round(a.x + t * u), round(a.y + t * v)))
    pen.closePath()
    font.features.text = font.features.text.replace(
        "sub seven by seven.salt;", "sub seven by seven.salt;\nsub asterisk by asterisk.salt;"
    )


def _comparisons(font, italic):
    # Three overlapping rectangles formerly left pinholes in ExtraLight.
    # Join the diagonals along the inside edge of the original bridge.
    for name in ("less", "greater", "lessequal", "greaterequal"):
        glyph = font[name]
        first, second, bridge = glyph.contours[-3:]
        lean = tan(radians(9)) if italic else 0

        def x(p):
            return p.x - lean * p.y

        # Classify the four ends on the open side and the two outer corners.
        direction = 1 if name.startswith("less") else -1
        pts = sorted([*first, *second], key=lambda p: direction * x(p))
        bottom, top = sorted(pts[:4], key=lambda p: p.y)[::3]
        a, b, c, d = sorted(pts[4:], key=lambda p: p.y)
        knee = max(bridge, key=lambda p: direction * x(p))
        middle = sum(p.y for p in bridge) / 4
        # Preserve the slope of each inside edge up to the join.
        inner_lo, inner_hi = sorted(pts[:4], key=lambda p: p.y)[1:3]
        def inner(edge, tip):
            y = edge.y + (tip.y - edge.y) * (x(knee) - x(edge)) / (x(tip) - x(edge))
            return round(y)
        low = min(inner(b, inner_hi), round(middle - 6))
        high = max(inner(c, inner_lo), round(middle + 6))
        for contour in (first, second, bridge):
            glyph.contours.remove(contour)
        coords = [(round(p.x), round(p.y)) for p in (a, bottom, top, d, c)]
        coords += [(round(x(knee) + y * lean), y) for y in (high, low)]
        coords.append((round(b.x), round(b.y)))
        if direction == 1:
            coords.reverse()
        pen = glyph.getPen()
        pen.moveTo(coords[0])
        for xy in coords[1:]:
            pen.lineTo(xy)
        pen.closePath()


def extend(masters, italic):
    for weight, font in masters.items():
        # Discretionary line breaks belong to layout engines. Sora keeps its
        # ordinary hyphen, including the case-sensitive alternate.
        del font["softhyphen"]
        font.glyphOrder = [n for n in font.glyphOrder if n != "softhyphen"]
        for members in font.groups.values():
            if "softhyphen" in members:
                members.remove("softhyphen")
        if weight == 400:
            _align_terminals(font)
        _sharp_s(font, weight, italic)
        _asterisk(font)
        _comparisons(font, italic)


def _align_terminals(font):
    """Set flat terminals on the Regular master's alignment zones.

    Only move on-curve ends within two units. Keep the direction of adjoining
    handles, and retain the larger overshoots of round letters.
    """
    for name in ("u", "ordfeminine", "six", "nine", "questiondown", "braceleft", "braceright",
                 "riel-khmer", "riel-khmer.tnum", "sterling", "sterling.tnum", "dollar.tnum",
                 "ampersand", "commaturnedabovecomb.case"):
        zones = (0, font.info.xHeight) if name == "u" else (0, font.info.capHeight, 970)
        for contour in font[name].contours:
            for i, point in enumerate(contour):
                if not point.type:
                    continue
                target = min(zones, key=lambda y: abs(point.y - y))
                delta = target - point.y
                if 0 < abs(delta) <= 2:
                    point.y = target
                    for handle in (contour[i - 1], contour[(i + 1) % len(contour)]):
                        if handle.type is None:
                            handle.y += delta
    # The low quotes and the denominator reuse much higher base drawings.
    # Align their terminals by changing the offset, leaving the originals intact.
    for name, delta in (("quotesinglbase", -3), ("quotedblbase", -3), ("nine.dnom", -2)):
        font[name].move((0, delta))


def align_quadratics(font):
    """Fit implied on-curve joins introduced by cubic-to-quadratic conversion.

    Two consecutive off-curve points define a join at their midpoint. Keep
    end tangents intact and correct the midpoint without adding points or
    changing variation indices. Limit this to the reviewed Sora curves.
    """
    glyf = font["glyf"]
    for name in ("eth", "g", "j", "s", "f.salt", "f_f_j", "f_j", "f_f.salt", "f_f_j.salt",
                 "f_f_l.salt", "f_j.salt", "fi.salt", "fl.salt", "ordfeminine", "quoteright", "uni17DB",
                 "uni17DB.tnum", "uni0437", "uni0499"):
        glyph = glyf[name]
        points = glyph.coordinates
        zones = (0, 730, 534) if name in ("g", "s") else (0, 730)
        start = 0
        for end in glyph.endPtsOfContours:
            for i in range(start, end):
                if (glyph.flags[i] | glyph.flags[i + 1]) & 1:
                    continue
                y = (points[i][1] + points[i + 1][1]) / 2
                target = min(zones, key=lambda z: abs(y - z))
                if not 0 < abs(target - y) <= 2:
                    continue
                # Preserve the horizontal tangent at an adjacent extremum.
                a = i - 1 if i > start else end
                b = i + 2 if i + 1 < end else start
                move = [i, i + 1]
                if glyph.flags[a] & 1 and points[a][1] == points[i][1]:
                    move = [i + 1]
                elif glyph.flags[b] & 1 and points[b][1] == points[i + 1][1]:
                    move = [i]
                change = int(2 * (target - y))
                for j in move:
                    x, old = points[j]
                    delta = change if len(move) == 1 else change // 2 if j == i else change - change // 2
                    points[j] = x, old + delta
            start = end + 1
        glyph.recalcBounds(glyf)
