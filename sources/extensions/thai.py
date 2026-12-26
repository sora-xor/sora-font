"""Fit loopless Thai to the Latin masters, preserving the Thai mark system."""

from copy import deepcopy
from functools import cache
from math import radians, tan
from pathlib import Path

import glyphsLib
import ufoLib2
from ufoLib2.objects import Anchor

from .finance import _Sign

_WEIGHTS = (100, 400, 800)
_WIDTH = 1.065
_SKEW = tan(radians(9))
_FIGURES = ("uni0E3F", *(f"uni0E5{d}" for d in range(10)))


@cache
def _sources():
    design = glyphsLib.GSFont(Path(__file__).with_suffix(".glyphs"))
    if tuple(m.axes[0] for m in design.masters) != _WEIGHTS:
        raise ValueError("Unexpected Thai drawing masters")
    return glyphsLib.to_ufos(design, ufo_module=ufoLib2)


def _fit(glyph, height, skew):
    # The Thai body follows each Latin x-height. Leave the depth of lower
    # vowels and the headroom between tiers independent of the body size.
    def fit(p):
        y = p.y + (height - 548) * min(1, max(0, p.y / 548))
        p.x, p.y = round(_WIDTH * p.x + skew * (y - 365)), round(y)

    glyph.width = round(glyph.width * _WIDTH)
    for contour in glyph:
        for p in contour:
            fit(p)
    for anchor in glyph.anchors:
        fit(anchor)
        anchor.name = anchor.name.replace("top", "thaiTop").replace("bottom", "thaiBottom")


def _shoulder(glyph, index):
    """Round the shared shoulder of ก ถ ภ, keeping the notch on the left."""
    # Indices of the outer crown and inner crown in the drawing masters.
    crowns = {"uni0E01": (19, 10), "uni0E16": (28, 19), "uni0E20": (21, 12),
              "uni0E24": (28, 19), "uni0E26": (21, 12), "uni0E0E": (13, 45),
              "uni0E0F": (16, 48)}
    pair = crowns.get(glyph.name.split(".")[0])
    if not pair:
        return
    body = glyph.contours[-1]
    outer, inner = pair
    # Deeper turns into the vertical, as in Sora n. Give the crown the
    # horizontal stroke of the lowercase o while leaving the beak open.
    for start, direction, depth in ((outer, -1, (318, 311, 305)[index]),
                                    (inner, 1, (318, 316, 313)[index])):
        apex, a, b, stem = (body[start + direction * i] for i in range(4))
        if start == inner:
            apex.y = body[start - 1].y = body[outer].y - (30, 86, 140)[index]
        stem.y = depth
        a.x = round(apex.x + .65 * (stem.x - apex.x))
        a.y = apex.y
        b.y = round(stem.y + .60 * (apex.y - stem.y))


def _marks(glyph, index):
    """Adjust the shared marks before scaling them and their anchors."""
    if glyph.name in ("uni0E34.narrow", "uni0E35.narrow", "uni0E36.narrow", "uni0E37.narrow"):
        # Shorten only the open end of the bar. Preserve the ring on ึ
        # and the two vertical ticks on ื even at the heaviest weight.
        bar = glyph.contours[0]
        for p in (bar[0], bar[-1], bar[-2]):
            p.x += (0, 20, 60)[index]
    elif glyph.name == "uni0E31":
        # Avoid the next upper vowel in closely spaced syllables.
        for p in glyph.contours[0][1:3]:
            p.x -= 42
        for anchor in glyph.anchors:
            if anchor.name == "_top":
                anchor.x += 38
    elif glyph.name in ("uni0E4C.narrow", "uni0E4E"):
        # Clear ป and ฝ without pushing their other marks farther left.
        for anchor in glyph.anchors:
            if anchor.name == "_top":
                anchor.x += (0, 36, 44)[index]
    elif glyph.name == "uni0E4C":
        for anchor in glyph.anchors:
            if anchor.name == "_top":
                anchor.x += (0, 8, 18)[index]


def _bowl(font, glyph, index, skew):
    """Take บ and ป from this style's U, retaining the full stem weight."""
    curve = deepcopy(font["U"].contours[0])
    glyph.clearContours()
    # Scale only the white space between the stems. Keep the inner and
    # outer curves tangent to the uprights at the new shoulder height.
    xs = [p.x - skew * (p.y - 365) for p in curve]
    left, right = xs[12], xs[6]
    # Use the same sidebearings for the upright and italic drawings.
    inner = glyph.width - 2 * ((98, 86, 70)[index] + xs[13] - xs[14])
    for i, (p, x) in enumerate(zip(curve, xs)):
        fraction = min(1, max(0, (x - left) / (right - left)))
        x += glyph.width / 2 - (left + right) / 2 + (fraction - .5) * (inner - (right - left))
        if p.y == 730:
            y = 730 if glyph.name == "uni0E1B" and i in (4, 5) else font.info.xHeight
        else:
            # Shorten the sides without thinning the base of the bowl.
            y = p.y - max(0, p.y - curve[9].y) * .26
        p.x, p.y = round(x + skew * (y - 365)), round(y)
    glyph.appendContour(curve)


def _diagonals(font, glyph, skew):
    """The broad, flat feet of w, with a raised right arm for ฟ."""
    glyph.clearContours()
    width = round(font["w"].width * .94)
    for anchor in glyph.anchors:
        anchor.x += round(.65 * (width - glyph.width))
    glyph.width = width
    for i, contour in enumerate(deepcopy(font["w"].contours)):
        for p in contour:
            x = .94 * (p.x - skew * (p.y - 365))
            if i == 4 and p.y == font.info.xHeight and glyph.name == "uni0E1F":
                p.y = 730
            p.x = round(x + skew * (p.y - 365))
        glyph.appendContour(contour)


def _zero(font, glyph, index, skew):
    """Set the curves of o at the lower Thai figure height."""
    glyph.clearContours()
    width = (448, 506, 558)[index]
    stem = (32, 96, 165)[index]
    bar = (29, 80, 136)[index]
    height = (454, 468, 486)[index]
    for i, contour in enumerate(deepcopy(font["o"].contours)):
        xs = [p.x - skew * (p.y - 365) for p in contour]
        ys = [p.y for p in contour]
        for p, x, y in zip(contour, xs, ys):
            x = ((x - min(xs)) / (max(xs) - min(xs)) - .5) * (width - 2 * i * stem)
            y = ((y - min(ys)) / (max(ys) - min(ys)) - .5) * (height - 2 * i * bar) + height / 2 - 12
            p.x, p.y = round(glyph.width / 2 + x + skew * (y - 365)), round(y)
        glyph.appendContour(contour)


def _figures(font, weight, italic, skew):
    # Use the actual B of each style and a single continuous vertical bar.
    sign = _Sign(font, font.newGlyph("uni0E3F"), weight, italic, False)
    sign.glyph.unicodes = [0x0E3F]
    width = sign.width(636, 660, 704)
    side = sign.opt(90, 68, 54)
    sign.borrow("B", side + 10, width - side)
    x = width / 2 + sign.opt(0, 0, -14)
    stroke = sign.opt(26, 51, 60)
    sign.rule(x - stroke / 2, -88, x + stroke / 2, 818)

    width = font["zero.tnum"].width
    for name in _FIGURES:
        glyph = font[name].copy(name=name + ".tnum")
        glyph.unicodes = []
        points = [p for contour in glyph for p in contour]
        xs = [p.x - skew * (p.y - 365) for p in points]
        center = (max(xs) + min(xs)) / 2
        scale = min(1, (width - 76) / (max(xs) - min(xs)))
        for p, x in zip(points, xs):
            p.x = round(width / 2 + (x - center) * scale + skew * (p.y - 365))
        glyph.width = width
        font.addGlyph(glyph)


def extend(masters, italic):
    skew = _SKEW if italic else 0
    features = Path(__file__).with_suffix(".fea").read_text(encoding="utf-8")
    for index, (weight, source) in enumerate(zip(_WEIGHTS, _sources(), strict=True)):
        font = masters[weight]
        height = font.info.xHeight
        for original in source:
            glyph = original.copy()
            _shoulder(glyph, index)
            _marks(glyph, index)
            _fit(glyph, height, skew)
            if glyph.name in ("uni0E1A", "uni0E1B"):
                _bowl(font, glyph, index, skew)
            elif glyph.name in ("uni0E1E", "uni0E1F"):
                _diagonals(font, glyph, skew)
            elif glyph.name == "uni0E42":
                # Keep the overhang of โ clear of the tone in โป๊.
                glyph.width += 22
            elif glyph.name == "uni0E50":
                _zero(font, glyph, index, skew)
            font.addGlyph(glyph)

        # Consecutive leading vowels can occur across word boundaries
        # and in alphabet charts. Their upper arms extend past the stems.
        for right in ("uni0E42", "uni0E43", "uni0E44"):
            font.kerning["uni0E42", right] = 72
        font.kerning["uni0E44", "uni0E44"] = 40
        categories = font.lib["public.openTypeCategories"]
        categories.update(source.lib["public.openTypeCategories"])
        # In ฤๅ and ฦๅ the long vowel joins the first letter. Set the
        # insertion point between the two arches at the top of the join.
        for name in ("uni0E240E45", "uni0E260E45"):
            joint = font[name].contours[0][17:19]
            x = round((joint[0].x + joint[1].x) / 2)
            font[name].appendAnchor(Anchor(x, joint[0].y, "caret_1"))
            categories[name] = "ligature"
        dotted = font["uni25CC"]
        for name, y in (("thaiTop", height), ("thaiBottom", 0)):
            dotted.appendAnchor(Anchor(round(dotted.width * .8 + skew * (y - 365)), y, name))
        for cp in (0x200B, 0x200C, 0x200D):
            name = f"uni{cp:04X}"
            if name not in font:
                font.newGlyph(name).unicodes = [cp]
        _figures(font, weight, italic, skew)
        rules = "\n".join(f"sub {name} by {name}.tnum;" for name in _FIGURES)
        text = font.features.text.replace("} tnum;", rules + "\n} tnum;", 1)
        text = text.replace("languagesystem DFLT dflt;",
                            "languagesystem DFLT dflt;\nlanguagesystem thai dflt;", 1)
        font.features.text = text + "\n" + features
