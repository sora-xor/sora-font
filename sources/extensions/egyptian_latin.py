"""Egyptological Latin letters and editorial brackets on the Sora weight axis."""

from math import radians, tan
from unicodedata import normalize

from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildAnchor, buildMarkRecord
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation

# H with a macron below has no single uppercase code point. Its combining
# form and all decomposed lowercase letters use Sora's existing bottom anchor.
BELOW = "\u0323\u032e\u0331"
ACCENTED = "ḏḎṯṮẖḥḤḫḪḳḲḍḌṣṢṭṬḷḶṛṚẓẒ"
BRACKETS = "⸢⸣⟨⟩⟦⟧⟪⟫"


def _shape(char, pen, weight):
    """Return the advance after drawing a sign in the upright master."""
    # I stem widths are 32, 98 and 186. Use slightly lighter horizontals.
    stem = 98 + .22 * (weight - 400)
    thin = .74 * stem + 5
    xheight = 534 + .046 * (weight - 400)

    def polygon(points):
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()

    if char in "ꜣꜢ":
        # Two right-facing bowls share a short central stroke. Limit the
        # horizontal stroke so that the small letter retains both apertures.
        h = 730 if char == "Ꜣ" else xheight
        w = h * .40 + .72 * stem
        left, m = 65, h / 2
        t = thin * (1 if char == "Ꜣ" else .78)
        v = .88 * stem
        pen.moveTo((left, h))
        pen.qCurveTo((w, h), (w, h * .75))
        pen.qCurveTo((w, m + t * .2), (w * .69, m))
        pen.qCurveTo((w, m - t * .2), (w, h * .25))
        pen.qCurveTo((w, 0), (left, 0))
        pen.lineTo((left, t))
        pen.qCurveTo((w - v, t), (w - v, h * .25))
        pen.qCurveTo((w - v, m - t / 2), (left + 20, m - t / 2))
        pen.lineTo((left + 20, m + t / 2))
        pen.qCurveTo((w - v, m + t / 2), (w - v, h * .75))
        pen.qCurveTo((w - v, h - t), (left, h - t))
        pen.closePath()
        return w + 55

    if char in "Ꜥꜥ":
        # A high, open left semicircle, shorter than the two bowls of alef.
        top = 730 if char == "Ꜥ" else xheight
        h = .54 * top + .48 * stem
        m = top - h / 2
        end, left = 80 + .55 * h + .28 * stem, 55
        pen.moveTo((end, top))
        pen.lineTo((end, top - thin))
        pen.qCurveTo((left + stem, top - thin), (left + stem, m))
        pen.qCurveTo((left + stem, top - h + thin), (end, top - h + thin))
        pen.lineTo((end, top - h))
        pen.qCurveTo((left, top - h), (left, m))
        pen.qCurveTo((left, top), (end, top))
        pen.closePath()
        return end + 54

    if char in BRACKETS:
        # Match Sora's square brackets in vertical extent. Reflect the
        # drawing before applying italic shear, reversing the contour too.
        right = BRACKETS.index(char) % 2
        t = .61 * stem + 7
        a = 70
        bottom, top = -182, 776
        b = a + 190 + t / 2
        if char in "⸢⸣":
            b += 65
            contours = [[(a, 432), (a, top), (b, top), (b, top - t),
                         (a + t, top - t), (a + t, 432)]]
        elif char in "⟦⟧":
            b = a + 2 * t + 120
            contours = [[(a, bottom), (a, top), (b, top), (b, top - t),
                         (a + t, top - t), (a + t, bottom + t),
                         (b, bottom + t), (b, bottom)],
                        [(a + t + 65, bottom + t), (a + t + 65, top - t),
                         (b - 55, top - t), (b - 55, bottom + t)]]
        else:
            m = (top + bottom) / 2
            contours = [[(a, m), (b - t, top), (b, top), (a + t, m),
                         (b, bottom), (b - t, bottom)]]
            if char in "⟪⟫":
                contours.append([(x + t + 70, y) for x, y in contours[0]])
                b += t + 70
        advance = b + a
        for contour in contours:
            polygon([(advance - x, y) for x, y in reversed(contour)] if right else contour)
        return advance

    if char == "\u0323":
        r = 26 + .35 * stem
        y = -68 - r
        pen.moveTo((0, y + r))
        pen.qCurveTo((r, y + r), (r, y))
        pen.qCurveTo((r, y - r), (0, y - r))
        pen.qCurveTo((-r, y - r), (-r, y))
        pen.qCurveTo((-r, y + r), (0, y + r))
        pen.closePath()
    elif char == "\u0331":
        w = 100 + .4 * stem
        polygon([(-w, -74), (w, -74), (w, -74 - thin), (-w, -74 - thin)])
    elif char == "\u032e":
        w, t = 116 + .43 * stem, .77 * thin
        pen.moveTo((-w, -68))
        pen.lineTo((-w + t, -68))
        pen.qCurveTo((-w + t, -248 + t), (w - t, -248 + t), (w - t, -68))
        pen.lineTo((w, -68))
        pen.qCurveTo((w, -248), (-w, -248), (-w, -68))
        pen.closePath()
    elif char == "\u0313":
        # Comma above, also used by the two dedicated yod characters.
        w, t = 39 + .18 * stem, .39 * thin
        pen.moveTo((-w, 148))
        pen.lineTo((w, 148))
        pen.qCurveTo((w, 42), (-w, 0))
        pen.lineTo((-w, t))
        pen.qCurveTo((w - t, 51), (w - t, 148 - t * 1.65))
        pen.lineTo((-w, 148 - t * 1.65))
        pen.closePath()
    else:
        raise ValueError(char)
    return 0


def _mark_anchors(font, cmap):
    """Share the existing GPOS anchors, including their weight variation."""
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    for char in BELOW + "\u0313":
        classes[cmap[ord(char)]] = 3
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            if lookup.LookupType == 9:
                sub = sub.ExtSubTable
            if not hasattr(sub, "BaseCoverage"):
                continue
            coverage = sub.MarkCoverage.glyphs
            records = sub.MarkArray.MarkRecord
            for reference, chars in (("\u0326", BELOW), ("\u0307", "\u0313")):
                ref = cmap[ord(reference)]
                if ref not in coverage:
                    continue
                mark_class = records[coverage.index(ref)].Class
                for char in chars:
                    # Newly drawn marks follow all original glyphs in GID order.
                    coverage.append(cmap[ord(char)])
                    records.append(buildMarkRecord(mark_class, buildAnchor(0, -56 if char == "\u0313" else 0)))
                sub.MarkArray.MarkCount = len(records)


def add_transliteration(font):
    """Extend the Latin face before adding the Egyptian sign repertoire."""
    cmap = font.getBestCmap().copy()
    glyf = font["glyf"]
    variations = font["gvar"].variations if "gvar" in font else None
    slope = tan(radians(-font["post"].italicAngle))
    weights = (400, 100, 800) if variations is not None else (font["OS/2"].usWeightClass,)
    bases = {w: font.getGlyphSet(location={"wght": w} if variations is not None else None)
             for w in weights}

    def component(pen, char, x=0, y=0):
        pen.addComponent(cmap[ord(char)], (1, 0, 0, 1, round(x), round(y)))

    def draw(char, weight):
        pen = TTGlyphPen(glyf)
        base = bases[weight]
        if char in ACCENTED:
            letter, accent = normalize("NFD", char)
            width = base[cmap[ord(letter)]].width
            component(pen, letter)
            component(pen, accent, width / 2 + (23 if letter == "t" else 0) - slope * 365)
        elif char in "ꞽꞼ":
            letter = "i" if char == "ꞽ" else "I"
            width = base[cmap[ord(letter)]].width
            # Keep the dot on i. The capital carries the mark to its left.
            if letter == "i":
                component(pen, letter)
                component(pen, "\u0313", width / 2 + slope * 455, 820)
            else:
                component(pen, letter, 149)
                component(pen, "\u0313", 100 + slope * 217, 582)
                width += 149
        elif char == "ǻ":
            # The cover's static Sora 2.000 provides Å, Ǻ and å, but omits ǻ.
            width = base[cmap[ord("a")]].width
            for part in glyf[cmap[ord("å")]].components:
                pen.addComponent(*part.getComponentInfo())
            pen.addComponent("acutecomb.case", (1, 0, 0, 1, round(width / 2 - 66), 80))
        else:
            shift = 0 if char in BELOW + "\u0313" else -365 * slope
            width = _shape(char, TransformPen(pen, (1, 0, slope, 1, shift, 0)), weight)
        return pen.glyph(), round(width)

    def points(glyph):
        if glyph.isComposite():
            return GlyphCoordinates((part.x, part.y) for part in glyph.components)
        return glyph.coordinates

    for char in BELOW + "\u0313ꜣꜢꜥꜤꞽꞼ" + ACCENTED + "ǻ" + BRACKETS:
        if ord(char) in cmap:
            continue
        name = f"uni{ord(char):04X}"
        masters = [draw(char, weight) for weight in weights]
        glyph, width = masters[0]
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        cmap[ord(char)] = name
        font["hmtx"][name] = width, glyph.xMin
        if variations is not None:
            variations[name] = []
            for peak, (other, advance) in zip((-1, 1), masters[1:]):
                region = {"wght": (min(0, peak), peak, max(0, peak))}
                deltas = list(points(other) - points(glyph))
                deltas += [(0, 0), (advance - width, 0), (0, 0), (0, 0)]
                variations[name].append(TupleVariation(region, deltas))
    font.setGlyphOrder(glyf.glyphOrder)
    FontBuilder(font=font).setupCharacterMap(cmap)
    _mark_anchors(font, cmap)
