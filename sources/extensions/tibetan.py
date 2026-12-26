"""Tibetan masters and shaping for Sora. See documentation/Tibetan.md."""

import gzip
from functools import cache
from math import radians, tan
from pathlib import Path

import openstep_plist
from fontTools.pens.roundingPen import RoundingPen
from fontTools.pens.transformPen import TransformPen
from ufoLib2.objects import Anchor, Contour, Point

from . import tibetan_figures


# Shaped ink extends well beyond the bounds of any one glyph. In the
# Tibetan edition allow for ཚཻྂ above and a lotus seat under ཏྲྱཱུ (DZN).
# The difference between ascent and descent also balances Latin capitals.
DEEP_ASCENT, DEEP_DESCENT = 2180, 1640
SEAT_DROP = 340
LONG_U_SEAT_RISE = 105


def deep_metrics(font):
    os2 = font["OS/2"]
    os2.usWinAscent = os2.sTypoAscender = font["hhea"].ascent = DEEP_ASCENT
    os2.usWinDescent = DEEP_DESCENT
    os2.sTypoDescender = font["hhea"].descent = -DEEP_DESCENT


def preserve_stack_shapes(font):
    """Use the same unhinted Tibetan outlines as in the variable edition.

    ttfautohint applies fallback stem rules to the Tibetan script. Avoid
    snapping the tiers of a stack independently, while retaining the native
    hint programs it generated for Latin and Cyrillic.
    """
    if "fvar" in font or "glyf" not in font:
        raise ValueError("Expected a fixed-weight TrueType font")
    outlines = font["glyf"]
    for name in font.getGlyphOrder():
        # Includes both unencoded conjuncts and the localized .dz forms.
        if name.startswith("uni0F"):
            outlines[name].removeHinting()


@cache
def _source():
    # Keep the upstream Glyphs 3 file intact. Only read the four compatible
    # drawing layers, their anchors, and the Tibetan layout definitions.
    with gzip.open(Path(__file__).with_suffix(".glyphs.gz"), "rt", encoding="utf-8") as src:
        source = openstep_plist.load(src, use_numbers=True)
    for glyph in source["glyphs"]:
        if glyph["category"] == "Letter" or glyph["subCategory"] == "Nonspacing":
            _square_terminals(glyph["layers"])
    return source


def _square_terminals(layers):
    """Replace the angled cuts of the pen with square heads and stem feet.

    Match the cuts on the Regular drawing only, then apply that decision to
    corresponding points in all four layers, including the short stack forms.
    """
    regular = next(layer for layer in layers if layer["layerId"] == "UUID0")
    for j, shape in enumerate(regular.get("shapes", ())):
        nodes = shape.get("nodes", ())
        for i, (x, y, kind) in enumerate(nodes):
            if kind != "l" or nodes[i - 1][2] == "o":
                continue
            u, v = nodes[i - 1][:2]
            before = nodes[i - 2][1]
            after = nodes[(i + 1) % len(nodes)][1]
            # The headline is drawn between 678 and 592. On the shorter
            # variants, detect the same angle wherever a horizontal starts.
            if 60 <= abs(y - v) <= 90 and abs((x - u) / (y - v) - .232) < .02:
                if y != after and v != before:
                    continue
                axis = 0
            elif 40 <= abs(x - u) <= 50 and 25 <= abs(y - v) <= 34:
                if min(before, after) < max(y, v) + 100:
                    continue
                axis = 1
            else:
                continue
            for layer in layers:
                points = layer["shapes"][j]["nodes"]
                a, b = points[i - 1], points[i]
                a[axis] = b[axis] = (a[axis] + b[axis]) / 2


def _features(source):
    # Reuse Sora's dotted circle and space. ufo2ft builds abvm, blwm and
    # mark-to-mark positioning from the transformed attachment coordinates.
    rules = [f"@{c['name']} = [\n{c['code']}\n];" for c in source["classes"]]
    rules += [p["code"] for p in source["featurePrefixes"] if p["name"] != "Languagesystems"]
    for feature in source["features"]:
        tag = feature["tag"]
        if tag in ("mark", "blwm"):
            continue
        # Keep the contextual spacing adjustments in dist, leaving Sora's
        # kern feature available for automatic pair kerning.
        if tag == "kern":
            tag = "dist"
        code = feature["code"].removeprefix("script tibt;")
        if tag == "blws":
            # The filtering set applies only to this special ra + ga + ya + u
            # lookup. The following contextual rules need every subjoined mark.
            code = code.replace("} ra_ga_ya_u;", "} ra_ga_ya_u;\nlookupflag 0;")
        # Dzongkha inherits the full layout before its final drawing swaps.
        rules.append(f"feature {tag} {{\nscript tibt;\n{code}\nlanguage DZN;\n}} {tag};")
    text = "\n".join(rules).replace("dottedCircle", "uni25CC")
    return text.replace("feature dist {", "feature dist {\n# Automatic Code")


def _anchor(name):
    # Give this script its own mark classes. ufo2ft uses the 'bottom'
    # prefix to distinguish below-base positioning in complex scripts.
    key = name.lstrip("_").replace("flag2", "flagAlt")
    side = "bottom" if key.startswith("bottom") or key == "padmagdan" else "top"
    return ("_" if name.startswith("_") else "") + side + "Tibt" + key.title()


def _punctuation(pen, cp, weight):
    i = (100, 400, 800).index(weight)
    if cp in (0x0F0B, 0x0F0C):
        # Tsheg has the flat top of the letter heads with a short taper.
        size, side = (65, 116, 159)[i], (74, 65, 60)[i]
        left = side + (0, 4, 18)[i]
        inset = round(.14 * size)
        pen.moveTo((left, 615))
        pen.lineTo((left + inset, 615 - size))
        pen.lineTo((left + size - inset, 615 - size))
        pen.lineTo((left + size, 615))
        pen.closePath()
        return left + side + size

    # Keep the flared crown of shad, with Sora's upright, blunt stem.
    stem, bar = (31, 86, 137)[i], (28, 76, 116)[i]
    side, cap = (87, 83, 74)[i], (20, 26, 32)[i]
    pitch = stem + (134, 115, 94)[i]
    count = 1 if cp == 0x0F0D else 2
    # The lower vowel in a stack can project past the right edge of the
    # letter. Leave room before the shad while keeping the right bearing.
    left = side + (38, 48, 90)[i]
    for j in range(count):
        x = left + j * pitch
        pen.moveTo((x - cap, 615))
        pen.lineTo((x, 615 - bar))
        pen.lineTo((x, -231))
        pen.lineTo((x + stem, -231))
        pen.lineTo((x + stem, 615 - bar))
        pen.lineTo((x + stem + cap, 615))
        pen.closePath()
    return x + stem + side


def _master(font, source, weight, italic, deep=False):
    # Interpolate stem and crossbar weights separately. Strengthen uprights
    # without filling in the gaps between stacked horizontal strokes.
    lo, hi, fx, fy = {
        100: (0, 1, .27, .14),
        400: (1, 2, .85, .20),
        800: (2, 3, 1., .60),
    }[weight]
    ids = [m["id"] for m in source["fontMaster"]]
    skew = tan(radians(9)) if italic else 0
    categories = font.lib.setdefault("public.openTypeCategories", {})
    production = font.lib.setdefault("public.postscriptNames", {})

    def horizontal(a, b):
        return (a + fx * (b - a)) * .96

    def fit(a, b):
        x = horizontal(a[0], b[0])
        y = a[1] + fy * (b[1] - a[1])
        # A high body with shorter descenders. Preserve room for the upper
        # vowels in the band above the 615-unit headline.
        y = 615 + .78 * (y - 678) if y >= 0 else 86 + .53 * y
        return round(x + skew * (y - 365)), round(y)

    def outline(glyph, a, b):
        for first, last in zip(a.get("shapes", ()), b.get("shapes", ()), strict=True):
            if "ref" in first:
                # One conjunct combines contours with a translated lower u.
                x, y = first["pos"]
                u, v = last["pos"]
                dy = .53 * (y + fy * (v - y))
                dx = horizontal(x, u) + skew * dy
                glyph.getPen().addComponent(first["ref"], (1, 0, 0, 1, round(dx), round(dy)))
                continue
            contour = Contour()
            for p, q in zip(first["nodes"], last["nodes"], strict=True):
                kind = {"l": "line", "c": "curve", "o": None}[p[2][0]]
                contour.points.append(Point(*fit(p, q), kind, p[2].endswith("s")))
            glyph.appendContour(contour)

    for g in source["glyphs"]:
        name, cp = g["glyphname"], g.get("unicode", 0)
        if g["script"] != "tibet" and not 0x0F00 <= cp <= 0x0FFF and name != "dottedCircle":
            continue
        layers = {layer["layerId"]: layer for layer in g["layers"]}
        a, b = layers[ids[lo]], layers[ids[hi]]
        dotted = name == "dottedCircle"
        glyph = font["uni25CC"] if dotted else font.newGlyph(name)
        end = {p["name"]: p.get("pos", (0, 0)) for p in b["anchors"]}
        upper = not end.keys().isdisjoint(("_top", "_topright", "_topleft", "_flag", "_flag2"))
        for anchor in a["anchors"]:
            key = anchor["name"]
            if deep and key == "padmagdan" and upper:
                # The seat belongs below the base or the lowest subjoined
                # mark. An intervening upper vowel must not capture it.
                continue
            x, y = fit(anchor.get("pos", (0, 0)), end[key])
            if deep and key == "padmagdan" and g.get("production") == "uni0F710F74.3":
                # The long u already extends the stack. Retain a gap of at
                # least 30 units while bringing the lotus seat closer to it.
                x += round(skew * LONG_U_SEAT_RISE)
                y += LONG_U_SEAT_RISE
            if name == "dza_uMatra_tibet" and key == "top":
                # Clear the flag of dza under a nasal sign, as on plain dza.
                rise = {100: 0, 400: 12, 800: 42}[weight]
                x, y = x + round(skew * rise), y + rise
            glyph.appendAnchor(Anchor(x, y, _anchor(key)))
        if dotted:
            # Center U+0F18, U+0F19, U+0F35 and U+0F37 below Sora's own
            # dotted circle. U+0F19 reaches the mark anchor at its top.
            center = round(glyph.width / 2 - skew * (font.info.xHeight / 2 + 36))
            glyph.appendAnchor(Anchor(center, -36, _anchor("bottom")))
            continue
        if cp:
            glyph.unicodes = [cp]
        if "production" in g:
            production[name] = g["production"]
        mark = g["subCategory"] == "Nonspacing"
        categories[name] = "mark" if mark else "base"
        glyph.width = 0 if mark else round(horizontal(a["width"], b["width"]))
        if 0x0F20 <= cp <= 0x0F29 or 0x0F0B <= cp <= 0x0F0E:
            pen = TransformPen(RoundingPen(glyph.getPen()), (1, 0, skew, 1, -365 * skew, 0))
            if cp >= 0x0F20:
                glyph.width = 676
                tibetan_figures.draw(pen, cp, weight)
            else:
                glyph.width = _punctuation(pen, cp, weight)
            low = min(p.y for contour in glyph for p in contour)
            for anchor in glyph.anchors:
                anchor.y = low - (60 if anchor.name == _anchor("bottom") else 0)
                anchor.x = round(glyph.width / 2 + skew * (anchor.y - 365))
        else:
            outline(glyph, a, b)
        if cp == 0x0FC6:
            # In plain renderers the combining lotus seat must clear even
            # ka's long stem. Move its anchors by the same amount so the
            # positioned outline and any following signs stay in place.
            dy = -120
            dx = round(skew * dy)
            if deep:
                # Place the fallback seat beneath a full consonant stack.
                # The GPOS anchors preserve its exact shaped position.
                dy -= SEAT_DROP
            for contour in glyph:
                contour.move((dx, dy))
            for anchor in glyph.anchors:
                anchor.x += dx
                anchor.y += dy
        for side, prefix in (("kernRight", "public.kern1.tibt."), ("kernLeft", "public.kern2.tibt.")):
            if side in g:
                font.groups.setdefault(prefix + g[side], []).append(name)

    pairs = source["kerningLTR"][ids[{100: 0, 400: 1, 800: 3}[weight]]]
    for left, rights in pairs.items():
        for right, value in rights.items():
            pair = (left.replace("@MMK_L_", "public.kern1.tibt."), right.replace("@MMK_R_", "public.kern2.tibt."))
            font.kerning[pair] = round(value * .96)

    # These pairs bring the shoulder of sha or a hooked lower vowel back
    # under the preceding letter. Space them independently of the class.
    for left, right, values in (
        ("ra", "sha", (12, 36, 72)),
        ("aa", "sha", (8, 26, 52)),
        ("nga", "sha", (8, 24, 54)),
        ("ja", "sha", (4, 14, 26)),
        ("dza", "sha", (4, 14, 26)),
        ("da", "ha_uMatra", (38, 40, 48)),
        ("aa", "cha_uMatra", (18, 26, 20)),
    ):
        font.kerning[left + "_tibet", right + "_tibet"] = values[(100, 400, 800).index(weight)]


def _join_strokes(masters):
    """Remove shared end caps without changing variable point correspondence."""
    for glyph in masters[400]:
        if "_tibet" not in glyph.name or len(glyph.contours) < 2:
            continue
        edges = {}
        for k, contour in enumerate(glyph):
            points = contour.points
            for i, point in enumerate(points):
                if point.type != "line":
                    continue
                a = (points[i - 1].x, points[i - 1].y)
                b = (point.x, point.y)
                if (b, a) not in edges or a == b:
                    edges[a, b] = k, i
                    continue
                other, j = edges[b, a]
                if other == k:
                    continue
                layers = [f[glyph.name].contours for f in masters.values()]
                pairs = [(layer[k].points, layer[other].points) for layer in layers]
                if all((p[i].x, p[i].y, p[i-1].x, p[i-1].y) ==
                       (q[j-1].x, q[j-1].y, q[j].x, q[j].y) for p, q in pairs):
                    # Trace both strokes around their outside, omitting the
                    # two copies of the edge they have in common.
                    for layer, (p, q) in zip(layers, pairs):
                        p[:] = p[i+1:] + p[:i] + q[j+1:] + q[:j]
                        del layer[other]
                else:
                    # On some letters the joint shifts in Thin or ExtraBold.
                    # Preserve the independent contours there and extend the
                    # Regular cap two units into its neighbour to avoid a seam.
                    q = glyph.contours[other].points
                    nx, ny = b[1] - a[1], a[0] - b[0]
                    if nx * (q[j-2].x - a[0]) + ny * (q[j-2].y - a[1]) < 0:
                        nx, ny = -nx, -ny
                    length = (nx * nx + ny * ny) ** .5
                    for endpoint in (points[i-1], point):
                        endpoint.x += round(2 * nx / length)
                        endpoint.y += round(2 * ny / length)
                break
            else:
                continue
            break


def extend(masters, italic, *, deep=False):
    source = _source()
    rules = _features(source)
    languages = "languagesystem DFLT dflt;\nlanguagesystem tibt dflt;\nlanguagesystem tibt DZN;"
    for weight, font in masters.items():
        _master(font, source, weight, italic, deep)
        text = font.features.text.replace("languagesystem DFLT dflt;", languages, 1)
        font.features.text = text + "\n" + rules + "\n"
    _join_strokes(masters)
