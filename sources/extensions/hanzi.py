"""Geometric Hanzi drawn for Sora SC, with compatible Thin, Regular and ExtraBold masters."""

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple

from .japanese import variations

CHARACTERS = "一二三十干工王土士上止正口日曰目田由甲申中串回古旦早山出"


def draw(char, index, skew):
    # The open signs approach the stem and bar of H. In a grid with
    # multiple stacked bars, lighten the horizontal strokes to keep daylight.
    pen = TTGlyphPen(None)
    v = (32, 88, 150)[index]
    h = (30, 78, 132)[index]
    grow = (0, 12, 26)[index]

    def bar(left, bottom, right, top):
        def point(x, y):
            return round(x + skew * (y - 365)), round(y)

        pen.moveTo(point(left, bottom))
        pen.lineTo(point(left, top))
        pen.lineTo(point(right, top))
        pen.lineTo(point(right, bottom))
        pen.closePath()

    def cross(y, length, x=500):
        bar(x - length/2, y - h/2, x + length/2, y + h/2)

    def stem(x, bottom, top):
        bar(x - v/2, bottom, x + v/2, top)

    def frame(half, low, high, foot=0):
        # Centers of the four strokes. The uprights extend below the
        # closing bar, as in the 口 radical, even at the heaviest weight.
        stem(500 - half, low - h/2 - foot, high + h/2)
        stem(500 + half, low - h/2 - foot, high + h/2)
        cross(high, 2*half)
        cross(low, 2*half)

    if char == "—":
        cross(365, 1000)
    elif char == "一":
        cross(365, 884 + grow)
    elif char in "二三":
        if char == "二":
            cross(640, 684 + grow)
            cross(86, 872 + grow)
        else:
            cross(692, 744 + grow)
            cross(376, 628 + grow)
            cross(48, 878 + grow)
    elif char in "十干":
        if char == "干":
            cross(708, 762 + grow)
        cross(400, 864 + grow)
        stem(500, -54 - grow, 708 if char == "干" else 784 + grow)
    elif char in "工王土士":
        if char in "工王":
            cross(700, 755 + grow)
        if char != "工":
            cross(418 if char != "王" else 374, (882 if char == "士" else 692) + grow)
        cross(38, (700 if char == "士" else 876) + grow)
        stem(500, 38, 700 if char in "工王" else 790 + grow)
    elif char in "上止正":
        cross(36, 876 + grow)
        if char == "正":
            cross(708, 786 + grow)
        x = 438 if char == "上" else 547
        stem(x, 36, 708 if char == "正" else 792 + grow)
        if char != "上":
            stem(230, 36, 526)
        bar(x, 390 - h/2, 870 + grow/2, 390 + h/2)
    elif char in "口日曰目田回":
        if char in "目回":
            h = (28, 71, 116)[index]
        half = {"口": 334, "日": 286, "曰": 358, "目": 292, "田": 342, "回": 359}[char]
        low, high = (92, 685) if char in "口曰" else (58, 707)
        frame(half, low, high, (68, 57, 49)[index])
        if char in "日田":
            cross(383, 2*half)
        if char == "曰":
            bar(500 - half, 385 - h/2, 704, 385 + h/2)
        if char == "目":
            cross(274, 2*half)
            cross(491, 2*half)
        if char == "田":
            stem(500, low, high)
        if char == "回":
            frame(137, 265, 500)
    elif char in "由甲申中串":
        low, high = {"由": (50, 575), "甲": (171, 707), "申": (131, 631),
                     "中": (260, 591), "串": (116, 311)}[char]
        half = 361 if char in "中串" else 334
        if char == "串":
            h = (28, 69, 110)[index]
            frame(307, 484, 666)
        frame(half, low, high, 44)
        if char in "由甲申":
            cross((low + high)/2, 2*half)
        stem(500, low if char == "由" else -54 - grow, high if char == "甲" else 786 + grow)
    elif char == "古":
        stem(500, 354, 793 + grow)
        cross(584, 874 + grow)
        frame(277, 34, 354, 48)
    elif char in "旦早":
        h = (28, 69, 115)[index]
        low = 257 if char == "早" else 208
        frame(289, low, 715)
        cross((715 + low)/2, 578)
        cross(93 if char == "早" else 12, 886 + grow)
        if char == "早":
            stem(500, -65 - grow, low)
    elif char in "山出":
        cross(50, 684)
        stem(500, 50, 786 + grow)
        for x in (158, 842):
            stem(x, -42 - grow, 286 if char == "出" else 566)
        if char == "出":
            cross(439, 602)
            for x in (199, 801):
                stem(x, 439 - h/2, 694)
    else:
        raise ValueError(char)

    glyph = pen.glyph()
    glyph.flags[0] |= flagOverlapSimple
    return glyph


def masters(char, skew):
    thin, regular, bold = [draw(char, i, skew) for i in range(3)]
    return regular, variations(regular, thin.coordinates, bold.coordinates)
