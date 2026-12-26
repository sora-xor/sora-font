"""Archaic Cuneiform Numerals, U+12550–12686.

Draw the impressions once per series at their natural size. In the Unicode
chart the larger groups are reduced to fit individual cells. In running text
a group of nine should use the same stylus as a single impression.
https://www.unicode.org/Public/18.0.0/charts/nameslist/12550/
For the two sizes of round stylus, the single flat stylus and attested
stacking alternatives see Leroy, Pandey & Tinney, L2/24-210R §§5–6.
"""

from math import hypot, radians

from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.roundingPen import RoundingPen
from fontTools.pens.transformPen import TransformPen


class _Stylus:
    """Local coordinates, with 100 units to a small round impression."""

    def __init__(self, pen, index):
        self.pen = pen
        self.index = index
        self.stroke = (7, 13, 19)[index]
        self.dot = (39, 45, 50)[index]

    def at(self, x=0, y=0, angle=0):
        move = Transform().translate(x, y).rotate(radians(angle))
        return _Stylus(TransformPen(self.pen, move), self.index)

    def path(self, start, *segments):
        self.pen.moveTo(start)
        for seg in segments:
            if len(seg) == 2:
                self.pen.lineTo(seg)
            else:
                self.pen.curveTo(seg[:2], seg[2:4], seg[4:])
        self.pen.closePath()

    def box(self, x, y, w, h):
        self.path((x, y), (x + w, y), (x + w, y + h), (x, y + h))

    def incision(self, x, y, u, v):
        half = .36 * self.stroke / hypot(u-x, v-y)
        a, b = (y-v)*half, (u-x)*half
        self.path((x-a, y-b), (u-a, v-b), (u+a, v+b), (x+a, y+b))

    def circle(self, r, hole=False):
        y = -r if hole else r
        a, b = .565 * r, .565 * y
        self.path((r, 0), (r, b, a, y, 0, y), (-a, y, -r, b, -r, 0),
                  (-r, -b, -a, -y, 0, -y), (a, -y, r, -b, r, 0))

    def bowl(self, length, width, factor=1):
        """Half-oval with a sturdy flat head and a gently bowed inner edge."""
        t = self.stroke * factor
        r = width / 2
        self.path((0, -r), (.60 * length, -r, length, -.59*r, length, 0),
                  (length, .59*r, .60 * length, r, 0, r))
        h = r - t
        left = t * 1.35
        crown = left + min(.15 * length, .31 * r)
        end = length - t
        a = left + .59 * (end - left)
        self.path((left, -h), (crown, -.60*h, crown, .60*h, left, h),
                  (a, h, end, .56*h, end, 0), (end, -.56*h, a, -h, left, -h))

    def wedge(self, length, height):
        t = min(self.stroke * .45, height * .29)
        self.path((0, -height/2), (height*.66, -t), (length, -t),
                  (length, t), (height*.66, t), (0, height/2))

    def fork(self, x, y, angle, span):
        for off in (-17, 17):
            ray = self.at(x, y, angle)
            t = self.stroke * .55
            ray.path((-span, off-t), (span, off-.50*t),
                     (span, off+.50*t), (-span, off+t))

    def grain(self, x, y, hole=False):
        s = self.stroke * .45
        if hole:
            self.path((x-26, y-10), (x-12, y+22), (x+26, y-13))
            self.path((x-13, y-4), (x+8, y-6), (x-8, y+7))
        else:
            self.path((x-12-s, y-3-s), (x+12+s, y-7), (x-6, y+6+s))


def _horizontal(d, name, n):
    large = name in {"N34", "N35", "N36", "N37", "N38", "N48", "N49"}
    length, width = (274, 174) if large else (192, 100)
    ruled = name in {"N06", "N38"}
    if ruled:
        width += 20
    d.bowl(length, width, (1.4 if large else 1) * (.8 if ruled else 1))
    if name in {"N02", "N35"}:
        x = length * (.42 if large else .18)
        d.at(x).wedge(length + 28 - x, 28)
    elif name == "N03":
        d.at(104, 4, -29).wedge(136, 21)
    elif ruled:
        bars = (-56, -28, 0, 28, 56) if large else (-31, -10, 10, 31)
        t = d.stroke * (.70 if large else .53)
        for y in bars:
            # The parallel strokes run through consecutive N06 impressions.
            end = length + 70 if name == "N06" and n > 1 else length * .72
            d.box(14, y - t/2, end - 14, t)
    elif name in {"N05", "N37"}:
        d.grain(-26, 34)
        d.grain(82 if large else -14, -41 if large else -27)
        d.grain(length*.56, 10)
        d.grain(length-4, width*.51)
        d.grain(length-16, -width*.51)
    if name in {"N48", "N49", "N22"}:
        d.at(length*.54).circle(d.dot if name == "N22" else d.dot*.90)
    if name in {"N04", "N36", "N49"}:
        d.fork(4, 0, 0, 37)
        d.fork(length-44, 0, 0, 41)
    return length + (57 if name in {"N05", "N37"} else 24), width + 22


def _round(d, name):
    large = name in {"N45", "N45A", "N46", "N47", "N50", "N56"}
    radius = d.dot * (2 if large else 1)
    if name == "N56":
        # The two internal discs meet in the centre and leave a lobe on each side.
        for angle in (0, 180):
            side = d.at(angle=angle)
            a = 38 - .9*d.stroke
            side.path((30, -88), (112, -63, 112, 63, 30, 88),
                      (65, 69, 65, 13, a, 0), (65, -13, 65, -69, 30, -88))
            side.at(0, 46).circle(d.dot*.82)
        return 222, 222
    if name == "N15":
        # Leave white space on both sides of the horizontal notch.
        r = radius
        d.path((r-2, 11), (.82*r, .8*r, .52*r, r, 0, r),
               (-.56*r, r, -r, .56*r, -r, 0), (-r, -.56*r, -.56*r, -r, 0, -r),
               (.52*r, -r, .82*r, -.8*r, r-2, -11), (-19, -19), (-19, 19))
        d.at(-9).wedge(r + 15, 16)
    else:
        d.circle(radius)
    if name == "N50":
        d.circle(59, hole=True)
        d.circle(d.dot*.77)
    elif name in {"N18", "N45A"}:
        d.at(angle=-32).wedge(radius+61, 22)
    elif name in {"N19", "N46"}:
        d.fork(0, 0, 0, radius+28)
    elif name in {"N20", "N47"}:
        for x, y in ((-radius-20, 33), (radius+15, 35), (radius+7, -46)):
            d.grain(x, y)
        for x, y in ([(12, 28), (-12, -28)] if large else [(0, 0)]):
            d.grain(x, y, hole=True)
    elif name == "N21":
        t = d.stroke*.70
        for y in (-25, 25):
            d.box(22, y - t/2, 110, t)
        for x in (54, 74, 94, 114):
            d.box(x - t/2, -25, t, 50)
    elif name == "BURU":
        for angle in (45, -45):
            for y in (-19, 19):
                d.at(angle=angle).at(-80, y).wedge(150, 29)
    pitch = 220 if large else 123
    return pitch + (51 if name in {"BURU", "N20", "N47"} else 0), pitch


def _opposed(d, name):
    for angle in (-90, 90):
        d.at(angle=angle).at(-94).bowl(99, 192)
    if name in {"N52", "N60"}:
        t = d.stroke*.84
        for x in (-60, -30, 0, 30, 60):
            d.box(x-t/2, -86, t, 172)
    if name in {"N54", "N60"}:
        d.circle(d.dot)
    return 214, 211


def _vertical(d, name):
    if name in {"N09", "N11", "N12"}:
        n = {"N09": 4, "N11": 7, "N12": 9}[name]
        d.at(angle=-90).bowl(115 + 25*n, 122)
        for j in range(n):
            d.at(-57, -55-j*27).wedge(132, 21)
    else:
        up = name in {"N39B", "N42B"}
        d.at(angle=90 if up else -90).bowl(94, 190)
        if name == "N40":
            d.at(14, -43, -29).wedge(115, 22)
        elif name == "N41":
            d.fork(-15, -4, -90, 36)
            d.fork(12, -91, -90, 36)
        elif name in {"N42A", "N42B"}:
            y = 47 if up else -47
            for x, dy in ((-121, 30), (113, 76), (-69, -61), (89, -78)):
                d.grain(x, y+dy)
            if not up:
                d.grain(20, y-6)
    return 0, 114


def _rosette(d, name):
    marked = name in {"N24B", "N26B", "N28B", "N29AB"}
    speckled = name in {"N25", "N27", "N28C", "N29AC", "N30AC", "N30CC"}
    if name in {"N29B", "N30D", "N30E", "N31", "N32", "N33"}:
        n = {"N29B": 5, "N30D": 7, "N30E": 7, "N31": 8, "N32": 9, "N33": 10}[name]
        for j in range(n):
            d.at(angle=-90 + j*360/n).at(-104-6*n).bowl(87, 93 if n < 8 else 82)
        if name == "N29B":
            d.at(36, 12, -160).bowl(82, 94)
        elif name == "N30D":
            d.at(15, 6, -157).bowl(55, 91, .76)
        else:
            d.circle(d.dot)
    else:
        n = {"N24": 2, "N24A": 2, "N24B": 2, "N25": 2, "N26": 3, "N26B": 3,
             "N27": 3, "N28": 4, "N28B": 4, "N28C": 4, "N29A": 5, "N29AB": 5,
             "N29AC": 5, "N30A": 6, "N30C": 6, "N30AC": 6, "N30CC": 6}[name]
        if n == 3 and not marked:
            for angle in (-90, 30, 150):
                d.at(angle=angle).at(-98).bowl(94, 101)
        else:
            r = {2: 89, 3: 118, 4: 112, 5: 145, 6: 145}[n]
            for angle in (90, -90):
                d.at(angle=angle).at(-r).bowl(92, 100)
                if marked:
                    d.fork(0, r if angle < 0 else -r, -90, 39)
            if n >= 3:
                for y in ([-55, 55] if n >= 5 else [0]):
                    d.at(-r, y).bowl(92, 100)
            if n >= 4:
                for y in ([-55, 55] if n == 6 else [0]):
                    d.at(r, y, 180).bowl(92, 100)
        if name in {"N30C", "N30CC"}:
            d.circle(d.dot*1.18)
        if name == "N24A":
            d.at(0, 19, -29).wedge(110, 23)
    if speckled:
        # A grain can be impressed in the cavity of a lobe. Keep it
        # clear of the dark face, particularly on the two N30 signs.
        grains = {
            "N25": ((-87, 44), (88, 36), (-97, -40), (92, -42), (0, -40)),
            "N27": ((-100, 53), (91, 48), (-131, -58), (131, -58), (-41, -24)),
            "N28C": ((-60, 0), (0, -60), (101, 97), (-134, -74), (134, -74)),
            "N29AC": ((-94, 55), (-94, -55), (111, 85), (-174, -100), (107, -100)),
            "N30AC": ((-94, 55), (94, 55), (0, 94), (0, -35), (-120, -132), (120, -132)),
            "N30CC": ((-94, 55), (94, 55), (-94, -55), (94, -55), (-174, -100)),
        }
        for x, y in grains[name]:
            d.grain(x, y)
    return 0, 0


def _flat(d, name):
    t = d.stroke
    if name in {"N14", "N19", "N45", "N46"}:
        w = (19, 34, 51)[d.index] if name in {"N14", "N19"} else d.dot*2
        d.box(-w/2, -50, w, 100)
        if name in {"N19", "N46"}:
            d.fork(0, 0, 0, 33+w/2)
        return 118, 117
    if name == "N51":
        d.box(0, 0, 100, 174)
        for y in (40, 87 + t/2):
            d.box(100 - t, y, -100 + 2*t, 47 - t/2)
        return 119, 190
    w = 135 if name in {"N01", "N08", "N04"} else 192
    if name in {"N08", "N34T"}:
        d = d.at(angle=-90)
    head = (29, 43, 56)[d.index]
    d.box(0, -50, w, 100)
    d.box(w-t, t-50, head+t-w, 100-2*t)
    if name == "N22":
        # The second impression sits within the rectangle, leaving
        # a narrow counter between it and the right edge.
        bar = (19, 34, 51)[d.index]
        d.box(129-bar/2, -46, bar, 92)
    if name in {"N04", "N36"}:
        d.fork(0, 0, 0, 32)
        d.fork(w, 0, 0, 32)
    return w + 17, 118


def _special(d, name, n):
    if name == "N08":
        d.at(angle=-90).bowl(86, 103)
        return 122, 93
    if name == "IKU8":
        d.circle(d.dot)
        d.at(-54, 79, -56).wedge(184, 42)
    elif name == "IKU8A":
        d.at(0, 134, -90).bowl(97, 106)
        d.circle(d.dot)
    elif name == "REVERSED":
        d.at(angle=180).bowl(192, 100)
    elif name in {"IKU4", "IKU2"}:
        a = d.at(angle=0 if name == "IKU4" else -90)
        a.at(-73).wedge(79, 64)
        a.bowl(98, 110)
        a.at(93).wedge(53, 18)
    elif name == "BAN2":
        d.at(0, 103, -90).bowl(216, 122)
        for j in range(n):
            d.at(-107, (2*j+1-n)*18).wedge(212, 31)
    elif name == "NINDA2":
        # Two rows of angle wedges for ŠE. The enclosing strokes stop
        # short of the one or two curved AŠ impressions on the right.
        t = d.stroke * .8
        for sign in (-1, 1):
            d.at(-150, sign*124).wedge(398, 72)
            d.at(-252, sign*46).wedge(108, 58)
            d.at(-142, sign*46, 180).wedge(55, 58)
            for x in range(-80, 121, 46):
                d.at(x, sign*51).path(
                    (-40, 0), (0, -37), (0, -37+t), (-40+1.55*t, 0), (0, 37-t), (0, 37)
                )
        for j in range(n):
            d.at(123+145*j, 0).bowl(131, 95)
    elif name in {"N07A", "N07B"}:
        # N07B reverses the incised pattern vertically, including
        # which of the two diagonal strokes bears the longer comb.
        side = 1 if name == "N07A" else -1
        d.bowl(270, 134, .80)
        d.incision(62, -34, 62, 34)
        d.incision(62, -24*side, 109, 11*side)
        d.incision(62, 27*side, 109, 11*side)
        d.incision(106, 11*side, 250, 30*side)
        d.incision(106, 11*side, 306, -45*side)
        for direction, count in ((1, 3), (-1, 6)):
            for j in range(count):
                x = 140 + 29*j
                y = 11 + (x-106)*(.132 if direction == 1 else -.28)
                d.incision(x-45, (y+direction*24)*side, x, y*side)
        d.incision(250, 30*side, 250, 84*side)
        d.incision(306, -45*side, 306, 84*side)
        for y in (48, 66, 84):
            d.incision(248, y*side, 308, y*side)
        return 0, 170
    else:
        raise ValueError(name)
    return 0, 0


# Unicode order. Each entry specifies a sign and the largest encoded multiple.
_SERIES = (
    ("N01", 9), ("N08", 9), ("N14", 9), ("N34", 9), ("N48", 5),
    ("N45", 9), ("N50", 5), ("IKU8", 1), ("IKU8A", 1), ("REVERSED", 1),
    ("IKU4", 1), ("IKU2", 1), ("N22", 2), ("BURU", 5), ("BAN2", 5), ("NINDA2", 2),
    ("N51", 9), ("N54", 5), ("N56", 2), ("N24", 1), ("N26", 1), ("N28", 1),
    ("N29A", 1), ("N29B", 1), ("N30A", 1), ("N30C", 1), ("N30D", 1), ("N30E", 1),
    ("N31", 1), ("N32", 1), ("N33", 1), ("N39A", 4), ("N39B", 4),
    ("N02", 9), ("N15", 5), ("N35", 5), ("N06", 9), ("N21", 5), ("N38", 1),
    ("N52", 9), ("N60", 1), ("N24A", 1), ("N40", 4), ("N03", 5), ("N18", 9),
    ("N45A", 1), ("N24B", 1), ("N26B", 1), ("N28B", 1), ("N29AB", 1), ("N41", 4),
    ("N04", 5), ("N19", 9), ("N46", 2), ("N36", 9), ("N49", 4),
    ("N25", 1), ("N27", 1), ("N28C", 1), ("N29AC", 1), ("N30AC", 1), ("N30CC", 1),
    ("N42A", 4), ("N42B", 4), ("N05", 5), ("N20", 9), ("N47", 2), ("N37", 2),
    ("N09", 1), ("N11", 1), ("N12", 1), ("N07A", 3), ("N07B", 3),
    # Flat stylus, from U+1264C.
    ("N01", 9), ("N08", 1), ("N14", 9), ("N34", 9), ("N45", 2),
    ("N22", 2), ("N51", 9), ("N34T", 1), ("N04", 5), ("N19", 9), ("N46", 2), ("N36", 1),
)


def _unit(d, name, n, flat):
    if flat:
        return _flat(d, name)
    if name in {"N01", "N02", "N03", "N04", "N05", "N06", "N22",
                "N34", "N35", "N36", "N37", "N38", "N48", "N49"}:
        return _horizontal(d, name, n)
    if name in {"N14", "N15", "N18", "N19", "N20", "N21", "N45", "N45A",
                "N46", "N47", "N50", "N56", "BURU"}:
        return _round(d, name)
    if name in {"N51", "N52", "N54", "N60"}:
        return _opposed(d, name)
    if name in {"N09", "N11", "N12", "N39A", "N39B", "N40", "N41", "N42A", "N42B"}:
        return _vertical(d, name)
    if name.startswith(("N2", "N3")):
        return _rosette(d, name)
    return _special(d, name, n)


def _draw(index, name, n, flat):
    unit = RecordingPen()
    dx, dy = _unit(_Stylus(unit, index), name, n, flat)
    if not dx and not dy:
        return unit
    if name == "N08":
        columns = 1 if n < 4 else 2
    elif not dx:
        columns = 1
    elif name in {"N14", "N15", "N18", "N19", "N20", "N21", "N22", "BURU"} or (
            flat and name in {"N34", "N45", "N46"}):
        columns = (n+1)//2
    elif name == "N51" or (not flat and name in {"N45", "N50", "N52", "N54"}):
        columns = 2 if n == 2 else (n+1)//2
    else:
        columns = n if n < 4 else (n+1)//2
    result = RecordingPen()
    for j in range(n):
        row, col = divmod(j, columns)
        unit.replay(TransformPen(result, Transform().translate(col*dx, -row*dy)))
    return result


def extend(masters, italic):
    """Add the same contours, in the same order, at all three weights."""
    for weight, font in masters.items():
        index = (100, 400, 800).index(weight)
        side = (85, 70, 55)[index]
        cp = 0x12550
        for name, count in _SERIES:
            # Size is contrastive. Keep each impression the same size
            # from ONE through NINE, irrespective of the number of rows.
            series = []
            for n in range(1, count+1):
                drawing = _draw(index, name, n, cp >= 0x1264C)
                bounds = BoundsPen(None)
                drawing.replay(bounds)
                series.append((drawing, bounds.bounds))
            sy = min(2, 730 / max(b[3]-b[1] for _, b in series))
            sx = min(2, 1.22*sy, 2360 / max(b[2]-b[0] for _, b in series))
            if name in {"N45", "N50", "N51", "N52", "N54", "N56"}:
                sx = sy
            for drawing, (x0, y0, x1, y1) in series:
                glyph = font.newGlyph(f"u{cp:X}")
                glyph.unicodes = [cp]
                glyph.width = round(2*side + sx*(x1-x0))
                place = Transform().translate(side, 365)
                if italic:
                    place = place.skew(radians(9))
                place = place.scale(sx, sy).translate(-x0, -(y0+y1)/2)
                drawing.replay(TransformPen(RoundingPen(glyph.getPen()), place))
                cp += 1
        assert cp == 0x12687
