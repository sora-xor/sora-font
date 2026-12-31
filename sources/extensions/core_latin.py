"""Vietnamese and the macron below for the Latin and Cyrillic core edition.

Only `build.py --core` uses this. The companion families and the multilingual
edition keep their published repertoires.
"""

from math import radians, tan
from unicodedata import normalize

from ufoLib2.objects import Component

from . import everyday, latin_more
from .finance import _Sign

# Letters that take a macron below in Achuar, Bongo, Chickasaw, Fur, Nuer,
# Otomi, Secoya, Siona, Tyap, Uduk and Berber text.
BASES = "ABCDEIKLNOPRTUWXZabcdehiklnoprtuwxz"
# Aleut writes x̂. These letters had no attachment point for an accent above.
TOPS = "BFMPQVXmpqvx"


def _dong(font, weight, italic):
    # Vietnamese prices need the currency sign with proportional and tabular widths.
    for tabular in (False, True):
        glyph = everyday._new(font, "₫", tabular)
        everyday._dong(_Sign(font, glyph, weight, italic, tabular))
    font.features.text = font.features.text.replace("} tnum;", "sub uni20AB by uni20AB.tnum;\n} tnum;")


def _macron_below(font, lean, top):
    """Repeat the macron at the height of the dot below."""
    glyph = font.newGlyph("uni0331")
    glyph.unicodes = [0x0331]
    source = font["macroncomb"]
    ink = source.getBounds(font)
    height = ink.yMax - ink.yMin
    # Slanting moves the drawing sideways as it drops below the baseline.
    x = round(lean * (top - height / 2) - (ink.xMin + ink.xMax) / 2)
    glyph.components.append(Component(source.name, (1, 0, 0, 1, x, round(top - ink.yMax))))
    latin_more._set(glyph, "_bottom", 0, 0)
    latin_more._set(glyph, "bottom", -lean * 250, -250)
    font.lib["public.openTypeCategories"][glyph.name] = "mark"
    font.features.text = font.features.text.replace(
        "@CombiningNonTopAccents = [", "@CombiningNonTopAccents = [uni0331 ")


def _top_anchors(font, lean):
    names = {chr(cp): glyph.name for glyph in font for cp in glyph.unicodes}
    for char in TOPS:
        glyph = font[names[char]]
        if any(a.name == "top" for a in glyph.anchors):
            continue
        height = font.info.capHeight if char.isupper() else font.info.xHeight
        latin_more._set(glyph, "top", glyph.width / 2 + lean * height / 2, height)
        font.lib["public.openTypeCategories"][glyph.name] = "base"


def _bottom_anchors(font, lean):
    """Let marks below join plain letters and letters that carry an accent above."""
    names = {chr(cp): glyph.name for glyph in font for cp in glyph.unicodes}
    for char in BASES:
        glyph = font[names[char]]
        if any(a.name == "bottom" for a in glyph.anchors):
            continue
        ink = glyph.getBounds(font)
        y = min(0, round(ink.yMin)) if char == "p" else 0
        # The bowl of p sits to the right of the descender the mark must clear.
        latin_more._set(glyph, "bottom", glyph.width / 2 + lean * (y - font.info.xHeight / 2), y)
        font.lib["public.openTypeCategories"][glyph.name] = "base"
    for char, name in names.items():
        base, *marks = normalize("NFD", char)
        glyph = font[name]
        if (not marks or base not in names or not base.isascii() or not base.isalpha()
                or any(ord(m) not in range(0x0300, 0x0313) and m != "\u031b" for m in marks)
                or any(a.name == "bottom" for a in glyph.anchors)):
            continue
        source = next((a for a in font[names[base]].anchors if a.name == "bottom"), None)
        if source:
            # Accented letters share the advance and origin of the plain letter.
            latin_more._set(glyph, "bottom", source.x, source.y)
            font.lib["public.openTypeCategories"][name] = "base"


def extend(masters, italic):
    lean = tan(radians(9)) if italic else 0
    latin_more.extend(masters, italic, vietnamese_only=True)
    for weight, font in masters.items():
        _dong(font, weight, italic)
        _macron_below(font, lean, {100: -78, 400: -68, 800: -60}[weight])
        _top_anchors(font, lean)
        _bottom_anchors(font, lean)
