"""Khmer text and figures for Sora's three master weights.

The companion Glyphs file contains the upright Khmer outlines and anchors
adapted from Noto Sans Khmer 2.004. Keep them in their original coordinates
until after the optical corrections so the features share the same grid.
"""

import re
from copy import deepcopy
from functools import cache
from math import radians, tan
from pathlib import Path

import glyphsLib
import ufoLib2
from ufoLib2.objects import Anchor

from . import khmer_letters

_WEIGHTS = (100, 400, 800)
_SKEW = tan(radians(9))
_WIDTH = 1.04
_BODY = 568 / 586
_LOWER = .875
_DIGITS = tuple(f"uni17E{digit}" for digit in range(10))
# Name the below-base classes explicitly for ufo2ft's blwm writer.
_BELOW = ("Anchor30", "Anchor33", "Anchor35", "Anchor37",
          "MarkToLigature31", "MarkToLigature38")


@cache
def _sources():
    source = glyphsLib.GSFont(Path(__file__).with_suffix(".glyphs"))
    ufos = glyphsLib.to_ufos(source, ufo_module=ufoLib2)
    if [u.info.styleName for u in ufos] != ["Light", "Regular", "Bold"]:
        raise ValueError("Unexpected Khmer weight masters")
    for weight, ufo in zip(_WEIGHTS, ufos):
        for glyph in ufo:
            khmer_letters.refine(glyph, weight)
        # Give the unsplit fallback its full advance in glyph palettes and
        # applications without Khmer shaping. The split form uses E and II.
        vowel = ufo["uni17BE"]
        bounds = vowel.getBounds(ufo)
        vowel.width = bounds.xMin + bounds.xMax
    return ufos


def _anchor_name(name):
    base = name.lstrip("_")
    prefix = "bottomKhmr" if base.startswith(_BELOW) else "topKhmr"
    return ("_" if name.startswith("_") else "") + prefix + base


def _fit(glyph, regular, weight, skew):
    # The source Bold is very dark. Pull it back towards Regular, retaining
    # the open counters, and bring the lightest stems up to Sora Thin.
    mix = {100: .05, 400: 0, 800: .24}[weight]

    def fit(p, ref):
        x = (p.x + mix * (ref.x - p.x)) * _WIDTH
        y = p.y + mix * (ref.y - p.y)
        y *= _BODY if y >= 0 else _LOWER
        p.x, p.y = round(x + skew * (y - 365)), round(y)

    glyph.width = round((glyph.width + mix * (regular.width - glyph.width)) * _WIDTH)
    for contour, original in zip(glyph, regular, strict=True):
        for p, ref in zip(contour, original, strict=True):
            fit(p, ref)
    for anchor, ref in zip(glyph.anchors, regular.anchors, strict=True):
        if anchor.name != ref.name:
            raise ValueError(f"Incompatible anchors in {glyph.name}")
        fit(anchor, ref)
        anchor.name = _anchor_name(anchor.name)


def _zero(font, glyph, weight, skew):
    """A shorter, more circular zero than Latin 0, with the curves of o."""
    i = _WEIGHTS.index(weight)
    width = (426, 502, 568)[i]
    stem, bar = (30, 94, 155)[i], (29, 84, 133)[i]
    overshoot = (11, 14, 17)[i]
    glyph.clearContours()
    for j, contour in enumerate(deepcopy(font["o"].contours)):
        # Scale the counter independently, in the unskewed drawing space.
        xs = [p.x - skew * (p.y - 365) for p in contour]
        ys = [p.y for p in contour]
        for p, x, y in zip(contour, xs, ys):
            x = ((x - min(xs)) / (max(xs) - min(xs)) - .5) * (width - 2 * j * stem)
            y = ((y - min(ys)) / (max(ys) - min(ys)) - .5) * (568 + 2 * (overshoot - j * bar))
            p.x, p.y = round(glyph.width / 2 + x + skew * (y + 284 - 365)), round(y + 284)
        glyph.appendContour(contour)


def _tabular(font, skew):
    """Center each figure, narrowing only the widest to fit Sora's column."""
    width = font["zero.tnum"].width
    for name in _DIGITS:
        glyph = font[name].copy(name=name + ".tnum")
        glyph.unicodes = []
        points = [p for contour in glyph for p in contour]
        xs = [p.x - skew * (p.y - 365) for p in points]
        center = (max(xs) + min(xs)) / 2
        scale = min(1, (width - 84) / (max(xs) - min(xs)))
        for p, x in zip(points, xs):
            p.x = round(width / 2 + (x - center) * scale + skew * (p.y - 365))
        glyph.width = width
        font.addGlyph(glyph)


def _features(skew):
    # Contextual placement deltas are vectors. Use the same transformation
    # as the outlines and attachment points without the italic pivot offset.
    def position(match):
        x, y, advance = map(int, match.groups())
        y *= _BODY if y >= 0 else _LOWER
        return f"<{round(x * _WIDTH + skew * y)} {round(y)} {round(advance * _WIDTH)} 0>"

    source = Path(__file__).with_suffix(".fea").read_text(encoding="utf-8")
    return re.sub(r"<(-?\d+) (-?\d+) (-?\d+) 0>", position, source)


def extend(masters, italic):
    skew = _SKEW if italic else 0
    sources = _sources()
    features = _features(skew)
    for weight, source in zip(_WEIGHTS, sources):
        font = masters[weight]
        for original in source:
            glyph = original.copy()
            _fit(glyph, sources[1][glyph.name], weight, skew)
            if glyph.name == "uni17E0":
                _zero(font, glyph, weight, skew)
            font.addGlyph(glyph)
        categories = font.lib.setdefault("public.openTypeCategories", {})
        categories.update(source.lib["public.openTypeCategories"])
        # U+17BE is a split spacing vowel. Only the upper part produced by
        # abvf (uni17B8) takes a mark anchor after the shaper prepends E.
        categories["uni17BE"] = "base"
        # Share Sora's dotted circle, riel and zero-width controls.
        dotted = font["uni25CC"]
        for name, y in (("Anchor30", -10), ("Anchor8", 600)):
            x = round(dotted.width / 2 + skew * (y - 267))
            dotted.appendAnchor(Anchor(x, y, _anchor_name(name)))
        for cp in (0x200B, 0x200C, 0x200D):
            name = f"uni{cp:04X}"
            if name not in font:
                font.newGlyph(name).unicodes = [cp]
        _tabular(font, skew)
        rules = "\n".join(f"sub {name} by {name}.tnum;" for name in _DIGITS)
        text = font.features.text.replace("} tnum;", rules + "\n} tnum;", 1)
        text = text.replace("languagesystem DFLT dflt;",
                            "languagesystem DFLT dflt;\nlanguagesystem khmr dflt;", 1)
        font.features.text = text + "\n" + features
