"""Fit the Myanmar drawing masters and OpenType layout to Sora's designspace."""

from copy import deepcopy
from functools import cache
from math import radians, tan
from pathlib import Path

import glyphsLib
import ufoLib2
from ufo2ft.filters.decomposeComponents import DecomposeComponentsFilter
from ufoLib2.objects import Anchor

from . import burmese_marks

# Source master, neighbour, interpolation toward neighbour, horizontal scale.
# The source's lightest and heaviest cuts go beyond Sora's stem range.
_CUTS = {100: (26, 90, .09, 1.025), 400: (90, 190, .06, 1), 800: (190, 90, .08, .98)}
_LEAN = tan(radians(9))
# These component drawings and alternates have no direct character or
# substitution in the layout. Decompose their parents before omitting them.
_SOURCE_ONLY = {
    "my_aa_ai", "my_aa_anusvara", "my_ai.alt", "my_i.alt", "my_ii.alt",
    "my_tall_aa.alt", "my_tall_aa_asat.alt", "myha_tail.alt",
    "mytall_aa_ai.alt", "mytall_aa_anusvara.alt",
}
# Optical clearances for the contextual lookups in burmese.fea. As in
# the lower tier, spacing is a shaping requirement even with kerning off.
# In particular the left arm of tall AA grows towards the kinzi in bold.
_TOP_SPACES = {
    100: (280, 210, 140, 20, 100, 240, 372),
    400: (270, 195, 135, 62, 155, 290, 414),
    800: (272, 190, 150, 150, 240, 360, 456),
}
_LANGUAGE_SYSTEMS = """languagesystem mym2 dflt;
languagesystem mym2 KSW;
languagesystem mym2 MON;
"""


@cache
def _sources():
    source = glyphsLib.GSFont(Path(__file__).with_suffix(".glyphs"))
    design = glyphsLib.to_designspace(source, ufo_module=ufoLib2)
    masters = {}
    for master in design.sources:
        # Parts on different tiers have different optical scales.
        DecomposeComponentsFilter()(master.font)
        masters[master.location["Weight"]] = master.font
    return masters


def _ring(glyph, outer, inner, flat):
    """Sora's broad shoulders and short straight sides, including in small rings."""
    pen = glyph.getPen()
    for outside, (left, low, right, high) in ((True, outer), (False, inner)):
        x, y = (left + right) / 2, (low + high) / 2
        rx, ry = right - x, high - y
        # Draw in opposite directions without changing the starting extrema.
        if not outside:
            rx = -rx
        a = flat if outside else 0

        def point(u, v):
            return round(x + u * rx), round(y + v * ry)

        pen.moveTo(point(0, -1))
        pen.curveTo(point(.64, -1), point(1, -.51), point(1, -a))
        if outside:
            pen.lineTo(point(1, a))
        pen.curveTo(point(1, .53), point(.62, 1), point(0, 1))
        pen.curveTo(point(-.62, 1), point(-1, .53), point(-1, a))
        if outside:
            pen.lineTo(point(-1, -a))
        pen.curveTo(point(-1, -.51), point(-.64, -1), point(0, -1))
        pen.closePath()


def _rounds(font, weight):
    # WA and the digit zero have different widths. Use the stem and cross
    # stroke of Sora's o on both, but leave the numeral slightly narrower.
    stem, bar, flat = {100: (32, 30, .011), 400: (96, 86, .032), 800: (182, 152, .041)}[weight]
    # Replace only the bowl pair. Keep the joins, inner loops and tails
    # of CA, JHA, TA, THA and DHA in their original positions.
    pairs = {
        "mywa": (0, 1), "myzero_m": (0, 1), "myca": (0, 2), "myjha": (1, 2),
        "myta": (0, 1), "mytha": (0, 1), "mydha": (1, 2), "my_i": (0, 1),
        "my_ii": (0, 1), "mymedial_wa": (0, 1), "myanusvara": (0, 1), "mydot_below": (0, 1),
    }
    for name, (outside, inside) in pairs.items():
        glyph = font[name]
        inner = glyph.contours.pop(inside).getBounds()
        outer = glyph.contours.pop(outside).getBounds()
        if name in ("mywa", "myzero_m"):
            left, low, right, high = outer
            if name == "myzero_m":
                left, right = left + 7, right - 7
            outer = left, low, right, high
            inner = left + stem, low + bar, right - stem, high - bar
        _ring(glyph, outer, inner, flat)
    visarga = font["myvisarga"]
    rings = [c.getBounds() for c in visarga.contours]
    visarga.clearContours()
    _ring(visarga, rings[0], rings[3], flat)
    _ring(visarga, rings[1], rings[2], flat)


def _figures(font):
    # Centre the optional tabular digits on the same cell as the Latin set.
    names = {g.unicodes[0]: g.name for g in font if g.unicodes and 0x1040 <= g.unicodes[0] <= 0x1049}
    width = font["zero.tnum"].width
    rules = []
    for cp in range(0x1040, 0x104A):
        base = names[cp]
        name = base + ".tnum"
        glyph = font.newGlyph(name)
        glyph.width = width
        bounds = font[base].getBounds(font)
        # The two widest ExtraBold figures need a little space on either
        # side in tables. Fit before slanting to preserve the italic angle.
        center = (bounds.xMin + bounds.xMax) / 2
        scale = min(1, (width - 64) / (bounds.xMax - bounds.xMin))
        glyph.contours = deepcopy(font[base].contours)
        for contour in glyph.contours:
            for p in contour:
                p.x = round(width / 2 + (p.x - center) * scale)
        rules.append(f"    sub {base} by {name};")
    return "\n".join(rules)


def _draw(font, weight, italic):
    first, second, mix, sx = _CUTS[weight]
    source, neighbour = _sources()[first], _sources()[second]
    categories = font.lib.setdefault("public.openTypeCategories", {})
    source_categories = source.lib["public.openTypeCategories"]
    x_height = font.info.xHeight
    bottom = {100: -16, 400: -18, 800: -20}[weight]
    top = x_height - bottom

    def blend(a, b):
        return a + (b - a) * mix

    # Match lowercase overshoots on the main tier. Preserve room for the
    # kinzi above and the much deeper stacks below the baseline.
    shoulder = blend(source["mywa"].getBounds(source).yMax, neighbour["mywa"].getBounds(neighbour).yMax)

    def vertical(y):
        if y < -10:
            return bottom + (y + 10) * .78
        if y > shoulder:
            return top + (y - shoulder) * .84
        return bottom + (y + 10) * (top - bottom) / (shoulder + 10)

    existing = set(font.keys())
    for original in source:
        name = original.name
        if name in _SOURCE_ONLY:
            continue
        other = neighbour[name]
        if name == "uniFE00" and name in font:
            continue
        if name == "uni25CC":
            # Keep Sora's dotted circle and Latin accent anchors.
            glyph = font[name]
        else:
            glyph = font.newGlyph(name)
            glyph.unicodes = original.unicodes
            glyph.width = round(sx * blend(original.width, other.width))
            if name in source_categories:
                categories[name] = source_categories[name]
            # These Western Pwo Karen, Shan and Aiton signs have their
            # own advance. GDEF mark classification would zero it.
            if glyph.unicodes and glyph.unicodes[0] in (0x1068, 0x1083, 0x1084, 0x109C):
                categories[name] = "base"
            glyph.contours = deepcopy(original.contours)
            # Narrow free-standing marks about their attachment points so
            # their counters stay round after tightening the vertical tiers.
            factor = 1
            if original.anchors and not glyph.width:
                factor = .89 if original.anchors[0].name.startswith("_t.") else .85
            center = blend(original.anchors[0].x, other.anchors[0].x) if original.anchors else 0
            for contour, partner in zip(glyph.contours, other.contours, strict=True):
                for p, q in zip(contour, partner, strict=True):
                    p.x = round(sx * (center + (blend(p.x, q.x) - center) * factor))
                    p.y = round(vertical(blend(p.y, q.y)))

        for a, b in zip(original.anchors, other.anchors, strict=True):
            if a.name != b.name:
                raise ValueError(f"Inconsistent Myanmar anchors on {name}")
            x = sx * blend(a.x, b.x)
            if name == "uni25CC":
                x = glyph.width / 2
            glyph.anchors.append(Anchor(round(x), round(vertical(blend(a.y, b.y))), a.name))

    _rounds(font, weight)
    burmese_marks.adjust(font, weight)
    for name, advance in zip(("Frame", "Vowel", "Dot", "Kinzi", "Mark", "Wide", "Double"),
                             _TOP_SPACES[weight], strict=True):
        font.newGlyph("myspace" + name).width = advance
    figures = _figures(font)
    if italic:
        # Slant the anchor and outline together around the lowercase centre.
        for name in (set(font.keys()) - existing) | {"uni25CC"}:
            glyph = font[name]
            if name != "uni25CC":
                for contour in glyph.contours:
                    for p in contour:
                        p.x += round((p.y - x_height / 2) * _LEAN)
            for a in glyph.anchors:
                if a.name.lstrip("_").startswith(("b.", "t.")):
                    a.x += round((a.y - x_height / 2) * _LEAN)
    return figures


def extend(masters, italic):
    features = Path(__file__).with_suffix(".fea").read_text(encoding="utf-8")
    for weight, font in masters.items():
        # Preserve the topology of the imported compatible curves. The
        # full build already scopes this filter to the core drawings.
        for spec in font.lib.get("com.github.googlei18n.ufo2ft.filters", []):
            if spec["name"] == "eraseOpenCorners":
                spec.setdefault("include", sorted(font.keys()))
        for cp in (0x200B, 0x200C, 0x200D):
            name = f"uni{cp:04X}"
            if name not in font:
                font.newGlyph(name).unicodes = [cp]
        figures = _draw(font, weight, italic)
        text = font.features.text.replace("} tnum;", figures + "\n} tnum;", 1)
        font.features.text = text.replace(
            "languagesystem DFLT dflt;", "languagesystem DFLT dflt;\n" + _LANGUAGE_SYSTEMS, 1)
        font.features.text += "\n" + features
