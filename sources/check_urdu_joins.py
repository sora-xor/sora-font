"""Verify continuous Urdu joins in Sora's shaped TrueType and CFF outlines.

    python sources/check_urdu_joins.py --fonts output/Sora-Urdu
    python sources/check_urdu_joins.py --fonts .build/proof --variable-only --weights 100,375,800

Each sample is one connected group. HarfBuzz places the glyphs, then pathops
checks that the two letter bodies at every join share a positive area of ink.
"""

import argparse
from functools import cache
from itertools import pairwise, product
from pathlib import Path

import pathops
import uharfbuzz as hb

from check import files
from check_urdu import shape


# Include Arabic forms used in borrowed words, plus the Urdu auxiliaries.
DUAL = "بپتٹثجچحخسشصضطظعغفقکگلمنںہھئۂیٻٺټٽهيكىـ"
ALEF = "اآأإٱ"
RIGHT = ALEF + "دڈذرڑزژوؤۃےۓة"
LIGATURES = ["ل" + a for a in ALEF]
SAMPLES = """
مسلسل مُسَلْسَل سلسلہ پھل کھل بچپن ٹھن چشم جھلک گھٹی ٹہنی پنکھ تختی بھلے نیچے کھلیں
تـمـہیـں سنگھ بِسْمِ قلَم جمیل تسلیم کچھ محبت محبّت کھیل پتنگیں ٹھیلے نہیں بـہـت
""".split()


def cases():
    # The prefix switches the first letter from initial to medial. The suffix
    # puts the second letter at the end, on the slope or on the level stretch
    # before the final two rising medial forms.
    for first, second in product(DUAL, [*DUAL, *RIGHT, *LIGATURES]):
        if first == "ل" and second in ALEF:
            continue  # One lam-alef glyph, with no internal join to measure.
        for prefix in ("", "ب"):
            for suffix in ("", "ب", "بب", "ببب") if second in DUAL else ("",):
                yield prefix + first + second + suffix, len(prefix) + 2 + len(suffix)
    for letter in DUAL:
        yield letter * 14, 14
        yield f"نم{letter}س{letter}ت{letter}لہ", 9
        for mark in ("ُ", "ِ", "ُّ"):
            yield letter + mark + "ببب", 4
    for letter in [*DUAL, *RIGHT, *LIGATURES]:
        for mark in ("ُ", "ِ"):
            yield "ب" + letter + mark, 2
    for alef in ALEF:
        yield "مِلَ" + alef, 2
        yield "مستقبل" + alef, 6
    for word in SAMPLES:
        yield word, None


def main_ink(font, gid):
    outline = pathops.Path()
    font.draw_glyph_with_pen(gid, outline.getPen())
    ink = pathops.simplify(outline, clockwise=False)

    # A detached dot or miniature tah can enclose more area than a thin
    # letter. Use the longest bounding box diagonal to identify the body.
    def span(contour):
        left, bottom, right, top = contour.bounds
        return (right - left) ** 2 + (top - bottom) ** 2

    body = max((c for c in ink.contours if not c.clockwise), key=span, default=None)
    if body is None:
        raise ValueError(f"Empty Urdu glyph {font.glyph_to_string(gid)}")
    # Retain counter cutouts, so a join inside a hole cannot pass.
    return pathops.op(ink, body, pathops.PathOp.INTERSECTION)


def positioned(font, text):
    x = 0
    for gid, advance, dx, dy in shape(font, text):
        if advance:  # Shape with the marks in place, then skip their ink.
            yield gid, x + dx, dy
        x += advance


def check(font, label, limit):
    @cache
    def body(gid):
        return main_ink(font, gid)

    seen = set()
    errors = []
    minimum = float("inf")
    for text, expected in cases():
        run = list(positioned(font, text))
        if len(run) < 2 or (expected and len(run) != expected):
            errors.append(f"{text!r} has {len(run)} bases, expected {expected or 'at least two'}")
        for (left, x, y), (right, u, v) in pairwise(run):
            # Measure each distinct pair and offset once, relative to its
            # left glyph. This also keeps path coordinates small in long runs.
            key = left, right, u - x, v - y
            if key in seen:
                continue
            seen.add(key)
            moved = body(right).transform(translateX=u - x, translateY=v - y)
            area = pathops.op(body(left), moved, pathops.PathOp.INTERSECTION).area
            minimum = min(minimum, area)
            if area <= 0:
                errors.append(f"Broken join in {text!r} between {font.glyph_to_string(left)} "
                              f"and {font.glyph_to_string(right)} (dx={u-x}, dy={v-y})")
    print(f"{label} — {len(seen):,} distinct joins, {len(errors)} failures, "
          f"minimum overlap {minimum:.1f} units²", flush=True)
    for detail in errors[:limit]:
        print("  " + detail)
    if len(errors) > limit:
        print(f"  ... {len(errors) - limit} more (increase --limit)")
    return len(errors)


def weights(value):
    try:
        steps = [float(w) for w in value.split(",")]
    except ValueError as error:
        raise argparse.ArgumentTypeError("use comma-separated weights, e.g. 100,400,800") from error
    if not all(100 <= w <= 800 for w in steps):
        raise argparse.ArgumentTypeError("weights must be between 100 and 800")
    return steps


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fonts", type=Path, required=True, help="edition root containing variable/, ttf/ and otf/")
    parser.add_argument("--variable-only", action="store_true", help="skip all static TTFs and OTFs")
    parser.add_argument("--weights", type=weights, default="100,250,400,625,800",
                        help="variable font weights to inspect (default: %(default)s)")
    parser.add_argument("--limit", type=int, default=15, help="error examples per style and weight (default: 15)")
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("--limit must be nonnegative")
    paths = [(args.fonts / rel, weight) for rel, _, weight in files(args.variable_only) if rel.suffix != ".woff2"]
    for path, _ in paths:
        if not path.is_file():
            parser.error(f"missing font {path}")
    failures = 0
    for path, weight in paths:
        face = hb.Face(path.read_bytes())
        if (weight is None) != any(axis.tag == "wght" for axis in face.axis_infos):
            parser.error(f"unexpected weight axis in {path}")
        for step in args.weights if weight is None else (None,):
            font = hb.Font(face)
            label = path.name
            if step is not None:
                font.set_variations({"wght": step})
                label += f" wght={step:g}"
            try:
                failures += check(font, label, args.limit)
            except Exception as error:
                raise RuntimeError(f"{label}: {error}") from error
    if failures:
        raise SystemExit(f"{failures} Urdu join failures across {len(paths)} files")
    print(f"Urdu joins passed in {len(paths)} files, including {len(args.weights)} weights per variable font.")


if __name__ == "__main__":
    main()
