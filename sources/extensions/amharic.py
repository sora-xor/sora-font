"""Ethiopic for Sora. The local Glyphs source is Noto Sans Ethiopic 2.102.

Fit the three normal-width masters to Sora, drawing recurring parts from
its Latin outlines before expanding the Ethiopic component hierarchy.
See documentation/Amharic.md for the source revision and the design notes.
"""

import gzip
from copy import deepcopy
from functools import cache
from math import radians, tan
from pathlib import Path

import glyphsLib
import ufoLib2
from fontTools.unicodedata import script
from ufo2ft.filters.decomposeComponents import DecomposeComponentsFilter
from ufoLib2.objects import Anchor

_SKEW = tan(radians(9))
_HEIGHT = 650 / 714
_WIDTH = 1.045
# Interpolation towards the adjacent drawing. The lightest source stem
# is 26 units, and the darkest is too heavy for the small vowel loops.
_CUTS = {100: (0, 1, .07), 400: (1, 2, .03), 800: (2, 1, .15)}
_MARKS = range(0x135D, 0x1360)
_NUMBERS = range(0x1369, 0x137D)


def _template(latin, reference, skew):
    """Fit a Latin contour to a component, preserving the surrounding joins."""
    contour = deepcopy(latin)
    xs = [p.x - skew * p.y for p in contour]
    ys = [p.y for p in contour]
    left, bottom, right, top = reference.bounds
    for p, x, y in zip(contour, xs, ys):
        p.x = left + (right - left) * (x - min(xs)) / (max(xs) - min(xs))
        p.y = bottom + (top - bottom) * (y - min(ys)) / (max(ys) - min(ys))
    return contour


def _arch(latin, original, skew, inverted=False):
    """Use the two bends of U, retaining the Ethiopic stems and cut heights."""
    contour = deepcopy(latin)
    xs = [p.x - skew * p.y for p in contour]
    left, bottom, right, top = original.bounds
    # The stem ends are the two horizontal line segments. Some source
    # contours start halfway up a stem, so include the closing segment.
    feet = sorted((min(p.x, original[i - 1].x), p.y, abs(p.x - original[i - 1].x))
                  for i, p in enumerate(original) if p.type == "line" and p.y == original[i - 1].y)
    if len(feet) != 2 or feet[0][2] == 0:
        raise ValueError("Ethiopic arch needs two flat terminals")
    if inverted:
        # A half turn also reverses the short and long legs in ባ and ቦ.
        ends = feet[-1][1], feet[0][1]
        outer = top
        inner = max(p.y for p in original if p.type == "curve" and p.y < top)
    else:
        ends = original[14].y, original[4].y
        outer, inner = bottom, original[9].y
    # A shallower turn makes more room in the counter. The two contours
    # are scaled independently to keep the vertical strokes even.
    for indices, baseline in (((15, 16, 17, 0, 1, 2, 3), outer), (tuple(range(6, 13)), inner)):
        lo, hi = sorted((xs[indices[0]], xs[indices[-1]]))
        stem = 0 if baseline == outer else feet[0][2]
        span = right - left - 2 * stem
        for i in indices:
            u = (xs[i] - lo) / (hi - lo)
            rise = (latin[i].y - latin[indices[3]].y) * span / (hi - lo) * _WIDTH / _HEIGHT
            contour[i].x = left + stem + (1 - u if inverted else u) * span
            contour[i].y = baseline - rise if inverted else baseline + rise
    for i, connection, y in ((14, 15, ends[0]), (13, 12, ends[0]), (4, 3, ends[1]), (5, 6, ends[1])):
        contour[i].x, contour[i].y = contour[connection].x, y
    return contour


def _refine(source, latin, skew):
    for name in ("ha.eth", "he.eth", "ho.eth", "shortnarch", "baa.eth", "baashort", "boshort"):
        glyph = source[name]
        glyph.contours[0] = _arch(latin["U"][0], glyph[0], skew, not name.startswith("h"))
    for name in ("ballbig", "ballsmall"):
        glyph = source[name]
        glyph.contours = [_template(c, ref, skew) for c, ref in zip(latin["o"], glyph, strict=True)]
    # Preserve the positions of the dots in different punctuation clusters.
    dot = source["yizet.eth"]
    dot.contours[0] = _template(latin["i"][-1], dot[0], skew)
    # The i dot is slightly wider than it is high, even on the Thin.
    for p in dot[0]:
        p.y = 68 + (p.y - 68) * .88
    # Shorten the flare of the vowel flags to give them a square end.
    for side in ("left", "right"):
        single, double = source[side + "singleflag"][0], source[side + "doubleflag"][0]
        tip, shoulder = (0, -1) if side == "left" else (1, 2)
        single[shoulder].x = single[tip].x
        waist = -1 if side == "left" else 2
        double[waist].x += .7 * (double[tip].x - double[waist].x)


@cache
def _sources():
    with gzip.open(Path(__file__).with_suffix(".glyphs.gz"), "rt", encoding="utf-8") as stream:
        drawings = glyphsLib.load(stream)
    drawings.kerning = {}
    sources = glyphsLib.to_ufos(drawings, ufo_module=ufoLib2)[:3]
    if [f.info.styleName for f in sources] != ["Light", "Regular", "Bold"]:
        raise ValueError("Unexpected Ethiopic master order")
    # Draw common bars after interpolation so the four numeral positions
    # have identical advances and meet even at intermediate weights.
    for source in sources:
        for g in source:
            if g.unicode in _NUMBERS:
                g.components = [c for c in g.components if c.baseGlyph.endswith("form")]
    return sources


def _name(cp):
    return f"uni{cp:04X}" if cp <= 0xFFFF else f"u{cp:05X}"


def _numbers(font, glyph, weight, skew):
    bar = {100: 28, 400: 68, 800: 112}[weight]
    for form in ("", "init", "medi", "fina"):
        g = glyph.copy(name=glyph.name + ("." + form if form else ""))
        if form:
            g.unicodes = []
        left = -12 if form in ("medi", "fina") else 30
        right = g.width + (12 if form in ("init", "medi") else -30)
        pen = g.getPen()
        for y in (43 - bar, 651):
            pen.moveTo((round(left + skew * (y - 365)), y))
            for x, h in ((right, y), (right, y + bar), (left, y + bar)):
                pen.lineTo((round(x + skew * (h - 365)), h))
            pen.closePath()
        font.addGlyph(g)


def _features():
    numerals = [_name(cp) for cp in _NUMBERS]
    groups = "\n".join(f"@ethi{suffix} = [{' '.join(n + '.' + suffix for n in numerals)}];"
                       for suffix in ("init", "medi", "fina"))
    return groups + """
@ethiNumbers = [%s];
feature calt {
    script ethi;
    sub [@ethiinit @ethimedi] @ethiNumbers' @ethiNumbers by @ethimedi;
    sub [@ethiinit @ethimedi] @ethiNumbers' by @ethifina;
    sub @ethiNumbers' @ethiNumbers by @ethiinit;
} calt;
""" % " ".join(numerals)


def _fit(glyph, ref, mix, skew, weight):
    cp = glyph.unicode
    for contour, other in zip(glyph, ref, strict=True):
        for p, q in zip(contour, other, strict=True):
            p.x = (p.x + mix * (q.x - p.x)) * _WIDTH
            p.y = (p.y + mix * (q.y - p.y)) * _HEIGHT
    glyph.width = round((glyph.width + mix * (ref.width - glyph.width)) * _WIDTH)
    glyph.anchors.clear()
    bounds = glyph.getBounds()
    shift = 0
    if cp in _MARKS:
        # Use smaller dots for the one-, two- and three-dot signs, so they
        # also clear adjacent marked syllables when the text is bold.
        scale = {100: .62, 400: .54, 800: .49}[weight]
        for contour in glyph:
            for p in contour:
                p.x *= scale
                p.y = 714 + (p.y - bounds.yMin) * scale
        glyph.appendAnchor(Anchor(round(skew * (714 - 365)), 714, "_topEthi"))
    elif cp not in _NUMBERS:
        minimum = {100: 35, 400: 30, 800: 24}[weight]
        shift = max(0, minimum - round(bounds.xMin))
        glyph.width += shift + max(0, minimum + round(bounds.xMax) - glyph.width)
        if cp < 0x135D or cp >= 0x1380:
            y = round(bounds.yMax) + 54
            x = (bounds.xMin + bounds.xMax) / 2 + shift
            glyph.appendAnchor(Anchor(round(x + skew * (y - 365)), y, "topEthi"))
    for contour in glyph:
        for p in contour:
            p.x = round(p.x + shift + skew * (p.y - 365))
            p.y = round(p.y)


def _space(font, weight):
    # Diagonals and high-set bowls leave a pocket beside the next stem.
    # Keep more clearance around the low flag in pairs such as ርሃ.
    pairs = (
        ("ለላ", "መማምወ", (-42, -36, -24)),
        ("ማ", "ይ", (-48, -42, -28)),
        ("ም", "ድ", (-62, -54, -36)),
        ("አ", "መማም", (-54, -46, -30)),
        ("እቋ", "ን", (-32, -26, -16)),
        ("ኢ", "ት", (-90, -78, -52)),
        ("ር", "ሂሃሄ", (18, 22, 24)),
        ("ጨ", "ረር", (12, 18, 20)),
    )
    for lefts, rights, values in pairs:
        for left in lefts:
            for right in rights:
                font.kerning[_name(ord(left)), _name(ord(right))] = values[tuple(_CUTS).index(weight)]


def extend(masters, italic):
    skew = _SKEW if italic else 0
    sources = deepcopy(_sources())
    for weight, source in zip(_CUTS, sources):
        _refine(source, masters[weight], skew)
        DecomposeComponentsFilter()(source)
    features = _features()
    for weight, (i, j, mix) in _CUTS.items():
        font = masters[weight]
        for spec in font.lib.get("com.github.googlei18n.ufo2ft.filters", []):
            if spec["name"] == "eraseOpenCorners":
                spec.setdefault("include", sorted(font.keys()))
        categories = font.lib.setdefault("public.openTypeCategories", {})
        for original in sources[i]:
            cp = original.unicode
            if not cp or script(chr(cp)) != "Ethi":
                continue
            glyph = original.copy(name=_name(cp))
            _fit(glyph, sources[j][original.name], mix, skew, weight)
            if cp in (0x122A, 0x122B, 0x122C, 0x122F):
                # Two parts of the foot meet along the same vertical edge
                # in every master. Trace the outside once to avoid a seam.
                k = 1 if cp == 0x122F else 0
                left, right = (glyph[k + j].points for j in (0, 1))
                if not all(a.type == "line" and (a.x, a.y) == (b.x, b.y)
                           for a, b in ((left[0], right[0]), (right[1], left[-1]))):
                    raise ValueError(f"Unexpected foot in {glyph.name}")
                left[:] = left[1:] + right[2:] + right[:1]
                del glyph.contours[k + 1]
            if cp in _NUMBERS:
                _numbers(font, glyph, weight, skew)
            else:
                font.addGlyph(glyph)
            categories[glyph.name] = "mark" if cp in _MARKS else "base"
        _space(font, weight)
        dotted = font["uni25CC"]
        dotted.appendAnchor(Anchor(round(dotted.width / 2 + skew * 300), 665, "topEthi"))
        font.features.text = font.features.text.replace(
            "languagesystem DFLT dflt;", "languagesystem DFLT dflt;\nlanguagesystem ethi dflt;", 1)
        font.features.text += "\n" + features
