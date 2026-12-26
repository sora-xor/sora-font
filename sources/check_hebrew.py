"""Inspect Hebrew outlines after shaping, including interpolated and hinted fonts."""

import argparse
from functools import cache
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
import pathops
import uharfbuzz as hb

from check import HEBREW_LETTERS, check_hebrew, files, glyph_positions, require


# Use real words alongside isolated collision cases. Test both logical orders
# of dagesh and the vowel so mark reordering cannot hide an attachment error.
SAMPLES = """
שָׁלוֹם עוֹלָם שָׁמַיִם שִׂמְחָה יְרוּשָׁלַיִם עִבְרִית דָּבָר כְּתָב סִפּוּר טוֹב
מֶלֶךְ וַיֵּלֶךְ מִמְּךָ וַיַּךְּ בְּתוֹךְ כָּנָף אֶרֶץ אַףְ חַלּוֹן הַסּוֹף
שֹׂ שֹׁ שֹּׁ שֹּׂ הַּ וּ וֹ וֺ לֹא שָׁלוֹם שָׁלוֹם בַּיִת
אֱֽמֶת אֲֽשֶׁר אֳֽנִיָּה קָֽ קָּֽ קָ֣רָא קָּ֣ קָּ֣ קִ֥ קִּ֖ קָ֑ קַ֖
תֹ֙הוּ֙ וֹ֔ יִ֭רְדְּפוּנִי וַ֚ יָ֭ בְּרֵאשִׁ֖ית הַשָּׁמַ֖יִם יְבָרֶכְךָ֥ וְיִשְׁמְרֶֽךָ׃
""".split()
VOWELS = "ְֱֲֳִֵֶַָׇֹֻ"
WEIGHT_STEPS = range(100, 801, 10)


def inspect(font):
    check_hebrew(font)

    @cache
    def outline(gid):
        path = pathops.Path()
        font.draw_glyph_with_pen(gid, path.getPen())
        # Merge overlapping strokes before counting counters or checking dots
        # inside them. The CFF and TrueType versions use opposite winding.
        path.simplify()
        return path

    for ch in HEBREW_LETTERS + "ׯװױײ׆₪":
        path = outline(font.get_nominal_glyph(ord(ch)))
        count = len(list(path.contours))
        expected = 3 if ch == "ׯ" else 2 if ch in "הםסקװױײ₪" else 1
        require(count == expected and path.area > 0, f"{ch} has {count} contours, expected {expected}")

    def check_text(text):
        x = 0
        run = []
        for info, pos in glyph_positions(font, text, language="he"):
            gid = info.codepoint
            require(gid, f"missing glyph in {text!r}")
            path = outline(gid).transform(1, 0, 0, 1, x + pos.x_offset, pos.y_offset)
            left, low, right, high = path.bounds
            require(-290 <= low < high <= 970, f"{text!r} outside the line box")
            run.append((gid, path, left, low, right, high))
            x += pos.x_advance
        for first, second in combinations(run, 2):
            a, path_a, x0, y0, x1, y1 = first
            b, path_b, l, bottom, r, top = second
            if x1 <= l or r <= x0 or y1 <= bottom or top <= y0:
                continue
            clash = pathops.op(path_a, path_b, pathops.PathOp.INTERSECTION)
            require(clash.area < .5, f"glyphs {a} and {b} collide in {text!r}")

    for text in SAMPLES:
        check_text(text)
    for ch in HEBREW_LETTERS:
        for mark in "ּ\u05C8\u05C9":
            check_text(ch + mark)
        if ch not in "ךםןףץ":
            for vowel in VOWELS:
                check_text(ch + vowel)


def check_file(path, weight):
    with TemporaryDirectory() as tmp:
        sfnt = path
        if path.suffix == ".woff2":
            sfnt = Path(tmp) / "unpacked.ttf"
            ots.sanitize(str(path), str(sfnt), check=True, capture_output=True)
        font = hb.Font(hb.Face(sfnt.read_bytes()))
    for w in WEIGHT_STEPS if weight is None else (weight,):
        if weight is None:
            font.set_variations({"wght": w})
        try:
            inspect(font)
        except ValueError as error:
            raise ValueError(f"{path} at {w}: {error}") from error


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    paths = list(files(args.variable_only))
    for relative, _, weight in paths:
        check_file(args.fonts / relative, weight)
    print(f"Hebrew joins, counters and mark collisions passed in {len(paths)} fonts, "
          f"including {len(WEIGHT_STEPS)} weights per variable font.")
