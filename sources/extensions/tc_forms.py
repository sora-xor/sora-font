"""Square-ended strokes and centered punctuation for traditional Chinese."""

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from .japanese import WEIGHTS, variations
from .kana_pen import KanaPen

HAN = "一二三十干工土士王上正山口囗回日目田由甲申中"
MARKS = "「」『』、‧．：；，⋯‥―︱"
ROUND = "〇。"


def geometric(char, weight):
    """Use the contrast of Sora H, lightening bars where counters stack."""
    pen = KanaPen(weight)
    s, h = pen.opt(31, 86, 149), pen.opt(29, 76, 128)

    def bar(left, right, y, size=h):
        pen.rect(left, y - size / 2, right, y + size / 2)

    def stem(x, bottom, top, size=s):
        pen.rect(x - size / 2, bottom, x + size / 2, top)

    def frame(left, right, bottom, top, foot=0, size=s, cross=h):
        # The upright strokes of 口 continue below its closing bar.
        pen.rect(left, bottom - foot, left + size, top)
        pen.rect(right - size, bottom - foot, right, top)
        pen.rect(left + size / 2, top - cross, right - size / 2, top)
        pen.rect(left + size / 2, bottom, right - size / 2, bottom + cross)

    if char == "一":
        bar(62, 938, 370, pen.opt(31, 84, 145))
    elif char in "二三王工":
        bar(62, 938, 51)
        bar(124, 876, 672)
        if char in "三王":
            bar(174, 826, 370, h * .96)
        if char in "王工":
            stem(500, 51, 672)
    elif char in "十干土士":
        stem(500, -63 if char in "十干" else 42, 690 if char == "干" else 795)
        if char == "干":
            bar(137, 863, 690)
        if char in "土士":
            edge = 139 if char == "土" else 61
            bar(193 - edge, 807 + edge, 42)
            bar(edge, 1000 - edge, 445)
        else:
            bar(64, 936, 399 if char == "十" else 372)
    elif char in "上正":
        bar(57, 943, 36)
        stem(511, 36, 696 if char == "正" else 794)
        bar(511, 881, 400 if char == "正" else 466)
        if char == "正":
            bar(101, 899, 696)
            stem(219, 36, 465)
    elif char == "山":
        bar(133, 867, 63)
        stem(500, 63, 786)
        for x in (136, 864):
            stem(x, -34, 586)
    elif char in "口囗回":
        if char == "口":
            frame(130 - s / 4, 870 + s / 4, 56, 714, 77)
        else:
            frame(92, 908, -17, 749, 37, s * .93, h * .92)
            if char == "回":
                frame(302, 698, 172, 563, size=s * .86, cross=h * .88)
    elif char in "日目田由甲申中":
        edge, bottom, top = {
            "日": (164, 13, 746), "目": (153, 12, 750), "田": (111, 0, 737),
            "由": (96, 5, 619), "甲": (117, 158, 739), "申": (110, 113, 649),
            "中": (92, 242, 620),
        }[char]
        frame(edge, 1000 - edge, bottom, top, 53 if char != "中" else 47)
        if char == "目":
            for y in (264, 496):
                bar(edge + s / 2, 1000 - edge - s / 2, y, h * .88)
        elif char != "中":
            bar(edge + s / 2, 1000 - edge - s / 2, (bottom + top) / 2, h * .93)
        if char not in "日目":
            stem(500, bottom if char in "田由" else -67, top if char in "田甲" else 797,
                 s if char == "中" else s * .96)
    elif char in "「」『』":
        if char in "「」":
            pen.rect(655, 180, 655 + s, 791)
            pen.rect(655, 791 - h, 931, 791)
        else:
            # A double corner is a hollow L, closed at both ends.
            t = pen.opt(22, 44, 65)
            gap = pen.opt(63, 60, 54)
            d = 2 * t + gap
            pen.shape((577, 167), (577, 791), (938, 791), (938, 791 - d),
                      (577 + d, 791 - d), (577 + d, 167))
            pen.shape((577 + t, 167 + t), (577 + t, 791 - t),
                      (938 - t, 791 - t), (938 - t, 791 - d + t),
                      (577 + d - t, 791 - d + t), (577 + d - t, 167 + t), counter=True)
        if char in "」』":
            glyph = pen.glyph()
            glyph.coordinates = GlyphCoordinates((1000 - x, 730 - y) for x, y in glyph.coordinates)
            return glyph
    elif char == "―":
        bar(0, 1000, 365, pen.opt(30, 48, 72))
    elif char == "︱":
        stem(500, -135, 865, pen.opt(30, 48, 72))
    elif char == "、":
        pen.stroke((390, 477), (610, 253))
    else:
        # Sora's full stop is slightly taller than wide. Optical size
        # increases for an isolated dot, decreases in a run of three.
        def dot(x, y, scale=1):
            w = pen.opt(28, 60, 91) * scale
            pen.rect(x - w, y - w * 1.05, x + w, y + w * 1.05)

        if char in "‧．":
            dot(500, 365, 1.13)
        elif char in "⋯‥":
            for x in ((186, 500, 814) if char == "⋯" else (321, 679)):
                dot(x, 365, .87)
        elif char in "，：；":
            if char in "：；":
                dot(500, 581)
            if char == "：":
                dot(500, 149)
            else:
                y = 365 if char == "，" else 103
                pen.stroke((547, y + 131), (453, y - 131), scale=1.06)
        else:
            raise ValueError(char)
    return pen.glyph()


def round_mark(char, glyphs, capital_o, weight):
    """Carry O's shoulders through to 〇 and 。 with a larger relative opening."""
    pen = TTGlyphPen(glyphs)
    glyphs[capital_o].draw(pen)
    glyph = pen.glyph()
    outer, inner = glyph.endPtsOfContours
    if char == "〇":
        glyph.coordinates.translate((round((1000 - glyphs[capital_o].width) / 2), 0))
    else:
        # Fit each contour separately. A literal scaled O is too pale for
        # punctuation, especially at the light end of the axis.
        diameter, stroke = {100: (270, 28), 400: (300, 64), 800: (350, 103)}[weight]
        for start, end, size in ((0, outer, diameter), (outer + 1, inner, diameter - 2 * stroke)):
            points = glyph.coordinates[start:end + 1]
            x0, y0, x1, y1 = GlyphCoordinates(points).calcBounds()
            for i, (x, y) in enumerate(points, start):
                glyph.coordinates[i] = (round(500 + size * ((x - x0) / (x1 - x0) - .5)),
                                        round(365 + size * ((y - y0) / (y1 - y0) - .5)))
    return glyph


def masters(char, sets, capital_o, skew):
    outlines = []
    for weight, glyphs in zip(WEIGHTS, sets, strict=True):
        if char in ROUND:
            glyph = round_mark(char, glyphs, capital_o, weight)
        else:
            glyph = geometric(char, weight)
            # Joined Chinese dashes must meet exactly at both cell edges,
            # particularly where two upright strokes stack in vertical text.
            if skew and char not in "―︱":
                glyph.coordinates = GlyphCoordinates((round(x + skew * (y - 365)), y)
                                                     for x, y in glyph.coordinates)
        outlines.append(glyph)
    thin, regular, bold = outlines
    for glyph in (thin, bold):
        if glyph.endPtsOfContours != regular.endPtsOfContours or glyph.flags != regular.flags:
            raise ValueError(f"Incompatible Sora TC masters for {char}")
    return regular, variations(regular, thin.coordinates, bold.coordinates)
