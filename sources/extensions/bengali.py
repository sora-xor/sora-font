"""Fit Bengali outlines and contextual layout to the Sora masters."""

import re
from copy import deepcopy
from functools import cache
from math import radians, tan
from pathlib import Path

import glyphsLib
import ufoLib2
from ufo2ft.filters.decomposeComponents import DecomposeComponentsFilter
from ufoLib2.objects import Anchor

# Interpolate from Thin to Regular and from Regular to Black before fitting
# the body. Give the headline a little less weight than the vertical stroke.
_CUTS = {100: (0, 1, .17), 400: (1, 2, .18), 800: (2, 1, 0)}
_WIDTH, _HEIGHT = 1.045, .975
_SKEW = tan(radians(9))
_LANGUAGES = """languagesystem beng dflt;
languagesystem bng2 dflt;
languagesystem bng2 PAL;
"""
_FIGURES = (*range(0x09E6, 0x09F0), 0x09F3)


@cache
def _sources():
    source = glyphsLib.GSFont(Path(__file__).with_suffix(".glyphs"))
    parts = {g.name for g in source.glyphs if not g.export}
    ufos = glyphsLib.to_ufos(source, ufo_module=ufoLib2)
    if [u.info.styleName for u in ufos] != ["Thin", "Regular", "Black"]:
        raise ValueError("Unexpected Bengali masters")
    for u in ufos:
        DecomposeComponentsFilter()(u)
        for name in parts:
            del u[name]
    return ufos


def _fit_contour(reference, box, skew):
    """Map the contours of Sora's o and i dot into unslanted design space."""
    result = deepcopy(reference)
    left, bottom, right, top = box
    xs = [p.x - skew * (p.y - 365) for p in result]
    ys = [p.y for p in result]
    x0, y0 = min(xs), min(ys)
    for p, x, y in zip(result, xs, ys, strict=True):
        p.x = round(left + (right - left) * (x - x0) / (max(xs) - x0))
        p.y = round(bottom + (top - bottom) * (y - y0) / (max(ys) - y0))
    return result


def _rounds(font, glyph, weight, skew):
    # Preserve the contrast between the compact Bengali zero and the
    # tall Latin 0. The outer shoulders and inner counter come from o.
    name = glyph.name
    if name == "zero-beng":
        width, stem, bar = {100: (488, 32, 30), 400: (526, 94, 84), 800: (568, 166, 139)}[weight]
        cx = glyph.width / 2
        cy = 308
        height = font.info.xHeight
        for index, contour in enumerate(font["o"]):
            rx, ry = width / 2 - index * stem, height / 2 - index * bar
            glyph.contours[index] = _fit_contour(contour, (cx - rx, cy - ry, cx + rx, cy + ry), skew)
    elif name in {"anusvara-beng", "visarga-beng", "abbreviation-beng", "sixteenDnom-beng"}:
        start = 1 if name == "anusvara-beng" else 0
        for i in range(start, len(glyph)):
            box = glyph[i].getBounds()
            glyph.contours[i] = _fit_contour(font["o"][(i - start) % 2], box, skew)
    elif name in {"ra-beng", "rra-beng", "rha-beng", "yya-beng", "nukta-beng",
                  "nukta-beng.alt", "candrabindu-beng", "candrabindu-beng.small"}:
        glyph.contours[-1] = _fit_contour(font["i"][-1], glyph[-1].getBounds(), skew)


def _arm(glyph):
    """Turn the ball at the right of ক into a broad, square-cut return."""
    index = 2 if glyph.name == "ka-beng" else 0
    arm = glyph.contours.pop(index)
    right, top, inside, inner_right = arm[3], arm[6], arm[7], arm[10]
    low = arm[0].y
    end = min(arm[13].x, right.x - (right.x - top.x) * .42)
    bar = top.y - inside.y
    pen = glyph.getPen()
    pen.moveTo((end, low))
    pen.curveTo((round(end + .65 * (right.x - end)), low), (right.x, arm[2].y), (right.x, right.y))
    pen.curveTo((right.x, arm[4].y), (arm[5].x, top.y), (top.x, top.y))
    pen.lineTo((inside.x, inside.y))
    pen.curveTo((arm[8].x, inside.y), (inner_right.x, arm[9].y), (inner_right.x, inner_right.y))
    pen.curveTo((inner_right.x, arm[11].y), (round(end + .64 * (inner_right.x - end)), low + bar), (end, low + bar))
    pen.closePath()


def _figures(font, glyph, cp):
    # Set optical sidebearings in normal text. Fit the widest figures into
    # the same cell as the Latin tnum set before applying the italic lean.
    left, _, right, _ = glyph.getBounds(font)
    bearing = 58 if cp in (0x09E6, 0x09EA, 0x09F3) else 46
    glyph.move((bearing - left, 0))
    glyph.width = round(right - left + 2 * bearing)
    alt = glyph.copy(name=glyph.name + ".tnum")
    alt.unicodes = []
    alt.width = font["zero.tnum"].width
    scale = min(1, (alt.width - 76) / (right - left))
    for c in alt:
        for p in c:
            p.x = round(alt.width / 2 + scale * (p.x - glyph.width / 2))
    font.addGlyph(alt)
    return alt


def _anchors(glyph, original, partner, mix, skew):
    others = {a.name: a for a in partner.anchors}
    for a in original.anchors:
        if a.name in {"top", "topright", "top_vedic", "bottom_vedic"}:
            continue
        b = others[a.name]
        y = round(_HEIGHT * mix(a.y, b.y))
        x = glyph.width / 2 if glyph.name == "uni25CC" else _WIDTH * mix(a.x, b.x)
        # Keep below-base lookups separate from the Latin and other Indic
        # attachment classes, even when they share a dotted circle.
        label = a.name.lstrip("_")
        prefix = "bottom" if label.startswith(("bottom", "nukta")) else "top"
        name = ("_" if a.name.startswith("_") else "") + prefix + "Beng_" + label
        glyph.appendAnchor(Anchor(round(x + skew * (y - 300)), y, name))


def _regular(thin, regular):
    # Sora 400 uses the previous Bengali 360. Interpolation between the
    # three fitted masters tapers the difference to zero at 100 and 800.
    return round(thin + (regular - thin) * (360 - 100) / (400 - 100))


def _balance(masters, names, pairs):
    """Reweight the fitted Bengali drawings, including dots, arms and figures."""
    thin, regular = masters[100], masters[400]
    for name in names:
        a, b = thin[name], regular[name]
        b.width = _regular(a.width, b.width)
        for left, right in zip(a, b, strict=True):
            for p, q in zip(left, right, strict=True):
                q.x, q.y = _regular(p.x, q.x), _regular(p.y, q.y)

    # The dotted circle is shared. Only Bengali anchors on it move.
    for name in [*names, "uni25CC"]:
        anchors = {a.name: a for a in thin[name].anchors}
        for b in regular[name].anchors:
            if "Beng_" in b.name:
                a = anchors[b.name]
                b.x, b.y = _regular(a.x, b.x), _regular(a.y, b.y)
    for pair in pairs:
        if pair in regular.kerning:
            regular.kerning[pair] = _regular(thin.kerning.get(pair, 0), regular.kerning[pair])


def _positions(sources, skew, balance):
    # Keep one lookup order across the designspace. Separate feature
    # compilations can coalesce lookups whose shifts coincide only in Thin.
    pattern = r"<(-?\d+) (-?\d+) (-?\d+) 0>"
    values = [iter(re.findall(pattern, u.features.text)) for u in sources]

    def scalar(v):
        if len(set(v)) == 1:
            return str(v[0])
        return f"(wght=100:{v[0]} wght=400:{v[1]} wght=800:{v[2]})"

    def adjust(match):
        rows = [tuple(map(int, next(it))) for it in values]
        vectors = []
        for first, second, ratio in _CUTS.values():
            x, y, advance = (a + ratio * (b - a) for a, b in zip(rows[first], rows[second]))
            y *= _HEIGHT
            vectors.append((round(_WIDTH * x + skew * y), round(y), round(_WIDTH * advance)))
        if balance:
            vectors[1] = tuple(map(_regular, vectors[0], vectors[1]))
        return "<" + " ".join(map(scalar, zip(*vectors))) + " 0>"

    return re.sub(pattern, adjust, sources[1].features.text)


def static_positions(font, weight):
    """The CFF interpolator copies feature text verbatim. Pin its GPOS shifts."""
    def pin(match):
        thin, regular, bold = map(int, match.groups())
        value = (regular - thin) / 300 if weight < 400 else (bold - regular) / 400
        return str(round(regular + value * (weight - 400)))

    font.features.text = re.sub(r"\(wght=100:(-?\d+) wght=400:(-?\d+) wght=800:(-?\d+)\)",
                                pin, font.features.text)


def extend(masters, italic, *, balance=False):
    skew = _SKEW if italic else 0
    features = Path(__file__).with_suffix(".fea").read_text(encoding="utf-8")
    sources = _sources()
    layout = _positions(sources, skew, balance)
    fitted = set()
    for weight, font in masters.items():
        first, second, ratio = _CUTS[weight]
        source, neighbour = sources[first], sources[second]

        def mix(a, b):
            return a + ratio * (b - a)

        for spec in font.lib.get("com.github.googlei18n.ufo2ft.filters", []):
            if spec["name"] == "eraseOpenCorners":
                spec.setdefault("include", sorted(font.keys()))
        for cp in (0x200B, 0x200C, 0x200D):
            name = f"uni{cp:04X}"
            if name not in font:
                font.newGlyph(name).unicodes = [cp]
        categories = font.lib.setdefault("public.openTypeCategories", {})
        classes = source.lib["public.openTypeCategories"]
        rules = []
        for original in source:
            name = original.name
            partner = neighbour[name]
            cp = original.unicode
            if cp == 0x25CC:
                _anchors(font["uni25CC"], original, partner, mix, skew)
                continue
            if cp in (0x0964, 0x0965) and f"uni{cp:04X}" in font:
                continue
            glyph = original.copy()
            glyph.clearAnchors()
            glyph.width = round(_WIDTH * mix(original.width, partner.width))
            for c, ref in zip(glyph, partner, strict=True):
                for p, q in zip(c, ref, strict=True):
                    p.x = round(_WIDTH * mix(p.x, q.x))
                    p.y = round(_HEIGHT * mix(p.y, q.y))
            if name in {"ka-beng", "ka-beng.arm", "ka-beng.arm1"}:
                _arm(glyph)
            _rounds(font, glyph, weight, skew)
            _anchors(glyph, original, partner, mix, skew)
            font.addGlyph(glyph)
            if name in classes:
                categories[name] = classes[name]
            outlines = [glyph]
            if cp in _FIGURES:
                tab = _figures(font, glyph, cp)
                rules.append(f"sub {name} by {tab.name};")
                outlines.append(tab)
            fitted.update(outline.name for outline in outlines)
            if italic:
                for outline in outlines:
                    for contour in outline:
                        for p in contour:
                            p.x += round(skew * (p.y - 300))

        font.groups.update(source.groups)
        for pair, value in source.kerning.items():
            if all(key in font.groups or key in font for key in pair):
                font.kerning[pair] = round(_WIDTH * mix(value, neighbour.kerning.get(pair, 0)))
        text = font.features.text.replace("} tnum;", "\n".join(rules) + "\n} tnum;", 1)
        text = text.replace("languagesystem DFLT dflt;", "languagesystem DFLT dflt;\n" + _LANGUAGES, 1)
        positions = layout
        for tag in ("dist", "blwm"):
            if f"feature {tag} {{" not in text:
                positions = positions.replace(f"feature {tag} {{", f"feature {tag} {{\n# Automatic Code")
        font.features.text = text + "\n" + features + "\n" + positions
    if balance:
        _balance(masters, fitted, sources[1].kerning)
