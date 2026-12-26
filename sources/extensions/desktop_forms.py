"""Static text alternates for Sora Devanagari and Thai.

Use a compiled static TrueType on the 1000 UPM grid. New outlines omit the
old point hints. Other glyphs retain their hints. Advances and GPOS stay fixed.
"""

from math import radians, tan

import pathops
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen


def _path(first, *segments):
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo(first)
    for seg in segments:
        if len(seg) == 2:
            pen.lineTo(seg)
        elif len(seg) == 4:
            pen.qCurveTo(seg[:2], seg[2:])
        else:
            pen.curveTo(seg[:2], seg[2:4], seg[4:])
    pen.closePath()
    return p


def _oval(x, y, a, b):
    p = pathops.Path()
    # Paired quadratic arcs as in Sora's punctuation.
    k, h = 0.414214 * a, 0.414214 * b
    pen = p.getPen()
    pen.moveTo((x, y + b))
    pen.qCurveTo((x + k, y + b), (x + a, y + h), (x + a, y))
    pen.qCurveTo((x + a, y - h), (x + k, y - b), (x, y - b))
    pen.qCurveTo((x - k, y - b), (x - a, y - h), (x - a, y))
    pen.qCurveTo((x - a, y + h), (x - k, y + b), (x, y + b))
    pen.closePath()
    return p


def _union(p, other):
    return pathops.op(p, other, pathops.PathOp.UNION)


def _remove(p, other):
    return pathops.op(p, other, pathops.PathOp.DIFFERENCE)


class _Alternates:
    def __init__(self, font):
        self.font = font
        self.cmap = font.getBestCmap()
        self.glyf = font["glyf"]
        self.italic = tan(radians(-font["post"].italicAngle))
        self.weight = font["OS/2"].usWeightClass

    def val(self, thin, regular, heavy):
        w = self.weight
        if w <= 400:
            return thin + (regular - thin) * (w - 100) / 300
        return regular + (heavy - regular) * (w - 400) / 400

    def source(self, ch, suffix=""):
        self.name = self.cmap[ord(ch)] + suffix
        glyph = self.glyf[self.name]
        p = pathops.Path()
        glyph.draw(p.getPen(), self.glyf)
        return p.transform(1, 0, -self.italic, 1, self.italic * 365, 0)

    def install(self, p):
        p = p.transform(1, 0, self.italic, 1, -self.italic * 365, 0)
        p.simplify(clockwise=True)
        pen = TTGlyphPen(None)
        p.draw(Cu2QuPen(pen, 0.55))
        glyph = pen.glyph(dropImpliedOnCurves=True)
        # Very short segments at an intersection can round to zero. Fold
        # repeated points into a single endpoint on the final integer grid.
        start = 0
        points, flags, ends = [], bytearray(), []
        for end in glyph.endPtsOfContours:
            part = []
            for i in range(start, end + 1):
                xy = glyph.coordinates[i]
                if part and part[-1][0] == xy:
                    part[-1] = (xy, 1)
                else:
                    part.append((xy, glyph.flags[i]))
            if part[0][0] == part[-1][0]:
                part.pop()
                part[0] = (part[0][0], 1)
            assert len(part) > 2
            for xy, flag in part:
                points.append(xy)
                flags.append(flag)
            ends.append(len(points) - 1)
            start = end + 1
        glyph.coordinates = type(glyph.coordinates)(points)
        glyph.flags = flags
        glyph.endPtsOfContours = ends
        glyph.recalcBounds(self.glyf)
        self.glyf[self.name] = glyph
        self.font["hmtx"][self.name] = self.font["hmtx"][self.name][0], glyph.xMin

    def visarga(self):
        # Two free dots, as in the traditional form without a headline.
        p = self.source("ः")
        parts = sorted(p.contours, key=lambda c: c.bounds[1])
        first, second = parts[:2]
        first.addPath(second)
        self.install(first)

    def bowls(self):
        # Complete the arc of the inner bowl into the stem in kha and khha,
        # and into the upper right of the crossed bowl in bba.
        v = self.val
        for ch in "खख़ॿ":
            p = self.source(ch)
            if ch != "ॿ":
                x, y = v(519, 559, 589), v(478, 467, 458)
                stem = v(634, 676, 692)
                inside = v(449, 393, 343)
                drop = v(32, 26, 15)
            else:
                x, y = v(255, 273, 265), v(483, 475, 454)
                stem = v(395, 417, 418)
                inside = v(453, 401, 334)
                drop = v(42, 37, 26)
            r = stem + v(14, 28, 36)
            bowl = _path(
                (x, y),
                (stem - 32, y, r, y - drop),
                (r, inside - drop),
                (stem - 32, inside, x, inside),
                (x, y),
            )
            self.install(_union(p, bowl))

    def cha(self):
        # The descending stroke curls through a teardrop eye into the
        # bowl. Keep the original shoulder, left terminals and headline.
        p = self.source("छ")
        v = self.val
        segs = list(p.segments)
        # The return from the bottom bowl, then the rise to the headline.
        lower = next(
            i
            for i, (op, pts) in enumerate(segs)
            if op == "qCurveTo" and 275 < pts[-1][0] < 390 and 10 < pts[-1][1] < 135
        )
        upper = next(
            i for i, (op, pts) in enumerate(segs) if i > lower and op == "lineTo" and pts[0][1] > 450
        )
        x0, y0 = segs[lower][1][-1]
        x1, y1 = segs[upper - 1][1][-1]
        r, z = v(587, 567, 554), v(202, 178, 170)
        l, m = v(360, 363, 382), v(366, 342, 313)
        body = pathops.Path()
        pen = body.getPen()
        for op, pts in segs[: lower + 1]:
            getattr(pen, op)(*pts)
        pen.qCurveTo((r - (r - x0) * 0.31, y0), (r, z))
        pen.qCurveTo((l, z + (m - z) * 0.09), (l, m))
        pen.qCurveTo((l, y1 - (y1 - m) * 0.16), (x1, y1))
        for op, pts in segs[upper:]:
            getattr(pen, op)(*pts)
        # The counter has a rounded upper side and narrows to the join.
        x, y = v(492, 520, 576), v(458, 406, 344)
        l, r = v(393, 453, 534), v(607, 601, 625)
        low = v(232, 251, 252)
        m = v(368, 345, 308)
        hole = _path((x, y), (r, y, r, m - 18), (r, low + 36, r - 12, low), (l, low + 14, l, m), (l, y, x, y))
        self.install(_remove(body, hole))

    def one(self, suffix):
        # Keep the lower turn and flat foot. The top enters as an open
        # curve, cut diagonally above the descending arm.
        p = self.source("१", suffix)
        v = self.val
        origin = p.bounds[0] - v(77, 63, 49)
        l, y = v(81, 63, 49), v(495, 481, 467)
        a, b = v(114, 154, 208), v(495, 480, 450)
        c = v(226, 235, 262)
        r = v(336, 312, 316)
        top = v(597, 552, 498)
        ry = v(492, 477, 449)
        # Trace the existing outside of the right stroke up to the left elbow.
        outer = next(p.contours)
        new = pathops.Path()
        pen = new.getPen()
        for op, pts in outer.segments:
            getattr(pen, op)(*pts)
            if op == "lineTo" and pts[0][0] - origin < 100 and 245 < pts[0][1] < 290:
                break
        else:
            raise ValueError(f"No left elbow in {self.name}")
        x = lambda j: j + origin
        pen.lineTo((x(v(249, 253, 270)), v(362, 377, 384)))
        pen.qCurveTo((x(r), v(420, 421, 416)), (x(r), ry))
        pen.qCurveTo((x(r), top), (x(c), top))
        pen.qCurveTo((x(a), top), (x(a), b))
        pen.qCurveTo((x(a), v(428, 441, 425)), (x(v(185, 199, 231)), v(393, 414, 415)))
        pen.lineTo((x(v(162, 141, 106)), v(371, 362, 363)))
        pen.qCurveTo((x(l), v(415, 409, 404)), (x(l), y))
        pen.qCurveTo((x(l), 626), next(outer.segments)[1][0])
        pen.closePath()
        self.install(new)

    def than(self, suffix):
        # Retain the crown of tho than. The loop at the left becomes the
        # entry of the downstroke. Its detachable base has two turned ends.
        p = self.source("ฐ", suffix)
        v = self.val
        head = next(p.contours)
        # Start the stroke with a full loop. Retain the baseline, right
        # stem, bowl and flag, including the alternate for lower vowels.
        segs = list(head.segments)
        l, r = segs[0][1][0][0], segs[4][1][0][0]
        x, y = v(135, 135, 148), v(221, 229, 230)
        a, b = v(75, 93, 105), v(69, 84, 92)
        left = x - a
        head = pathops.Path()
        pen = head.getPen()
        pen.moveTo(segs[0][1][0])
        pen.lineTo((l, y - b + v(9, 3, 1)))
        pen.qCurveTo((left, y - b), (left, y))
        pen.qCurveTo((left, y + b), (x, y + b))
        pen.qCurveTo((r, y + b), (r, y))
        for op, pts in segs[5:]:
            getattr(pen, op)(*pts)
        head = _remove(head, _oval(x, y, v(48, 45, 37), v(43, 39, 34)))
        if not suffix:
            # Looped ends with a low crook and a diagonal upstroke.
            left, right = v(122, 128, 136), v(416, 441, 468)
            a, b = v(64, 76, 91), v(61, 72, 84)
            y = v(-134, -132, -130)
            inner = v(40, 35, 32)
            m = (left + right) / 2
            t = v(30, 67, 97)
            high, low = y + v(57, 53, 48), y - v(57, 65, 74)
            desc = _path(
                (left + 14, high - 8),
                (left + 70, high + 4, m - 68, high - 6, m - 32, low + t),
                (m + 24, high + 1),
                (right - 15, low + t + 3),
                (right - 27, low),
                (m + 24, high - t),
                (m - 28, low - 2),
                (m - 48, low - 2),
                (m - 86, high - t, left + 70, high - t, left + 14, high - t - 8),
            )
            for i in (left, right):
                desc = _union(desc, _oval(i, y, a, b))
                desc = _remove(desc, _oval(i, y, inner, inner - 3))
            head.addPath(desc)
        self.install(head)

    def fongman(self):
        p = self.source("๏")
        inner = min(p.contours, key=lambda c: c.area)
        l, b, r, t = inner.bounds
        a = self.val(58, 50, 37)
        self.install(_remove(p, _oval((l + r) / 2, (t + b) / 2, a, a)))

    def five(self, suffix):
        # Repeat the upper eye on the inward curl, keeping the baseline foot.
        p = self.source("๕", suffix)
        v = self.val
        dx = p.bounds[0] - v(73, 62, 46)
        outer, hole = p.contours
        segs = list(outer.segments)
        last = next(
            i
            for i, (op, pts) in enumerate(segs)
            if op == "lineTo" and 15 < pts[0][1] < 135 and pts[0][0] - dx < 415
        )
        a, b = segs[last][1][0]
        right, base = segs[-3][1][0]
        x = dx + v(421, 419, 422)
        y = v(182, 198, 216)
        l = dx + v(336, 315, 305)
        r = dx + v(506, 519, 538)
        top = v(249, 279, 297)
        bottom = v(114, 115, 135)
        p = pathops.Path()
        pen = p.getPen()
        for op, pts in segs[: last + 1]:
            getattr(pen, op)(*pts)
        pen.qCurveTo((l, b + (y - b) * 0.17), (l, y))
        pen.qCurveTo((l, top), (x, top))
        pen.qCurveTo((r, top), (r, y))
        pen.qCurveTo((r, bottom), (x, bottom))
        # Join the underside of the loop to the foot with a concave arc.
        foot = dx + v(372, 398, 410)
        pen.qCurveTo((foot, bottom), (foot, (bottom + base) / 2))
        pen.qCurveTo((foot, base), (right - 12, base))
        pen.lineTo((right, base))
        pen.lineTo(segs[-2][1][0])
        pen.closePath()
        p = _remove(p, hole)
        p = _remove(p, _oval(x, y, v(54, 45, 36), v(43, 39, 31)))
        self.install(p)


def apply(font):
    """Replace nine drawings and their tabular and contextual variants."""
    if "glyf" not in font or "fvar" in font or font["head"].unitsPerEm != 1000:
        raise ValueError("Expected a static Sora TrueType")
    a = _Alternates(font)
    a.visarga()
    a.bowls()
    a.cha()
    a.fongman()
    for suffix in ("", ".tnum"):
        a.one(suffix)
        a.five(suffix)
    for suffix in ("", ".less"):
        a.than(suffix)
