"""Connect combining marks to the expanded Latin and Cyrillic character set."""

from copy import deepcopy
from math import radians, tan


def _cyrillic_anchors(glyph, font, skew):
    """Clear tall Cyrillic strokes and descenders along the italic axis."""
    letter = chr(glyph.unicodes[0])
    # Only the central tails displace a comma below. Keep it on the
    # baseline for stems with a tail off to one side, such as Ц and Щ.
    # A macron or dieresis has less ink than a full accent, especially
    # in Thin. Stack a stress mark from the visible top of those letters.
    tall = letter in "бфђћҐґЁёӜӝӞӟӢӣӤӥӦӧӮӯӰӱӴӵ"
    deep = letter in "ЏџуфђјўҔҕҖҗҘҙҪҫүұӉӊӯӱӳ"
    if not (tall or deep):
        return
    bounds = glyph.getBounds(font)
    for anchor in glyph.anchors:
        if tall and anchor.name == "top":
            y = round(bounds.yMax)
        elif deep and anchor.name == "bottom":
            y = round(bounds.yMin)
        else:
            continue
        anchor.x += round(skew * (y - anchor.y))
        anchor.y = y


def extend(masters, italic):
    skew = tan(radians(9)) if italic else 0
    for font in masters.values():
        # The imported Glyphs master has an explicit GDEF base list. Without
        # membership even a correctly placed UFO anchor produces no GPOS rule.
        categories = font.lib["public.openTypeCategories"]
        caps = []
        for glyph in font:
            if glyph.anchors and glyph.unicodes and chr(glyph.unicodes[0]).isalpha():
                categories.setdefault(glyph.name, "base")
                if 0x0400 <= glyph.unicodes[0] <= 0x052F:
                    _cyrillic_anchors(glyph, font, skew)
                    if chr(glyph.unicodes[0]).isupper():
                        caps.append(glyph.name)
        m = font["m"]
        if not any(a.name == "top" for a in m.anchors):
            m.appendAnchor(dict(name="top", x=round(m.width / 2 + skew * (font.info.xHeight - 365)),
                                y=font.info.xHeight))
        categories["m"] = "base"

        # Lithuanian į retains its hook when the dot gives way to an accent.
        dotless = font.newGlyph("iogonek.dotless")
        original = font["iogonek"]
        dotless.width = original.width
        dotless.components = deepcopy(original.components)
        dotless.components[0].baseGlyph = "idotless"
        dotless.anchors = deepcopy(font["idotless"].anchors)
        categories[dotless.name] = "base"
        for members in font.groups.values():
            if "iogonek" in members:
                members.append(dotless.name)

        # Ukrainian і and Cyrillic ј share the original i and j drawings.
        # Only remove the dot before a combining mark above. Allow intervening
        # below marks, which precede above marks after Unicode reordering.
        fea = font.features.text
        if fea.count("sub [i j]'") != 2:
            raise ValueError("Review soft-dot substitutions in the ccmp feature")
        bases = "i j iogonek uni0456 uni0458"
        alternates = "idotless jdotless iogonek.dotless idotless jdotless"
        if "uni0133.dotless" in font:
            bases += " uni0133"
            alternates += " uni0133.dotless"
            categories["uni0133.dotless"] = "base"
        fea = fea.replace("sub [i j]'", f"sub [{bases}]'")
        fea = fea.replace("by [idotless jdotless];", f"by [{alternates}];")
        fea = fea.replace("@CombiningNonTopAccents = [", "@CombiningNonTopAccents = [commaaccentcomb ")
        fea = fea.replace("@Uppercase = [", "@Uppercase = [" + " ".join(sorted(caps)) + " ")
        font.features.text = fea
