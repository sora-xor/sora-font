"""Auxiliary Latin letters built from Sora's stems, accents and spacing."""

from copy import deepcopy
from math import radians, tan

from ufoLib2.objects import Component


def _anchor(glyph, name):
    return next(a for a in glyph.anchors if a.name == name)


def _new(font, character, width, height, lean, *, suffix="", left=None, right=None, bottom=0):
    glyph = font.newGlyph(f"uni{ord(character):04X}" + suffix)
    glyph.width = width
    if not suffix:
        glyph.unicodes = [ord(character)]
    for name, y in (("top", height), ("bottom", bottom)):
        glyph.appendAnchor(dict(name=name, x=round(width / 2 + lean * (y - height / 2)), y=y))
    for key, members in font.groups.items():
        # Kerning side 1 sees the right edge, side 2 the left edge.
        edge = right if key.startswith("public.kern1.") else left
        if edge in members:
            members.append(glyph.name)
    return glyph


def _accent(font, character, base, mark, lean, suffix=""):
    source = font[base]
    at = _anchor(source, "top")
    accent = font[mark + (".case" if at.y >= font.info.capHeight else "")]
    join = _anchor(accent, "_top")
    dx, dy = at.x - join.x, at.y - join.y
    glyph = _new(font, character, source.width, at.y, lean, suffix=suffix, left=base, right=base)
    glyph.components.append(Component(base))
    glyph.components.append(Component(accent.name, (1, 0, 0, 1, dx, dy)))
    top = _anchor(accent, "top")
    glyph.anchors = [deepcopy(a) for a in source.anchors if a.name != "top"]
    glyph.appendAnchor(dict(name="top", x=top.x + dx, y=top.y + dy))


def _ezh(font, choose, lean, capital):
    # A diagonal joins the bowl without the notch in Sora's numeral three.
    # The lowercase form starts at x-height and drops below the baseline.
    h = font.info.capHeight if capital else font.info.xHeight
    bottom = -choose(16, 18, 20) if capital else -choose(204, 208, 221)
    w = choose(652, 666, 696) if capital else choose(582, 598, 626)
    glyph = _new(font, "Ʒ" if capital else "ʒ", w, h, lean, bottom=0 if capital else bottom)
    c = w / 2
    left = choose(74, 54, 34)
    right = w - left
    stem = choose(32, 98, 174)
    bar = choose(30, 86, 148)
    join = h - choose(302, 290, 266)
    shoulder = h - choose(42, 100, 158)
    neck = c - choose(96, 116, 136)
    y = (join + bottom) / 2
    pen = glyph.getPen()

    def pt(x, y):
        return round(x + lean * (y - h / 2)), round(y)

    # Use matching tension on the outer and inner arcs, especially at Thin.
    rx, ry = 0.59 * (right - c), 0.59 * (y - bottom)
    ix, iy = 0.59 * (right - c - stem), 0.59 * (y - bottom - bar)
    pen.moveTo(pt(c, bottom))
    pen.curveTo(pt(c + rx, bottom), pt(right, y - ry), pt(right, y))
    pen.curveTo(pt(right, y + ry), pt(c + rx, join), pt(c + 14, join))
    pen.lineTo(pt(right - 18, shoulder))
    pen.lineTo(pt(right - 18, h))
    pen.lineTo(pt(left + 16, h))
    pen.lineTo(pt(left + 16, h - bar))
    pen.lineTo(pt(right - choose(54, 156, 248), h - bar))
    pen.lineTo(pt(neck, join + choose(10, 22, 28)))
    pen.lineTo(pt(neck, join - bar))
    pen.lineTo(pt(c, join - bar))
    pen.curveTo(pt(c + ix, join - bar), pt(right - stem, y + iy), pt(right - stem, y))
    pen.curveTo(pt(right - stem, y - iy), pt(c + ix, bottom + bar), pt(c, bottom + bar))
    pen.curveTo(pt(c - ix, bottom + bar), pt(left + stem, y - iy), pt(left + stem, y))
    pen.lineTo(pt(left, y))
    pen.curveTo(pt(left, y - ry), pt(c - rx, bottom), pt(c, bottom))
    pen.closePath()


def _stroke(font, choose, lean, capital):
    source = font["G" if capital else "g"]
    h = font.info.capHeight if capital else font.info.xHeight
    glyph = _new(font, "Ǥ" if capital else "ǥ", source.width, h, lean,
                 left=source.name, right=source.name)
    source.draw(glyph.getPen())
    glyph.anchors = deepcopy(source.anchors)
    # The lower cross stroke crosses the right stem. On lowercase g it
    # belongs on the descender, leaving the counter open.
    if capital:
        x1, x2, y = choose(540, 500, 444), source.width - 16, choose(188, 182, 196)
    else:
        # Lower the tail a little to make space for the stroke in heavy styles.
        drop = choose(0, 24, 62)
        for p in glyph.contours[0]:
            if p.y < -30:
                p.y -= drop
                p.x -= round(lean * drop)
        x1, x2, y = choose(400, 378, 350), source.width - 12, choose(-68, -66, -62)
    half = choose(13, 29, 32)
    pen = glyph.getPen()
    for i, (x, yy) in enumerate(((x1, y - half), (x2, y - half), (x2, y + half), (x1, y + half))):
        (pen.lineTo if i else pen.moveTo)((round(x + lean * (yy - h / 2)), yy))
    pen.closePath()


def _middle_dot(font, choose, lean, base, suffix=""):
    cap = base == "L"
    letter = font[base]
    dot = font["periodcentered.case" if cap else "periodcentered"]
    w = letter.width + (0 if cap else choose(140, 180, 230))
    glyph = _new(font, "Ŀ" if cap else "ŀ", w, font.info.capHeight, lean, suffix=suffix,
                 left=base, right=base if cap else None)
    glyph.components.append(Component(base))
    bounds = dot.getBounds(font)
    x = w - (choose(124, 128, 136) if cap else 0)
    if not cap:
        x = w / 2 + choose(126, 146, 165)
    x += lean * ((bounds.yMin + bounds.yMax) / 2 - 365)
    dx = round(x - (bounds.xMin + bounds.xMax) / 2)
    glyph.components.append(Component(dot.name, (1, 0, 0, 1, dx, 0)))
    glyph.anchors = deepcopy(letter.anchors)


def extend(masters, italic):
    lean = tan(radians(9)) if italic else 0
    for weight, font in masters.items():
        def choose(thin, regular, bold):
            return {100: thin, 400: regular, 800: bold}[weight]

        for cap in (False, True):
            _ezh(font, choose, lean, cap)
            _stroke(font, choose, lean, cap)
        for char, base in (("Ǎ", "A"), ("ǎ", "a"), ("Ǔ", "U"), ("ǔ", "u"),
                           ("Ǧ", "G"), ("ǧ", "g"), ("Ȟ", "H"), ("ȟ", "h"),
                           ("Ǩ", "K"), ("ǩ", "k"), ("Ǯ", "uni01B7"), ("ǯ", "uni0292")):
            _accent(font, char, base, "caroncomb", lean)
        _accent(font, "Ǿ", "Oslash", "acutecomb", lean)
        _accent(font, "ǿ", "oslash", "acutecomb", lean)
        _accent(font, "ǔ", "u.salt", "caroncomb", lean, ".salt")
        _middle_dot(font, choose, lean, "L")
        _middle_dot(font, choose, lean, "l")
        _middle_dot(font, choose, lean, "l.salt", ".salt")

        # The long s keeps f's shoulder and only the left side of its bar.
        long_s = _new(font, "ſ", font["f"].width, font.info.capHeight, lean, left="f", right="f")
        long_s.contours = deepcopy(font["f"].contours)
        shoulder, bar = long_s.contours
        for p in bar[1:3]:
            p.x = round(shoulder[0].x + lean * p.y + choose(16, 46, 84))

        quote = _new(font, "ʻ", font["quoteleft"].width, font.info.capHeight, lean,
                     left="quoteleft", right="quoteleft")
        quote.components.append(Component("quoteleft"))

        # Preserve the same character advances as the separate Dutch letters.
        for cap, suffix in ((True, ""), (False, ""), (False, ".dotless"), (True, ".salt")):
            first, last = ("I", "J") if cap else ("i", "j")
            if suffix == ".dotless":
                first, last = "idotless", "jdotless"
            elif suffix:
                first, last = "I.salt", "J.salt"
            x = font[first].width
            h = font.info.xHeight if suffix == ".dotless" else font.info.capHeight
            glyph = _new(font, "Ĳ" if cap else "ĳ", x + font[last].width, h, lean,
                         suffix=suffix, left=first, right=last, bottom=0 if cap else -204)
            glyph.components.append(Component(first))
            glyph.components.append(Component(last, (1, 0, 0, 1, x, 0)))

        for tag in ("ss01", "salt"):
            rules = "\n".join(f"sub {name} by {name}.salt;" for name in ("uni0132", "uni0140", "uni01D4"))
            font.features.text = font.features.text.replace(f"}} {tag};", rules + f"\n}} {tag};")
