"""Verify private Sora files using the glyph positions produced by DirectWrite."""

import argparse
from pathlib import Path, PureWindowsPath
import subprocess
from tempfile import TemporaryDirectory

import pathops
import uharfbuzz as hb

from check_burmese import CLEARANCE_CASES, _touching, shape
from check_burmese_macos import SAMPLES, visible_runs
from metadata import static_name, variable_name, WEIGHTS as NAMED_WEIGHTS

PAIRS = {text: (count, a, b) for text, count, a, b in CLEARANCE_CASES}
WEIGHTS = (100, 200, 300, 375, 400, 500, 600, 625, 700, 800)


def cases(folder):
    for italic in (False, True):
        path = folder / "variable" / (variable_name(italic) + ".ttf")
        for weight in WEIGHTS:
            for text in SAMPLES:
                yield path, weight, text
    for fmt in ("ttf", "otf"):
        for italic in (False, True):
            for weight in NAMED_WEIGHTS:
                path = folder / fmt / (static_name(weight, italic) + "." + fmt)
                for text in SAMPLES:
                    yield path, 0, text


def prepare(folder, output):
    with output.open("w", encoding="utf-8", newline="\n") as f:
        for path, weight, text in cases(folder):
            print(PureWindowsPath(path), weight, text, sep="\t", file=f)


def outline(font, glyph):
    gid, x, y = glyph
    path = pathops.Path()
    font.draw_glyph_with_pen(gid, path.getPen())
    path.simplify()
    return path.transform(translateX=x, translateY=y)


def alternate_anchor(font, text, index, glyphs):
    # In နှုံ DirectWrite can attach the upper sign to NA instead of
    # spacing U. Derive that second valid position from the same face.
    if text == "ပေါ်နှုံ" and index == 6:
        run = shape(font, "နှံ")
        return (glyphs[3][1] + sum(g[1] for g in run[:-1]) + run[-1][2], run[-1][3])
    # After WA + HA DirectWrite can leave AI at its designed default
    # origin, the end of the preceding syllable's advance.
    if text == "ရွှဲ" and index == 2:
        return (sum(g[1] for g in shape(font, text)), 0)
    return None


def verify_run(font, text, row, distance):
    expected, observed = visible_runs(font, text, row)
    alternatives = 0
    for i, ((gid, x, y), (_, cx, cy)) in enumerate(zip(expected, observed, strict=True)):
        if max(abs(x - cx), abs(y - cy)) <= 2:
            continue
        anchor = alternate_anchor(font, text, i, expected)
        if not anchor or max(abs(anchor[0] - cx), abs(anchor[1] - cy)) > 2:
            raise ValueError(f"{text!r} glyph {gid} at {(cx, cy)}, expected {(x, y)}")
        mark = outline(font, observed[i])
        base = outline(font, observed[3 if text == "ပေါ်နှုံ" else 0])
        center = (mark.bounds[0] + mark.bounds[2]) / 2
        if not base.bounds[0] < center < base.bounds[2] or mark.bounds[1] <= base.bounds[3]:
            raise ValueError(f"upper mark detached or too low in {text!r}")
        if any(_touching(mark, outline(font, glyph)) for j, glyph in enumerate(observed) if i != j):
            raise ValueError(f"upper mark collides in {text!r}")
        alternatives += 1
    if text in PAIRS:
        count, a, b = PAIRS[text]
        if len(observed) != count or _touching(outline(font, observed[a]), outline(font, observed[b])):
            raise ValueError(f"missing or colliding outlines in {text!r}")
    if text == "ကြယ်ရောင်":
        first = [outline(font, glyph) for glyph in observed]
        second = [path.transform(translateY=-distance) for path in first]
        if any(_touching(a, b) for a in first for b in second):
            raise ValueError(f"default line spacing causes a collision in {text!r}")
    return alternatives


def check(folder, results):
    previous = None
    count = anchors = clearances = 0
    heights = set()
    with results.open(encoding="utf-8") as f:
        for (path, weight, text), line in zip(cases(folder), f, strict=True):
            if path != previous:
                font = hb.Font(hb.Face(path.read_bytes()))
                previous = path
            if weight:
                font.set_variations({"wght": weight})
            height, row = line.rstrip().split(" ", 1)
            metrics = font.get_font_extents("ltr")
            step = metrics.ascender - metrics.descender + metrics.line_gap
            if int(height) != step or step < 1700:
                raise ValueError(f"{path} DirectWrite line step {height}, HarfBuzz {step}, minimum 1700")
            heights.add(step)
            try:
                anchors += verify_run(font, text, row, step)
            except ValueError as error:
                raise ValueError(f"{path} at {weight or 'static weight'}: {error}") from error
            count += 1
            clearances += text in PAIRS or text == "ကြယ်ရောင်"
    if len(heights) != 1:
        raise ValueError(f"Inconsistent line spacing across faces: {heights}")
    print(f"DirectWrite passed {count} Burmese runs, {clearances} clearance checks, "
          f"{anchors} alternate anchor placements. Line step {heights.pop()} units.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--prepare", type=Path, help="write the input TSV for a separate test machine")
    modes.add_argument("--verify", type=Path, help="read the output from a separate test machine")
    modes.add_argument("--exe", type=Path, help="run the compiled Windows probe locally")
    parser.add_argument("--dwritecore", action="store_true", help="use the App SDK engine alongside the EXE")
    args = parser.parse_args()
    if args.prepare:
        prepare(args.fonts, args.prepare)
    elif args.verify:
        check(args.fonts, args.verify)
    else:
        with TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "inputs.tsv"
            results = Path(tmp) / "positions.txt"
            prepare(args.fonts, manifest)
            command = [args.exe.resolve()]
            if args.dwritecore:
                command.append("--dwritecore")
            with results.open("wb") as f:
                subprocess.run([*command, manifest], stdout=f, check=True)
            check(args.fonts, results)


if __name__ == "__main__":
    main()
