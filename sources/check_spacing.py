"""Check real HarfBuzz positions against the two variable fonts' outlines."""

import argparse
from pathlib import Path

import pathops
import uharfbuzz as hb

from extensions.spacing import _PAIRS


ROOT = Path(__file__).resolve().parent.parent
# Keep examples independent of the exception list so deleting a rule cannot
# remove the corresponding word from the regression test.
WORDS = (
    "KAIKKI", "SEKÄ", "Kx’Âi", "KX’ÂI", "JEBKĀDA", "TAKĄ", "KÀN", "KǍ",
    "Tïis", "Tî", "Tì", "Wî", "Vî", "kêfî", "piçûkdîtina", "BÊÎ", "Yìí",
    "Yï", "Zïängö", "Zĩĩg", "ZĨĨG", "’î", "veľký", "poďte", "keďže",
    "ďalší", "voľba", "loďka", "„Pojď!“", "Київ", "її", "Қазақстан", "ЖЖ",
)
# These top marks should float above the stem. Cedillas and ogoneks are
# intentionally attached to the base, so avoid testing their joins as gaps.
ACCENTS = ("i\u0307\u0301", "j\u0307\u0300", "į\u0307\u0303", "į́", "ĳ́", "і́", "ј́")


def check_weight(font, samples, label):
    outlines = {}

    def outline(gid):
        if gid not in outlines:
            path = pathops.Path()
            font.draw_glyph_with_pen(gid, path.getPen())
            path.simplify()
            outlines[gid] = path, path.bounds
        return outlines[gid]

    for text in samples:
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(font, buffer)
        previous = []
        advance = 0
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
            if not info.codepoint:
                raise ValueError(f"{label}: missing character in {text!r}")
            path, bounds = outline(info.codepoint)
            x = advance + position.x_offset
            y = position.y_offset
            for other, (left, bottom, right, top), ox, oy in previous:
                dx, dy = x - ox, y - oy
                if (bounds[0] + dx >= right or bounds[2] + dx <= left
                        or bounds[1] + dy >= top or bounds[3] + dy <= bottom):
                    continue
                moved = path.transform(1, 0, 0, 1, dx, dy)
                shared = pathops.op(other, moved, pathops.PathOp.INTERSECTION)
                if abs(shared.area) > 0.001:
                    raise ValueError(f"{label}: overlapping outlines in {text!r} at {shared.bounds}")
            previous.append((path, bounds, x, y))
            advance += position.x_advance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    args = parser.parse_args()
    pairs = {a + b for left, right, *_ in _PAIRS for a in left for b in right}
    samples = sorted(pairs.union(WORDS, ACCENTS))
    weights = range(100, 801, 25)
    for name in ("Sora[wght].ttf", "Sora-Italic[wght].ttf"):
        path = args.fonts / "variable" / name
        font = hb.Font(hb.Face(path.read_bytes()))
        for weight in weights:
            font.set_variations({"wght": weight})
            check_weight(font, samples, f"{name} at {weight}")
    print(f"Spacing passed for {len(pairs)} pairs and {len(WORDS) + len(ACCENTS)} examples "
          f"at {len(weights)} weights in both variable fonts.")


if __name__ == "__main__":
    main()
