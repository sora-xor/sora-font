"""Vietnamese, West African and Azerbaijani extensions for Sora's six masters."""

from copy import deepcopy
from math import radians, tan
from unicodedata import normalize

from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.transformPen import TransformPen
from ufoLib2.objects import Component

LETTER_FORMS = "ƏəƟɵƆɔƐɛƁƊƘƙƝɲƳƴɓɗ"
ACCENTED = "ĤĥƠơƯưǏǐǑǒǸǹḾḿṄṅṢṣ" + "".join(chr(cp) for cp in range(0x1EA0, 0x1EFA) if chr(cp) not in "ẼẽỲỳ")
VIETNAMESE = "ƠơƯư" + "".join(chr(cp) for cp in range(0x1EA0, 0x1EFA) if chr(cp) not in "ẼẽỲỳ")
MARKS = "\u0309\u031b\u0323\u0329"


def _anchor(glyph, key):
    return next(a for a in glyph.anchors if a.name == key)


def _set(glyph, key, x, y):
    glyph.anchors = [a for a in glyph.anchors if a.name != key]
    glyph.appendAnchor({"name": key, "x": round(x), "y": round(y)})


def _new(font, char, model=None, suffix="", left=True, right=True):
    glyph = font.newGlyph(f"uni{ord(char):04X}" + suffix)
    if not suffix:
        glyph.unicodes = [ord(char)]
    if model:
        glyph.width = model.width
        glyph.anchors = deepcopy(model.anchors)
        for key, members in font.groups.items():
            if (right if key.startswith("public.kern1.") else left) and model.name in members:
                members.append(glyph.name)
    font.lib["public.openTypeCategories"][glyph.name] = "base" if model else "mark"
    return glyph


def _letters(font, choose, lean):
    # Share the Cyrillic schwas and barred O forms. Reflect C and Ze across the sloping
    # centreline so that the reversed letters still lean to the right.
    for char, ref in zip("ƏəƟɵƆɔƐɛ", "ӘәӨөCcЗз", strict=True):
        base = font[ref if ref in "Cc" else f"uni{ord(ref):04X}"]
        shared = char in "ƏəƟɵ"
        g = _new(font, char, base, left=shared, right=shared)
        if shared:
            g.components.append(Component(base.name))
        else:
            height = font.info.capHeight if char.isupper() else font.info.xHeight
            x = g.width - lean * height
            base.draw(TransformPen(ReverseContourPen(g.getPen()), (-1, 0, 2 * lean, 1, x, 0)))
            for a in g.anchors:
                a.x = round(x + 2 * lean * a.y - a.x)

    for char, ref in zip("ƁƊƘƙƝɲƳƴɓɗ", "BDKkNnYybd", strict=True):
        _hook(font, char, ref, choose, lean)


def _hook(font, char, ref, choose, lean):
    left = ref in "BDNnY"
    base = font[ref]
    g = _new(font, char, base, left=not left, right=left)
    base.draw(g.getPen())
    descender = ref in "Nn"
    diagonal = ref in "KYy"
    # Find the actual terminal in the slanted master, including its
    # individual optical shift. The N hook continues below the baseline.
    top = 0 if descender else g.getBounds(font).yMax
    end = sorted(p.x for c in g.contours for p in c if p.type and p.y == top)
    x = end[-1] if ref in "Kdy" else end[0]
    direction = -1 if left else 1
    thickness = choose(30, 80, 132)
    reach = choose(143, 183, 224)
    if descender:
        # Follow the left stem down then curl toward the preceding letter.
        x += choose(32, 94, 174)
        thickness = choose(32, 94, 174)
        reach = choose(210, 268, 336)
    elif ref in "BD":
        x += thickness * .6
    elif diagonal:
        x -= direction * thickness * .65
    else:
        # b, d and k curl to the right from the cut ascender.
        if ref == "d":
            x = end[-2]
        thickness = choose(32, 96, 182)
        reach = choose(152, 210, 288)
        for c in g.contours:
            for p in c:
                if p.y == top:
                    p.y -= 110
                    p.x -= lean * 110

    def pt(dx, dy):
        level = -dy if descender else dy - (110 if ref in "bdk" else 0)
        return round(x + direction * dx + lean * level), round(top + level)

    pen = g.getPen()
    # The positive-x, upward path runs clockwise.
    if left == descender:
        pen = ReverseContourPen(pen)
    if descender or ref in "bdk":
        depth = choose(200, 210, 226) if descender else choose(134, 150, 166)
        bar = choose(28, 78, 120)
        pen.moveTo(pt(0, -10))
        pen.curveTo(pt(0, depth * .7), pt(reach * .26, depth), pt(reach * .82, depth))
        pen.lineTo(pt(reach, depth))
        pen.lineTo(pt(reach, depth - bar))
        pen.lineTo(pt(reach * .82, depth - bar))
        pen.curveTo(pt(thickness, depth - bar), pt(thickness, depth * .35), pt(thickness, -10))
        pen.closePath()
    else:
        depth = choose(148, 176, 198)
        bar = choose(28, 74, 118)
        pen.moveTo(pt(0, 0))
        pen.curveTo(pt(reach * .75, 0), pt(reach, -depth * .3), pt(reach, -depth))
        pen.lineTo(pt(reach - thickness, -depth))
        pen.curveTo(pt(reach - thickness, -depth * .51), pt(reach * .58, -bar), pt(0, -bar))
        pen.closePath()
    margin = choose(55, 42, 28)
    bounds = g.getBounds(font)
    shift = max(0, round(margin - bounds.xMin - lean * (365 if not descender else -530))) if left else 0
    g.move((shift, 0))
    g.width += shift if left else max(0, round(bounds.xMax + margin - g.width - lean * 365))
    if ref in "bdk":
        _set(g, "top", x + reach / 2, top + depth - 110)
    if ref == "B":
        _set(g, "top", shift + base.width / 2 + lean * 365, top)
    if ref in "Bb":
        _set(g, "bottom", g.width / 2 - lean * 365, 0)
    if descender:
        _set(g, "bottom", g.width / 2 - lean * 530, -depth)


def _hook_above(font, choose, lean, suffix):
    mark = _new(font, "\u0309", suffix=suffix)
    height = font.info.capHeight if suffix else font.info.xHeight
    y = height + (choose(72, 58, 54) if suffix else choose(86, 78, 66))
    w = choose(132, 180, 238)
    h = choose(156, 176, 198) if suffix else choose(178, 198, 216)
    t = choose(26, 60, 86)

    def pt(dx, dy):
        return round(dx + lean * (y + dy - height)), round(y + dy)

    pen = mark.getPen()
    pen.moveTo(pt(-w / 2, h))
    pen.lineTo(pt(-w / 2, h - t))
    pen.lineTo(pt(-6, h - t))
    pen.curveTo(pt(w / 2 - t, h - t), pt(w / 2 - t, t), pt(-t / 2, t))
    pen.lineTo(pt(-t / 2, 0))
    pen.curveTo(pt(w * .66, 0), pt(w * .82, h), pt(-6, h))
    pen.closePath()
    _set(mark, "_top", 0, height)
    _set(mark, "top", lean * (y + h - height), y + h)


def _marks(font, choose, lean):
    # Vietnamese hook above. Both forms have a flat entry and a curved
    # return. Keep the opening clear even at the ExtraBold master.
    for suffix in ("", ".case"):
        _hook_above(font, choose, lean, suffix)

    dot = _new(font, "\u0323")
    source = font["dotaccentcomb"]
    bounds = source.getBounds(font)
    top = -choose(78, 68, 60)
    offset = round(lean * (top - (bounds.yMax - bounds.yMin) / 2) - (bounds.xMin + bounds.xMax) / 2)
    dot.components.append(Component(source.name, (1, 0, 0, 1, offset, round(top - bounds.yMax))))
    bar = _new(font, "\u0329")
    half = choose(15, 36, 62)
    pen = bar.getPen()
    for index, (x, y) in enumerate(((-half, top), (-half, -235), (half, -235), (half, top))):
        (pen.moveTo if index == 0 else pen.lineTo)((round(x + lean * y), y))
    pen.closePath()
    for mark in (dot, bar):
        _set(mark, "_bottom", 0, 0)
        _set(mark, "bottom", -lean * 250, -250)

    # Attach one horn shape at the upper-right shoulder of o or the
    # outside of u's vertical stem. Each has its own attachment point.
    horn = _new(font, "\u031b")
    width, height = choose(145, 176, 214), choose(174, 196, 216)
    thickness = choose(30, 76, 116)
    pen = TransformPen(horn.getPen(), (1, 0, lean, 1, 0, 0))
    pen.moveTo((0, 0))
    pen.curveTo((width * .72, 0), (width, height * .3), (width, height))
    pen.lineTo((width - thickness, height))
    pen.curveTo((width - thickness, height * .56), (width * .44, thickness), (0, thickness))
    pen.closePath()
    _set(horn, "_horn", 0, 0)
    for name in ("O", "o", "U", "u", "u.salt", "uni25CC"):
        g = font[name]
        top = _anchor(g, "top")
        if name.startswith(("U", "u")):
            y = top.y - thickness - 18
            x = max(p.x for c in g.contours for p in c if p.y >= top.y - 4) - 16 + lean * (y - top.y)
        else:
            y = top.y - choose(110, 114, 132)
            x = top.x + (choose(220, 219, 214) if name == "O" else choose(174, 176, 175)) + lean * (y - top.y)
        _set(g, "horn", x, y)

    for name in ("A", "a", "u", "m", "M", "y"):
        g = font[name]
        cap = name.isupper()
        h = font.info.capHeight if cap else font.info.xHeight
        if name == "M":
            _set(g, "top", g.width / 2 + lean * h / 2, h)
        x = g.width / 2 - lean * h / 2
        if name == "y":
            x += choose(120, 152, 246)
        _set(g, "bottom", x, 0)
        font.lib["public.openTypeCategories"][name] = "base"


def _compose(font, names, char, suffix, choose, lean):
    # Canonical order puts dot below before the circumflex or breve.
    # Position the accents independently using the original base anchors.
    first, *marks = normalize("NFD", char)
    dotless = first == "i" and (suffix or any(mark != "\u0323" for mark in marks))
    base = font["idotless" if dotless else first + suffix]
    g = _new(font, char, base, suffix, right="\u031b" not in marks)
    g.components.append(Component(base.name))
    above = 0
    for cp in marks:
        key = {"\u031b": "horn", "\u0323": "bottom"}.get(cp, "top")
        use_case = key == "top" and (first.isupper() or above or first == "h")
        mark = font[names[cp] + (".case" if use_case else "")]
        join = _anchor(mark, "_" + key)
        anchor = _anchor(g, key)
        x, y = anchor.x - join.x, anchor.y - join.y
        ink = mark.getBounds(font)
        if key == "top" and above:
            gap = choose(46, 40, 36)
            dy = anchor.y + gap - ink.yMin - y
            x += lean * dy
            y += dy
        x, y = round(x), round(y)
        g.components.append(Component(mark.name, (1, 0, 0, 1, x, y)))
        if key == "top":
            above += 1
            _set(g, key, anchor.x + lean * (ink.yMax + y - anchor.y), ink.yMax + y)
        elif key == "bottom":
            _set(g, key, anchor.x + lean * (ink.yMin + y), ink.yMin + y)
        else:
            g.width = max(g.width, round(ink.xMax + x + choose(46, 36, 24) - lean * 365))
    if char == "ỵ":
        g.width += choose(0, 4, 64)
    return g


def _caron_spacing(font, names, choose):
    # Inherit exceptions for overhanging neighbours of lowercase i. At
    # narrow advances the tips of two adjacent accents also need clearance.
    for (left, right), value in list(font.kerning.items()):
        if right == "imacron" and left != "imacron":
            font.kerning[left, "uni01D0"] = value
    for stem, caron, suffix in (("i", "uni01D0", ""), ("I", "uni01CF", ""), ("I", "uni01CF", ".salt")):
        forms = [n + suffix for n in (stem + "macron", stem + "acute", caron, stem + "grave")]
        for left in forms:
            for right in forms:
                if caron + suffix in (left, right):
                    gap = font[left].width - font[left].getBounds(font).xMax + font[right].getBounds(font).xMin
                    font.kerning[left, right] = max(0, round(46 - gap))

    # The left and right tips of the caron can overhang a narrow stem.
    # These exceptions follow the neighbouring accents' actual profiles
    # rather than widening all words containing a caron.
    for lefts, rights, adjustment in (
        ("Ǐ", "ǐ", (0, 0, 52)), ("ǐ", "Ǐ", (0, 0, 24)),
        ("ǐ", "ïĩ", (0, 0, 72)), ("ïĩ", "ǐ", (0, 0, 68)),
        ("ǐ", "ĭĥ", (20, 40, 104)), ("ĭŕř", "ǐ", (0, 32, 104)),
        ("ĨÏĪ", "ǐ", (0, 0, 128)), ("ǐ", "ĨÏĪ", (0, 0, 108)),
        ("Ĭ", "ǐ", (0, 0, 60)), ("ǐ", "Ĭřž", (0, 0, 52)),
        ("Î", "ǐ", (0, 72, 140)), ("ǐ", "Î", (0, 52, 124)),
        ("ĨÏ", "Ǐ", (0, 44, 100)), ("Ǐ", "ĨÏ", (0, 32, 116)),
        ("Ĭĺ", "Ǐ", (0, 68, 128)), ("Ǐ", "Ĭ", (16, 68, 140)),
        ("Ě", "Ǐ", (0, 4, 104)), ("Ǐ", "ǩȟ", (12, 88, 172)),
        ("ÉËĒĔẼÎť", "Ǐ", (0, 0, 68)), ("Ǐ", "ÎìĚĥĭŠŤỈ", (0, 0, 44)),
        ("ÊËĒẼ", "ǐ", (0, 0, 68)), ("ÍđŶžƳɗẀẂẄỲỴỶỸ", "ǐ", (0, 0, 40)),
        ("ǐ", "ƁƊƳǩȟ", (0, 0, 28)), ("ť", "ǐ", (0, 0, 100)),
        ("ƠƯỚỜỞỠỢỨỪỬỮỰ", "ǐ", (0, 16, 56)),
        ("ďľ", "ƟǑǒ", (0, 0, 52)), ("ďľ", "Ǐ", (0, 8, 116)), ("ďľ", "ǐ", (56, 120, 212)),
    ):
        for first in lefts:
            for second in rights:
                font.kerning[names[first], names[second]] = choose(*adjustment)


def extend(masters, italic, *, vietnamese_only=False):
    """Add every letter here, or for the core edition just the Vietnamese set."""
    letters, accented = ("", VIETNAMESE) if vietnamese_only else (LETTER_FORMS, ACCENTED)
    lean = tan(radians(9)) if italic else 0
    for weight, font in masters.items():
        def choose(thin, regular, bold, weight=weight):
            return {100: thin, 400: regular, 800: bold}[weight]

        if letters:
            _letters(font, choose, lean)
        _marks(font, choose, lean)
        names = {chr(cp): g.name for g in font for cp in g.unicodes}
        alternates = []
        for char in accented:
            g = _compose(font, names, char, "", choose, lean)
            names[char] = g.name
            if normalize("NFD", char)[0] in "Iu":
                alt = _compose(font, names, char, ".salt", choose, lean)
                alternates.append(f"sub {g.name} by {alt.name};")
        if letters:
            _caron_spacing(font, names, choose)
        # An Igbo ị keeps its lower dot when a tone replaces its upper dot.
        _compose(font, names, "ị", ".dotless", choose, lean)
        text = font.features.text
        text = text.replace("uni0133]'", "uni0133 uni1ECB]'")
        text = text.replace("uni0133.dotless];", "uni0133.dotless uni1ECB.dotless];")
        caps = [names[ch] for ch in letters + accented if ch.isupper()]
        for key, extra in (("Uppercase", " ".join(caps)), ("CombiningTopAccents", "uni0309"),
                           ("CombiningNonTopAccents", "uni0323 uni0329 uni031B"),
                           ("Markscomb", "uni0309"), ("MarkscombCase", "uni0309.case")):
            text = text.replace(f"@{key} = [", f"@{key} = [{extra} ")
        for tag in ("salt", "ss01"):
            text = text.replace(f"}} {tag};", "\n".join([*alternates, f"}} {tag};"]))
        font.features.text = text
