"""Test Sora's Arabic-script additions with actual shaping and outline unions."""

import argparse
from io import BytesIO
from pathlib import Path
from unicodedata import normalize

import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from check_arabic import check_mark_clearance, positioned_paths
from check_urdu import shape as shape_arabic
from metadata import WEIGHTS, static_name, variable_name


# Letters missing from the preceding Sora release, grouped by language.
# Based on Unicode CLDR common/main/{ckb,ug,ps,sd}.xml, plus the Persian
# spelling with U+06C0 and its canonical decomposition U+06D5 U+0654.
LANGUAGES = {
    "fa": ("ۀە", "خانۀ من کتاب‌ها خانهٔ من"),
    "ckb": ("ڕڤڵۆێە", "سڵاو ڕۆژ باش کوردیی ناوەندی"),
    "ug": ("ڭۆۇۈۋېە", "ئۇيغۇرچە ئا ئە ئو ئۇ ئۆ ئۈ ئې ئى"),
    "ps": ("ځڅډړږښګڼۍې", "پښتو ژبه نړۍ"),
    "sd": ("ٿڀڃڄڇڊڌڍڏڙڦڪڱڳڻ", "سنڌي ٻولي جھ گھ"),
}
RIGHT = "ډڊڌڍڏړڕږڙۀۆۇۈۋۍە"
# After union with the join strokes, an attached ring must retain its
# counter and all dots must remain distinct, even in the long hah bowl.
CONTOURS = {
    1: "ڪۍ",
    2: "ځګڵډڊړڕە",
    3: "ڃڄښڻڼېڌڍږۀۆۈ",
    4: "څڱڳڏۇ",
    5: "ٿڀڇڤڙۋ",
    6: "ڦ",
}


def shape(font, language, text, **features):
    return shape_arabic(font, text, language=language, **features)


def check_ink(font, text, expected):
    ink = pathops.Path()
    for glyph, _ in positioned_paths(font, text):
        ink.addPath(glyph)
    ink.simplify()
    count = sum(c.area > 100 for c in ink.contours)
    if count != expected:
        raise ValueError(f"Expected {expected} contours in {text!r}, got {count}")
    return ink.area


def check_arabic_more(font, win_ascent, win_descent):
    areas = {}
    for lang, (letters, sample) in LANGUAGES.items():
        shape(font, lang, sample)
        for char in letters:
            dual = char not in RIGHT
            forms = set()
            for left in ("", "ـ"):
                for right in ("", "ـ") if dual else ("",):
                    text = left + char + right
                    run = shape(font, lang, text)
                    if len(run) != len(text) or any(g[1] <= 0 for g in run):
                        raise ValueError(f"Invalid joining sequence {text!r}")
                    forms.add(run[len(right)][0])
                    for mark in ("َ", "ِ", "ٍ"):
                        marked = left + char + mark + right
                        result = shape(font, lang, marked)
                        if ([g for g in result if g[1]] != run or len(result) != len(run) + 1
                                or result == shape(font, lang, marked, mark=False)):
                            raise ValueError(f"Invalid {lang} mark attachment in {marked!r}")
                        for gid, advance, _, dy in result:
                            if advance:
                                continue
                            box = font.get_glyph_extents(gid)
                            top = dy + box.y_bearing
                            if top > win_ascent or top + box.height < -win_descent:
                                raise ValueError(f"Mark outside Windows metrics in {marked!r}")
                    if text in areas:
                        continue
                    if char == "ێ":
                        expected = 4 if right else 2
                    elif char == "ڭ":
                        expected = 4 if right else 5
                    else:
                        expected = next(n for n, chars in CONTOURS.items() if char in chars)
                    areas[text] = check_ink(font, text, expected)
                    for mark in ("َ", "ِ", "ٍ"):
                        check_mark_clearance(font, left + char + mark + right)
            if len(forms) != (4 if dual else 2):
                raise ValueError(f"Missing {lang} joining form for {char}")
            boundary = "\u200c" if dual else ""
            if shape(font, lang, char + boundary + "ب") != shape(font, lang, "ب") + shape(font, lang, char):
                raise ValueError(f"Invalid {lang} joining boundary for {char}")
    for lang, text in (("fa", "ۀ"), ("fa", "خانۀ من"), ("ug", "ئۇيغۇرچە ئا ئە ئو ئۇ ئۆ ئۈ ئې ئى"),
                       ("ar", " ".join(f"{c} س{c} س{c}س {c}س" for c in "آأؤإئۀۂۓ"))):
        if shape(font, lang, text) != shape(font, lang, normalize("NFD", text)):
            raise ValueError(f"Inconsistent Arabic composition in {text!r}")
    return areas


def check(path):
    with TTFont(path, lazy=True) as source:
        metrics = source["OS/2"].usWinAscent, source["OS/2"].usWinDescent
        if source.flavor == "woff2":
            data = BytesIO()
            source.flavor = None
            source.save(data)
            binary = data.getvalue()
        else:
            binary = path.read_bytes()
    font = hb.Font(hb.Face(binary))
    if not font.face.axis_infos:
        check_arabic_more(font, *metrics)
        return
    previous = {}
    for weight in (100, 200, 300, 400, 445, 500, 600, 700, 800):
        font.set_variations({"wght": weight})
        areas = check_arabic_more(font, *metrics)
        for text, area in areas.items():
            if area <= previous.get(text, 0):
                raise ValueError(f"Ink did not increase at {weight} for {text!r}")
        previous = areas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=Path("fonts"))
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    paths = []
    for italic in (False, True):
        name = variable_name(italic)
        paths.append(args.fonts / "variable" / f"{name}.ttf")
        paths.append(args.fonts / "woff2" / f"{name}.woff2")
        if not args.variable_only:
            for weight in WEIGHTS:
                stem = static_name(weight, italic)
                for fmt in ("ttf", "otf", "woff2"):
                    paths.append(args.fonts / fmt / f"{stem}.{fmt}")
    for path in paths:
        check(path)
    print(f"Checked Arabic extensions for {', '.join(LANGUAGES)} in {len(paths)} fonts")


if __name__ == "__main__":
    main()
