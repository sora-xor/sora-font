"""Complete Hanyu Pinyin with Sora's letters, tone marks and kerning classes."""

from math import radians, tan
from unicodedata import normalize

from ufoLib2.objects import Anchor, Component

TONES = {"\u0304": "macroncomb", "\u0301": "acutecomb", "\u030c": "caroncomb", "\u0300": "gravecomb"}


def anchor(glyph, name):
    return next(a for a in glyph.anchors if a.name == name)


def compose(font, name, base, mark, lean, gap):
    letter, accent = font[base], font[mark]
    glyph = font.newGlyph(name)
    glyph.width = letter.width
    glyph.components.append(Component(base))
    target, attach = anchor(letter, "top"), anchor(accent, "_top")
    x, y = target.x - attach.x, target.y - attach.y
    if gap:
        # A second mark needs clearance from the ink, especially above the
        # heavy dieresis. Follow the italic slope as the accent moves up.
        raised = letter.getBounds(font).yMax + gap - accent.getBounds(font).yMin
        x += lean * (raised - y)
        y = raised
    glyph.components.append(Component(mark, (1, 0, 0, 1, round(x), round(y))))
    for members in font.groups.values():
        if base in members:
            members.append(name)
    return glyph


def extend(masters, italic):
    lean = tan(radians(9)) if italic else 0
    for weight, font in masters.items():
        # Keep existing anchors when the core already supplies them.
        for base, y in (("m", font.info.xHeight), ("M", font.info.capHeight)):
            glyph = font[base]
            # marks.extend builds the GDEF list before we add the M anchor.
            # Both letters must participate in mark-to-base positioning.
            font.lib["public.openTypeCategories"][base] = "base"
            if any(a.name == "top" for a in glyph.anchors):
                continue
            x = round(glyph.width / 2 + lean * y / 2)
            glyph.anchors.append(Anchor(x, y, "top"))

        encoded = {cp: g.name for g in font for cp in g.unicodes}
        substitutions, alternates = [], []
        for char in "aAiIoOuUüÜêÊmMnN":
            base = {"i": "idotless", "ü": "udieresis", "Ü": "Udieresis",
                    "ê": "ecircumflex", "Ê": "Ecircumflex"}.get(char, char)
            stacked = char in "üÜêÊ"
            gap = {100: 60, 400: 50, 800: 44}[weight] if stacked else 0
            for tone, mark in TONES.items():
                value = normalize("NFC", char + tone)
                if len(value) == 1 and ord(value) in encoded:
                    continue
                # Unencoded ê combinations need the same compact marks as ü.
                # For m and n the normal combining anchors already suffice.
                if len(value) > 1 and not stacked:
                    continue
                name = f"uni{ord(value):04X}" if len(value) == 1 else f"{base}_{mark}"
                accent = mark + ".case" if stacked or char.isupper() else mark
                glyph = compose(font, name, base, accent, lean, gap)
                if len(value) == 1:
                    glyph.unicodes = [ord(value)]
                else:
                    substitutions.append(f"sub {base} {mark} by {name};")
                if base + ".salt" in font:
                    compose(font, name + ".salt", base + ".salt", accent, lean, gap)
                    alternates.append(f"sub {name} by {name}.salt;")

        for feature, rules in (("ccmp", substitutions), ("salt", alternates), ("ss01", alternates)):
            start = f"feature {feature} {{"
            font.features.text = font.features.text.replace(start, "\n".join([start, *rules]))

        # The caron is added after the core spacing exceptions. Give it
        # the same clearance as the macron in Tǐyù, Yǐhòu and similar pairs.
        for char in "TVWYfſ":
            left = encoded[ord(char)]
            font.kerning[left, "uni01D0"] = font.kerning[left, "imacron"]
        if italic:
            font.kerning["X", "imacron"] = {100: 2, 400: 4, 800: 32}[weight]

        # In tone charts the caron and the neighbouring acute or grave can
        # touch above narrow i's. Add clearance without widening words like nǐ.
        for stem, caron in (("i", "uni01D0"), ("I", "uni01CF")):
            for suffix in (".salt", "") if stem == "I" else ("",):
                forms = [n + suffix for n in (stem + "macron", stem + "acute", caron, stem + "grave")]
                for left in forms:
                    for right in forms:
                        if caron + suffix not in (left, right):
                            continue
                        gap = font[left].width - font[left].getBounds(font).xMax + font[right].getBounds(font).xMin
                        font.kerning[left, right] = max(0, round(46 - gap))
