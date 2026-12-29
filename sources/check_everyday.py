"""Check the currency, math, UI and small figures in compiled Sora fonts."""

import argparse
from pathlib import Path

import pathops

from check import DIGITS, ROOT, files, load_font, require, shape


# Exterior and interior contours after overlaps are merged. In particular,
# the two bars of ₱ need three open spaces inside the P at every weight.
CURRENCIES = {"₼": 1, "₫": 3, "₱": 4, "₦": 5, "₵": 2, "₨": 3, "₭": 1}
SYMBOLS = "←↑→↓↔↗✓✗○●≠≈∞√∑∫"
SUPERSCRIPT = "⁰¹²³⁴⁵⁶⁷⁸⁹"
SUBSCRIPT = "₀₁₂₃₄₅₆₇₈₉"
FRACTIONS = {"⅓": "1/3", "⅔": "2/3", "⅛": "1/8", "⅜": "3/8", "⅝": "5/8", "⅞": "7/8"}


def _ink(font, gid):
    path = pathops.Path()
    font.draw_glyph_with_pen(gid, path.getPen())
    return path


def check_tabular_scripts(font):
    """Check the nine new numeral systems, including both local rupee signs."""
    from check import glyph_positions

    cell = 676
    require(shape(font, "0", tnum=True)[0][1] == cell, "Latin tabular grid changed")
    for lang, zero, sign in (
        ("pa", 0x0A66, ""), ("gu", 0x0AE6, "૱"), ("or", 0x0B66, ""),
        ("ta", 0x0BE6, "௹"), ("te", 0x0C66, ""), ("kn", 0x0CE6, ""),
        ("ml", 0x0D66, ""), ("si", 0x0DE6, ""), ("lo", 0x0ED0, ""),
    ):
        text = sign + "".join(map(chr, range(zero, zero + 10)))
        normal = list(glyph_positions(font, text, language=lang))
        tabular = list(glyph_positions(font, text, language=lang, tnum=True))
        require(len(normal) == len(tabular) == len(text), f"unexpected figure substitution for {lang}")
        for char, (base, pos), (alt, grid) in zip(text, normal, tabular, strict=True):
            label = f"{lang} U+{ord(char):04X}"
            require(base.codepoint and pos.x_advance > 0 and abs(_ink(font, base.codepoint).area) > 0,
                    f"missing default figure for {label}")
            require(alt.codepoint and alt.codepoint != base.codepoint and grid.x_advance == cell,
                    f"missing {cell}-unit tabular alternate for {label}")
            ink = _ink(font, alt.codepoint)
            require(abs(ink.area) > 0, f"blank tabular figure for {label}")
            left, _, right, _ = ink.bounds
            require(0 <= left + grid.x_offset < right + grid.x_offset <= cell,
                    f"tabular ink outside cell for {label}: {ink.bounds}, offset {grid.x_offset}")


def check_instance(font):
    if font.get_nominal_glyph(0x0A66):
        check_tabular_scripts(font)
    chars = "".join(CURRENCIES) + SYMBOLS + SUPERSCRIPT + SUBSCRIPT + "".join(FRACTIONS)
    gids = {font.get_nominal_glyph(ord(char)) for char in chars}
    require(None not in gids and 0 not in gids and len(gids) == len(chars), "missing or duplicated glyph")
    for char, (gid, advance) in zip(chars, shape(font, chars), strict=True):
        box = font.get_glyph_extents(gid)
        require(gid and advance > 0 and box and box.width > 0 and box.height < 0, f"blank {char}")

    for char, (gid, _) in zip(SYMBOLS, shape(font, SYMBOLS), strict=True):
        outline = _ink(font, gid)
        outline.simplify()
        expected = {"∞": 3, "○": 2, "≈": 2}.get(char, 1)
        require(len(list(outline.contours)) == expected, f"check contours in {char}")

    for case in (False, True):
        require(shape(font, "‐‑", case=case) == shape(font, "-", case=case) * 2,
                "hyphens do not share the text and case forms")
    for feature, encoded in (("sups", SUPERSCRIPT), ("subs", SUBSCRIPT)):
        reference = shape(font, encoded)
        for extras in ({}, {"tnum": True, "ss01": True, "zero": True}):
            require(shape(font, DIGITS, **{feature: True}, **extras) == reference,
                    f"{feature} differs from {encoded} with {extras}")
        for gid, _ in reference:
            box = font.get_glyph_extents(gid)
            bottom = box.y_bearing + box.height
            require(bottom > 360 if feature == "sups" else -250 < bottom < -100,
                    f"incorrect vertical position for {feature}")

    for char, text in FRACTIONS.items():
        # The encoded whole contains the three nominal advances. Live
        # fractions can also kern individual digits against the slash.
        parts = shape(font, text, frac=True, kern=False)
        require(len(parts) == 3 and all(gid for gid, _ in parts), f"missing parts for {text}")
        gid, advance = shape(font, char)[0]
        require(abs(advance - sum(width for _, width in parts)) <= 2, f"advance mismatch for {char}")
        area = sum(abs(_ink(font, part).area) for part, _ in parts)
        require(abs(abs(_ink(font, gid).area) - area) < area * .02, f"ink mismatch for {char}")

    for tabular in (False, True):
        eq = shape(font, "=", tnum=tabular)[0][1]
        require(all(width == eq for _, width in shape(font, "≠≈", tnum=tabular)), "operator widths differ")
        signs = shape(font, "".join(CURRENCIES), tnum=tabular)
        require(len(set(signs)) == len(CURRENCIES), "currency substitution lost a symbol")
        if tabular:
            grid = shape(font, "0", tnum=True)[0][1]
            require(all(width == grid for _, width in signs), "incorrect currency grid")
        # Keep the currency signs clear of neighboring numbers even in
        # tightly spaced ExtraBold italics, before and after an amount.
        digits = shape(font, DIGITS, tnum=tabular)
        numbers = [_ink(font, gid) for gid, _ in digits]
        for char, (gid, width) in zip(CURRENCIES, signs, strict=True):
            sign = _ink(font, gid)
            sign.simplify()
            require(len(list(sign.contours)) == CURRENCIES[char] and abs(sign.area) > 1000,
                    f"check contours and counters in {char} tnum={tabular}")
            for number, (_, step) in zip(numbers, digits, strict=True):
                for dx in (width, -step):
                    shifted = number.transform(1, 0, 0, 1, dx, 0)
                    overlap = pathops.op(sign, shifted, pathops.PathOp.INTERSECTION)
                    require(abs(overlap.area) < .01, f"{char} touches digits with tnum={tabular}")


def check_family(root, variable_only):
    count = 0
    index_chars = None
    for rel, _, static in files(variable_only):
        font = load_font(root / rel)
        if font.get_nominal_glyph(0x12000):
            if index_chars is None:
                # The only non-printing fields in the TSV are separators.
                index = (ROOT / "documentation/CuneiformIndex.tsv").read_text(encoding="utf-8")
                index_chars = set(map(ord, index)) - {9, 10, 13}
            missing = index_chars.difference(font.face.unicodes)
            require(not missing, f"{rel} lacks cuneiform index characters {sorted(missing)}")
        for weight in ([static] if static else range(100, 801, 50)):
            if not static:
                font.set_variations({"wght": weight})
            try:
                check_instance(font)
            except ValueError as error:
                raise ValueError(f"{rel} at {weight}: {error}") from error
            count += 1
    print(f"Passed Sora symbol, currency and small figure checks at {count} instances.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    check_family(args.fonts, args.variable_only)
