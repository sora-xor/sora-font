"""Local Uchen forms for Dzongkha on Sora's shared Tibetan layout."""

from copy import deepcopy
from math import radians, tan

from . import dzongkha_figures as figures
from . import dzongkha_letters as letters
from .dzongkha_pen import Pen

# Common Dzongkha stacks. Combinations without a dedicated drawing still
# use the full Tibetan compositor, including Sanskrit and extended signs.
STACKS = """
རྐ རྒ རྔ རྗ རྙ རྟ རྡ རྣ རྦ རྨ རྩ རྫ
ལྐ ལྒ ལྔ ལྕ ལྗ ལྟ ལྡ ལྤ ལྦ ལྷ
སྐ སྒ སྔ སྙ སྟ སྡ སྣ སྤ སྦ སྨ སྩ
ཀྱ ཁྱ གྱ པྱ ཕྱ བྱ མྱ རྐྱ རྒྱ རྨྱ སྐྱ སྒྱ སྤྱ སྦྱ སྨྱ
ཀྲ ཁྲ གྲ ཏྲ ཐྲ དྲ པྲ ཕྲ བྲ མྲ ཤྲ སྲ ཧྲ སྐྲ སྒྲ སྤྲ སྦྲ སྨྲ
ཀླ གླ བླ ཟླ རླ སླ
ཀྭ ཁྭ གྭ ཉྭ དྭ ཚྭ ཞྭ ཟྭ རྭ ལྭ ཤྭ སྭ ཧྭ རྩྭ གྲྭ དྲྭ
""".split()


def local_forms():
    yield from figures.CHARS
    for text in (*letters.LETTERS, *STACKS):
        yield text
        # After a subjoined wa, the shared layout attaches u as a separate
        # mark. Otherwise it selects a combined base and lower vowel.
        if not text.endswith("ྭ"):
            yield text + "ུ"


def _drawings(production):
    # The shared source names precomposed stacks by their Unicode sequence.
    names = {ps: glyph for glyph, ps in production.items()}
    for form in local_forms():
        ps = "uni" + "".join(f"{ord(c):04X}" for c in form)
        if ps not in names:
            raise ValueError(f"Missing Tibetan source for {form} ({ps})")
        yield form, names[ps], ps


def _halanta_anchors(font, shear):
    # The Tibetan source uses bottomright for both joining lower letters
    # and the detached halanta. Separate the latter so moving it does not
    # open a gap at the join of a long a, subjoined wa or lower vowel.
    for glyph in font:
        if 0x0F84 in glyph.unicodes:
            for anchor in glyph.anchors:
                if anchor.name == "_bottomTibtBottomright":
                    anchor.name = "_bottomTibtHalanta"
        for anchor in glyph.anchors:
            if anchor.name != "bottomTibtBottomright":
                continue
            mark = deepcopy(anchor)
            mark.name = "bottomTibtHalanta"
            if glyph.name.endswith(".dz"):
                mark.y = glyph.getBounds(font).yMin - 40
                mark.x += round(shear * (mark.y - anchor.y))
            glyph.appendAnchor(mark)
            break


def extend(masters, italic, *, deep=False):
    shear = tan(radians(9)) if italic else 0
    for weight, font in masters.items():
        production = font.lib["public.postscriptNames"]
        categories = font.lib["public.openTypeCategories"]
        rules = ["feature blws {", "script tibt;", "language DZN;"]
        for text, name, ps in _drawings(production):
            original = font[name]
            alternate = name + ".dz"
            glyph = font.newGlyph(alternate)
            production[alternate] = ps + ".dz"
            categories[alternate] = categories[name]
            pen = Pen(glyph, weight, italic)
            if text in figures.CHARS:
                glyph.width = figures.draw(pen, text)
            else:
                glyph.width = letters.draw(pen, text)
            # Keep mark-to-base positioning in the existing Tibetan anchor
            # classes, recentered for the new advances in each master.
            glyph.anchors = deepcopy(original.anchors)
            for anchor in glyph.anchors:
                anchor.x += round((glyph.width - original.width) / 2)
                if deep and anchor.name == "bottomTibtPadmagdan":
                    # The localized letters have deeper bowls. Keep the
                    # lotus seat clear of them, including in Thin Italic.
                    anchor.y -= 145
                    anchor.x -= round(shear * 145)
                if anchor.name == "bottomTibtBottomright" and text not in figures.CHARS:
                    # Long a joins pa at the foot and clears cha's two bowls.
                    bottom = glyph.getBounds(font).yMin
                    if text in ("པ", "ཆ"):
                        anchor.y = bottom + (9 if text == "པ" else -30)
                        stem = 555 if text == "པ" else 460
                        anchor.x = round(stem + shear * (anchor.y - 365))
                    elif anchor.y > bottom:
                        anchor.x += round(shear * (bottom - anchor.y))
                        anchor.y = bottom
            rules.append(f"sub {name} by {alternate};")
        _halanta_anchors(font, shear)
        # Localize only after the script's contextual substitutions have
        # recognized the full stacks. Leave the default language unchanged.
        font.features.text += "\n".join([*rules, "} blws;", ""])
