"""Check the topology of the corrected outlines throughout Sora's weight range."""

import argparse
import unicodedata
from pathlib import Path

import pathops
import uharfbuzz as hb

from metadata import variable_name


# Counts after union, including counters and dots. A detached ogonek and a
# pinhole in a comparison sign each introduce an extra contour.
CONTOURS = {
    "ẞ": 1, "*": 1, "<": 1, ">": 1, "≤": 2, "≥": 2,
    "Ą": 2, "Ę": 1, "Į": 1, "Ų": 1, "ą": 2, "ę": 2, "į": 2, "ų": 1,
    "Ҙ": 1, "ҙ": 1, "Ҡ": 1, "ҡ": 1, "Ҫ": 1, "ҫ": 1,
    "Ĳ": 2, "ĳ": 4, "Ŀ": 2, "ŀ": 2, "ſ": 1, "Ʒ": 1,
    "Ǎ": 3, "ǎ": 3, "Ǔ": 2, "ǔ": 2, "Ǥ": 1, "ǥ": 2,
    "Ǧ": 2, "ǧ": 3, "Ǩ": 2, "ǩ": 2, "Ǯ": 2, "ǯ": 2,
    "Ǿ": 4, "ǿ": 4, "Ȟ": 2, "ȟ": 2, "ʒ": 1, "ʻ": 1,
    "Ѣ": 2, "ѣ": 2, "Ѫ": 2, "ѫ": 2, "Ҕ": 1, "ҕ": 1,
    "Ҝ": 1, "ҝ": 1, "Ҥ": 1, "ҥ": 1, "Ҹ": 1, "ҹ": 1,
    "Ӏ": 1, "Ӊ": 1, "ӊ": 1, "ӏ": 1, "Ӑ": 3, "ӑ": 3,
    "Ӕ": 2, "ӕ": 3, "Ӗ": 2, "ӗ": 3, "Ӝ": 3, "ӝ": 3,
    "Ӟ": 3, "ӟ": 3, "Ӥ": 3, "ӥ": 3, "Ӧ": 4, "ӧ": 4,
    "Ӱ": 3, "ӱ": 3, "Ӳ": 3, "ӳ": 3, "Ӵ": 3, "ӵ": 3,
}
CURRENCY = {"₺": 1, "₽": 2, "₸": 2, "₮": 1, "₴": 1, "₹": 1, "₩": 7, "₿": 3}


def positions(font, char, **features):
    text = hb.Buffer()
    text.add_str(char)
    text.guess_segment_properties()
    hb.shape(font, text, features)
    return [(g.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for g, p in zip(text.glyph_infos, text.glyph_positions)]


def check(font, char, expected, *, base_only=False, **features):
    run = positions(font, char, **features)
    if len(run) != (2 if base_only else 1) or any(not g[0] for g in run):
        raise ValueError(f"Missing character {char}")
    outline = pathops.Path()
    font.draw_glyph_with_pen(run[0][0], outline.getPen())
    outline.simplify()
    count = len(list(outline.contours))
    if count != expected or not outline.area:
        raise ValueError(f"{char} {features} has {count} contours, expected {expected}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    args = parser.parse_args()
    weights = range(100, 801, 10)
    comparisons = 0
    for italic in (False, True):
        path = args.fonts / "variable" / (variable_name(italic) + ".ttf")
        font = hb.Font(hb.Face(path.read_bytes()))
        letters = (chr(cp) for cp in font.face.unicodes if cp < 0x2000 and chr(cp).isalpha())
        pairs = [(ch, unicodedata.normalize("NFD", ch)) for ch in letters
                 if not unicodedata.is_normalized("NFD", ch)]
        for weight in weights:
            font.set_variations({"wght": weight})
            try:
                for char, expected in CONTOURS.items():
                    check(font, char, expected)
                for char, expected in CURRENCY.items():
                    check(font, char, expected, tnum=False)
                    check(font, char, expected, tnum=True)
                check(font, "*", 3, ss01=True)
                check(font, "ų", 1, ss01=True)
                check(font, "Į", 1, ss01=True)
                # Count the base alone to catch a lingering dot or a loose hook.
                for accented, expected in (("į́", 1), ("ĳ́", 2), ("і́", 1), ("ј́", 1)):
                    check(font, accented, expected, base_only=True)
                for char, decomposed in pairs:
                    if positions(font, char) != positions(font, decomposed):
                        raise ValueError(f"Decomposed {char} shapes differently")
                    comparisons += 1
            except ValueError as error:
                raise ValueError(f"{path.name} at {weight}: {error}") from error
    count = len(CONTOURS) + 2 * len(CURRENCY) + 3
    print(f"Checked {count} outlines at {len(weights)} weights in both styles.")
    print(f"Checked {comparisons} decomposed spellings and {8 * len(weights)} soft-dotted bases.")


if __name__ == "__main__":
    main()
