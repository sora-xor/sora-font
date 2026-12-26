"""Keep Sora's italic ogoneks attached to their optically spaced bases."""


def _anchor(glyph, name):
    return next(a for a in glyph.anchors if a.name == name)


def extend(masters, italic):
    # The upright components already follow these anchors. The italic source
    # kept upright offsets on several letters, leaving gaps at thin weights.
    if not italic:
        return
    for font in masters.values():
        for name in ("Aogonek", "Eogonek", "Iogonek", "Uogonek", "Iogonek.salt",
                     "aogonek", "eogonek", "iogonek", "uogonek", "uogonek.salt"):
            base, hook = font[name].components
            letter = font[base.baseGlyph]
            mark = _anchor(font[hook.baseGlyph], "_ogonek")
            if letter.name == "i":
                # Only dotless i has an ogonek anchor. Its stem is offset
                # from the dotted form, so align the two bottom anchors.
                undotted = font["idotless"]
                target = _anchor(undotted, "ogonek")
                x = target.x + _anchor(letter, "bottom").x - _anchor(undotted, "bottom").x
            else:
                target = _anchor(letter, "ogonek")
                x = target.x
            hook.transformation = (1, 0, 0, 1, x - mark.x, target.y - mark.y)
