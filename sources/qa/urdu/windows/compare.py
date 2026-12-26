"""Compare a full DirectWrite log with HarfBuzz on the same release."""

import argparse
from pathlib import Path, PureWindowsPath
import re

import uharfbuzz as hb


def compare(log, root):
    faces, runs = set(), set()
    differing, largest = 0, 0
    lines = log.read_text(encoding="utf-8-sig").splitlines()
    for line in lines:
        if line.startswith("Checking "):
            path, weight = line[9:].rsplit(" wght=", 1)
            parts = PureWindowsPath(path).parts
            folder, name = parts[-2:]
            if folder not in {"ttf", "otf", "variable"}:
                raise ValueError(path)
            face = folder, name, int(weight)
            faces.add(face)
            font = hb.Font(hb.Face((root / folder / name).read_bytes()))
            if folder == "variable":
                font.set_variations({"wght": float(weight)})
        if not line.startswith(("  ur ", "  ar ")):
            continue
        lang, sample, *values = line.split("  ink")[0].split()
        runs.add((face, lang, sample))
        buf = hb.Buffer()
        buf.add_str(sample)
        buf.guess_segment_properties()
        buf.language = lang
        hb.shape(font, buf)
        # DirectWrite lists this RTL run in logical order. Its horizontal
        # offset is positive in the reading direction, toward the left.
        expected = [(i.codepoint, p.x_advance, -p.x_offset, p.y_offset)
                    for i, p in zip(buf.glyph_infos, buf.glyph_positions)][::-1]
        actual = [tuple(map(float, re.split("[:@,]", item))) for item in values]
        if [g[:2] for g in actual] != [g[:2] for g in expected]:
            raise ValueError(f"{face} {lang} {sample} glyph or advance mismatch")
        error = max(abs(a[k] - b[k]) for a, b in zip(actual, expected) for k in (2, 3))
        if error > 1:
            raise ValueError(f"{face} {lang} {sample} offset difference {error:g}")
        if error:
            print(f"{face} {lang} {sample} offset difference {error:g}")
            differing += 1
        largest = max(largest, error)
    if len(faces) != 48 or len(runs) != 48 * 14 or "PASS 48 face instances, 0 failures" not in lines:
        raise ValueError("Incomplete or failed DirectWrite run")
    print(f"{len(runs)} runs, {differing} with offset differences, maximum {largest:g} font units")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("fonts", type=Path)
    args = parser.parse_args()
    compare(args.log, args.fonts)
