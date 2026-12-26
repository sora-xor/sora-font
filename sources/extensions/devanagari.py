"""Fit the Devanagari drawing masters, joins and mark positions to Sora."""

import gzip
import re
from copy import deepcopy
from functools import cache
from math import radians, tan
from pathlib import Path

import glyphsLib
import ufoLib2
from fontTools.pens.areaPen import AreaPen
from ufo2ft.filters.decomposeComponents import DecomposeComponentsFilter
from ufoLib2.objects import Anchor, Point

from . import devanagari_figures

# Master, neighbour and fraction toward it. At 1.04 width the 26/81/177
# unit stems become 32/96/182, matching the straight stroke of Sora l.
_CUTS = {100: (0, 1, .087), 400: (1, 2, .118), 800: (2, 1, .02)}
_WIDTH = 1.04
_HEIGHT = 616 / 622
_DIGITS = [n + "-deva" for n in "zero one two three four five six seven eight nine".split()]
# The lower stroke in ॾ and the crescent above the bar in ॕ must remain
# separate as the strokes grow. Leave 36 units at Regular and 32 at ExtraBold.
_CLEARANCE = {
    "ddda-deva": (0, {100: 0, 400: -27, 800: -45}),
    "eLongCandra-deva": (1, {100: 0, 400: 21, 800: 43}),
}
# Keep descriptive source names while fitting older PostScript name limits.
_PRODUCTION = {
    "atharvavedicIndependentSvarita-vedic.alt": "uni1CE1.alt",
    "yajurvedicAggravatedIndependentSvarita-vedic.alt01": "uni1CD5.alt01",
    "yajurvedicIndependentSvarita-vedic.alt01": "uni1CD6.alt01",
    "yajurvedicKathakaSvarita-vedic.alt01": "uni1CD7.alt01",
    "yajurvedicKathakaSvaritaSchroeder-vedic.alt01": "uni1CD9.alt01",
    "eCandraMatra_reph_candraBindu-deva": "uni0945.rephCandraBindu",
    "eShortMatra_reph_candraBindu-deva": "uni0946.rephCandraBindu",
}
_LANGUAGES = """languagesystem deva dflt;
languagesystem dev2 dflt;
languagesystem deva MAR;
languagesystem dev2 MAR;
languagesystem deva NEP;
languagesystem dev2 NEP;
languagesystem deva SAN;
languagesystem dev2 SAN;
languagesystem dev2 SAT;"""


def _shoulder(points, outer):
    """Rebuild one quadrant from the horizontal and vertical tangents of o."""
    pole, a, b, side = points
    a.x = pole.x + (.64 if outer else .59) * (side.x - pole.x)
    b.y = side.y + (.51 if outer else .57) * (pole.y - side.y)


def _bowls(source):
    # क ब व and their half forms carry the same open left bowl. Leave
    # both joins intact. A short flat on the outside echoes Sora's o.
    for name, inner in (("ka", 12), ("k", 12), ("ba", 12), ("b", 10),
                        ("va", 12), ("v", 10), ("da", 11)):
        c = source[name + "-deva"][0]
        outer = inner + (16 if name == "da" else 13)
        if name != "da":
            # Square off the exposed end without narrowing the aperture.
            a, b = c[inner + 6:inner + 8]
            a.x = b.x = min(a.x, b.x)
        _shoulder(c[inner - 3:inner + 1], False)
        _shoulder(c[inner:inner + 4][::-1], False)
        side = c[outer]
        flat = (c[outer - 3].y - c[(outer + 3) % len(c)].y) * .017
        c.insert(outer + 1, Point(side.x, side.y - flat, type="line", smooth=True))
        side.y += flat
        _shoulder(c[outer - 3:outer + 1], True)
        _shoulder([c[(outer + i) % len(c)] for i in (4, 3, 2, 1)], True)
    pa = source["pa-deva"]
    _shoulder(pa[0][6:10][::-1], True)
    _shoulder(pa[1][5:9], False)


@cache
def _sources():
    with gzip.open(Path(__file__).with_suffix(".glyphs.gz"), "rt", encoding="utf-8") as stream:
        masters = glyphsLib.to_ufos(glyphsLib.loads(stream.read()), ufo_module=ufoLib2)
    if [f.info.styleName for f in masters] != ["Light", "Regular", "Bold"]:
        raise ValueError("Unexpected Devanagari drawing masters")
    for source in masters:
        _bowls(source)
        # Carry the new curves through nukta, rakar and conjunct forms.
        DecomposeComponentsFilter()(source)
    return masters


def _is_dot(c):
    # Test the Regular master for all weights so the set of contours never
    # changes during interpolation. The counters of small rings run clockwise.
    if len(c) != 12 or any(p.type not in ("curve", None) for p in c):
        return False
    left, low, right, high = c.getBounds()
    pen = AreaPen()
    c.draw(pen)
    return 0 < right - left <= 135 and 0 < high - low <= 135 and pen.value > 0


def _dot(contour, latin, skew):
    # Use i's actual dot within the available clearance. Moving the
    # extrema independently preserves the space above the headline.
    left, low, right, high = contour.getBounds()
    xs = [p.x - skew * p.y for p in latin]
    ys = [p.y for p in latin]
    dot = deepcopy(latin)
    for p, x, y in zip(dot, xs, ys, strict=True):
        p.x = left + (x - min(xs)) * (right - left) / (max(xs) - min(xs))
        p.y = low + (y - min(ys)) * (high - low) / (max(ys) - min(ys))
    return dot


def _anchor(name):
    # Route the anchors to abvm/blwm, keeping even shared names such as
    # top and bottom distinct from Latin and the other Indic scripts.
    base = name.lstrip("_")
    tier = "bottom" if base.startswith(("bottom", "nukta", "halant")) else "top"
    return ("_" if name.startswith("_") else "") + tier + "Deva" + base.replace(".", "_")


def _vedic(font, skew):
    """Space the complete visarga combinations and keep combining marks at zero."""
    categories = font.lib["public.openTypeCategories"]
    base = font["visarga-deva.alt"]
    for cp in range(0x1CE3, 0x1CE9):
        mark = font[f"uni{cp:04X}"]
        pair = base.copy(name=mark.name + ".visarga")
        if cp in (0x1CE4, 0x1CE5, 0x1CE8):
            pair.move((mark.width, 0))
        else:
            mark.move((base.width, 0))
        pair.width += mark.width
        for contour in deepcopy(mark.contours):
            pair.appendContour(contour)
        font.addGlyph(pair)
        mark.move((-pair.width, 0))
        mark.width = 0
        categories[mark.name] = "mark"
    del font[base.name]
    categories.pop(base.name, None)

    svarita = font["uni1CE0"]
    svarita.move((-svarita.width, 0))
    svarita.width = 0
    # Center the hook over the base, at the same height as its headline.
    x = round(skew * (616 - 365) - 220)
    svarita.appendAnchor(Anchor(x, 616, _anchor("_top")))
    categories[svarita.name] = "mark"

    caret = font["caret-deva"]
    # U+A8FA is a punctuation sign between words, independent of either base.
    width = round(max(abs(p.x - skew * (p.y - 365)) for p in caret[0])) + 36
    caret.move((width, 0))
    caret.width = 2 * width
    categories[caret.name] = "base"


def _draw(font, weight, skew):
    sources = _sources()
    index, neighbour, mix = _CUTS[weight]
    source, other = sources[index], sources[neighbour]
    categories = font.lib.setdefault("public.openTypeCategories", {})
    gdef = source.lib["public.openTypeCategories"]
    latin_dot = font["i"].contours[-1]

    def blend(a, b):
        return a + mix * (b - a)

    for original in source:
        name = original.name
        if name.startswith("_Comp"):
            continue
        ref = other[name]
        circle = name == "uni25CC"
        if circle:
            glyph = font[name]
        else:
            glyph = font.newGlyph(name)
            glyph.unicodes = list(original.unicodes)
            glyph.width = round(_WIDTH * blend(original.width, ref.width))
            if name in gdef:
                categories[name] = gdef[name]
            for c, r, regular in zip(deepcopy(original.contours), ref, sources[1][name], strict=True):
                for p, q in zip(c, r, strict=True):
                    p.x, p.y = _WIDTH * blend(p.x, q.x), _HEIGHT * blend(p.y, q.y)
                # Applies also to dots carried by precomposed consonants
                # and contextual vowels, before slanting the whole cluster.
                if _is_dot(regular):
                    c = _dot(c, latin_dot, skew)
                for p in c:
                    p.x, p.y = round(p.x + skew * (p.y - 365)), round(p.y)
                glyph.appendContour(c)
        for a, b in zip(original.anchors, ref.anchors, strict=True):
            if a.name != b.name:
                raise ValueError(f"Inconsistent Devanagari anchors on {name}")
            x = _WIDTH * blend(a.x, b.x)
            y = _HEIGHT * blend(a.y, b.y)
            if circle:
                x += glyph.width / 2 - _WIDTH * blend(original.width, ref.width) / 2
            x += skew * (y - (267 if circle else 365))
            glyph.appendAnchor(Anchor(round(x), round(y), _anchor(a.name)))

    for name, (index, offsets) in _CLEARANCE.items():
        dy = offsets[weight]
        dx = round(skew * dy)
        glyph = font[name]
        glyph.contours[index].move((dx, dy))
        # Keep lower vowels, nukta, and the visible halant below ॾ's bar.
        for anchor in glyph.anchors:
            if anchor.name.startswith("bottomDeva"):
                anchor.x += dx
                anchor.y += dy

    # Retain pair-specific spacing for half forms. Positive corrections
    # must stay inside the small overlap at the right edge of the headline.
    font.groups.update(source.groups)
    for pair in sorted(source.kerning.keys() | other.kerning.keys()):
        value = blend(source.kerning.get(pair, 0), other.kerning.get(pair, 0))
        font.kerning[pair] = min(0, round(value * _WIDTH))

    _vedic(font, skew)
    devanagari_figures.draw(font, weight, skew, _DIGITS)


def _features(skew):
    # Contextual Vedic mark adjustments are vectors, with no pivot offset.
    def position(match):
        x, y = map(int, match.groups())
        return f"<{round(_WIDTH*x + skew*_HEIGHT*y)} {round(_HEIGHT*y)} 0 0>"

    text = Path(__file__).with_suffix(".fea").read_text(encoding="utf-8")
    return re.sub(r"<(-?\d+) (-?\d+) 0 0>", position, text)


def extend(masters, italic):
    skew = tan(radians(9)) if italic else 0
    layout = _features(skew)
    for weight, font in masters.items():
        for spec in font.lib.get("com.github.googlei18n.ufo2ft.filters", []):
            if spec["name"] == "eraseOpenCorners":
                spec.setdefault("include", sorted(font.keys()))
        for cp in (0x200C, 0x200D):
            name = f"uni{cp:04X}"
            if name not in font:
                font.newGlyph(name).unicodes = [cp]
        _draw(font, weight, skew)
        font.lib.setdefault("public.postscriptNames", {}).update(_PRODUCTION)
        regional = [n + ".NEP" for n in _DIGITS if n + ".NEP" in font]
        rules = "\n".join(f"sub {n} by {n}.tnum;" for n in _DIGITS + regional)
        text = font.features.text.replace("} tnum;", rules + "\n} tnum;", 1)
        text = text.replace("} ss01;", "sub nine-deva by nine-deva.NEP;\n"
                            "sub nine-deva.tnum by nine-deva.NEP.tnum;\n} ss01;", 1)
        text = text.replace("languagesystem DFLT dflt;", "languagesystem DFLT dflt;\n" + _LANGUAGES, 1)
        font.features.text = text + "\n" + layout
