"""Common Latin and Cyrillic regression tests used by Sora JP."""

import uharfbuzz as hb

SIGNS = "₺₽₸₮₴₹₩₿"
# Unicode CLDR exemplar letters for ba, including Bashkir Ҡ (distinct from Kazakh Қ).
BASHKIR = "АӘБВГҒДҘЕЁЖЗИЙКҠЛМНҢОӨПРСҪТУҮФХҺЦЧШЩЪЫЬЭЮЯ"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def glyph_positions(font, text, *, language=None, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    if language:
        buf.language = language
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    return zip(buf.glyph_infos, buf.glyph_positions)


def shape(font, text, **features):
    return [(i.codepoint, p.x_advance) for i, p in glyph_positions(font, text, **features)]


def check_bashkir(font):
    letters = BASHKIR + BASHKIR.lower()
    glyphs = shape(font, letters, language="ba")
    require(len(glyphs) == len(letters), "unexpected Bashkir substitution")
    bounds = {}
    for char, (gid, advance) in zip(letters, glyphs):
        box = font.get_glyph_extents(gid)
        require(gid and advance > 0 and box and box.width > 0 and box.height < 0,
                f"missing or blank Bashkir {char} U+{ord(char):04X}")
        bounds[char] = box
    require(len({gid for gid, _ in glyphs}) == len(letters), "expected distinct Bashkir letters")
    for char, base in zip("Ҡҡ", "Кк"):
        arm, plain = bounds[char], bounds[base]
        require(arm.width > plain.width and arm.height == plain.height and arm.y_bearing == plain.y_bearing,
                f"expected a top arm and no descender on Bashkir {char}")
    for char, base in zip("ҘҙҪҫ", "ЗзСс"):
        hook, plain = bounds[char], bounds[base]
        require(-290 <= hook.y_bearing + hook.height < plain.y_bearing + plain.height,
                f"incorrect descender on {char}")
    words = "Башҡорт теле, йондоҙ, ҡыҫҡа"
    require(all(gid for gid, _ in shape(font, words, language="ba")), f"missing glyph in {words!r}")


def check_currency(font):
    """Check the normal and tabular drawings in the current weight."""
    seen = set()
    for tabular in (False, True):
        signs = shape(font, SIGNS, tnum=tabular)
        require(len(signs) == len(SIGNS), f"unexpected currency substitution with tnum={tabular}")
        for char, (gid, advance) in zip(SIGNS, signs):
            label = f"{char} U+{ord(char):04X} with tnum={tabular}"
            require(gid and gid not in seen, f"missing or duplicate currency glyph for {label}")
            seen.add(gid)
            box = font.get_glyph_extents(gid)
            require(box and box.width > 0 and box.height < 0, f"blank currency glyph for {label}")
            require(advance == 676 if tabular else advance > 0, f"incorrect advance {advance} for {label}")
        require(shape(font, SIGNS, tnum=tabular, zero=True) == signs,
                f"slashed zero changes currency signs with tnum={tabular}")
