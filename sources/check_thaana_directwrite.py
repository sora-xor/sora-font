"""Check multilingual Sora's Divehi shaping using Microsoft DirectWrite output."""

import argparse
from math import isfinite
from pathlib import Path, PureWindowsPath
import subprocess
from tempfile import TemporaryDirectory

from check_thaana import LETTERS, MARKS, check_language, load_font, shape
from metadata import WEIGHTS, static_name, variable_name

# Include two interpolations and the italic punctuation regression at 445.
VARIABLE_WEIGHTS = sorted({*WEIGHTS, 375, 445, 625})
PAIRS = tuple(chr(letter) + chr(mark) for letter in LETTERS for mark in MARKS)
SAMPLES = (
    "ދިވެހި ބަސް", "މާލެ", "ރާއްޖެ", "ހުޅުމާލެ", "ބާ އަތޮޅު",
    "ދިވެހި ރާއްޖެ، މާލެ؟", "ތާވީ", "ވޫ ތީ ޱް", "ޤޫ ފޭ ޕޫ",
    "`ޤޫ", "`ޤޭ", "`ފޫ", "`ފޭ", "`ޕޫ", "`ޕޭ",
)
TEXTS = PAIRS + SAMPLES


def faces(folder, variable_only):
    for italic in (False, True):
        path = folder / "variable" / (variable_name(italic) + ".ttf")
        for weight in VARIABLE_WEIGHTS:
            yield path, weight
    if not variable_only:
        for fmt in ("ttf", "otf"):
            for italic in (False, True):
                for weight in WEIGHTS:
                    yield folder / fmt / (static_name(weight, italic) + "." + fmt), 0


def prepare(folder, variable_only, output):
    with output.open("w", encoding="utf-8", newline="\n") as manifest:
        for path, weight in faces(folder, variable_only):
            for text in TEXTS:
                print(PureWindowsPath(path), weight, text, sep="\t", file=manifest)


def compare(font, text, row):
    height, width, *glyphs = row.split()
    metrics = font.get_font_extents("rtl")
    if int(height) != metrics.ascender - metrics.descender + metrics.line_gap or not isfinite(float(width)):
        raise ValueError(f"Unexpected line height {height}")
    # HarfBuzz returns visual order. DirectWrite returns the same RTL run in
    # logical order, with the probe reporting origins from the left edge.
    expected = shape(font, text)
    if len(glyphs) != len(text) or len(expected) != len(text):
        raise ValueError(f"Incorrect number of glyphs in {text!r}")
    pen = 0
    max_error = 0
    for (gid, pos), actual in zip(expected, reversed(glyphs), strict=True):
        index, x, y, advance = actual.split(",")
        if not all(isfinite(float(v)) for v in (x, y, advance)):
            raise ValueError(f"Non-finite position in {text!r}")
        if not gid or int(index) != gid:
            raise ValueError(f"Incorrect glyph in {text!r}: {index} vs {gid}")
        # A combining vowel must have exactly zero advance. Interpolation
        # can round an anchor or a base advance to a neighboring design unit.
        if (not pos.x_advance and float(advance)) or abs(float(advance) - pos.x_advance) > 1:
            raise ValueError(f"Incorrect advance for glyph {gid} in {text!r}: {advance}")
        dx = abs(float(x) - pen - pos.x_offset)
        dy = abs(float(y) - pos.y_offset)
        if max(dx, dy) > 2:
            raise ValueError(f"Glyph {gid} in {text!r} at {(x, y)}, expected "
                             f"{(pen + pos.x_offset, pos.y_offset)}")
        max_error = max(max_error, dx, dy, abs(float(advance) - pos.x_advance))
        pen += pos.x_advance
    if abs(float(width) - pen) > 2:
        raise ValueError(f"Width {width} vs {pen} in {text!r}")
    return len(glyphs), max_error


def check_completion(log, runs):
    # The probe prints positions before rasterizing the final row. Check its
    # end-of-run message separately so a partial capture cannot pass as ink.
    expected = f"Shaped {runs} runs, rasterized {3 * runs} samples"
    summaries = [line for line in log.splitlines() if line.startswith("Shaped ")]
    if summaries != [expected] or any("FAIL -" in line for line in log.splitlines()):
        raise ValueError(f"Missing or inconsistent DirectWrite completion log, expected {expected!r}")
    print(expected)


def verify(folder, variable_only, results, log=None):
    previous = None
    count = glyph_count = 0
    largest = 0
    with results.open(encoding="utf-8") as rows:
        for path, weight in faces(folder, variable_only):
            if path != previous:
                font = load_font(path)
                check_language(font.face)
                previous = path
            if weight:
                font.set_variations({"wght": weight})
            for text in TEXTS:
                try:
                    length, delta = compare(font, text, rows.readline())
                    glyph_count += length
                    largest = max(largest, delta)
                except ValueError as error:
                    raise ValueError(f"{path} at {weight or 'static'}: {error}") from error
            count += 1
        if rows.read().strip():
            raise ValueError("Unexpected extra DirectWrite output")
    if log is not None:
        check_completion(log, count * len(TEXTS))
    print(f"Verified positions for {count} instances, {count * len(PAIRS)} Divehi pairs "
          f"and {count * len(SAMPLES)} text samples.")
    print(f"Compared {glyph_count} glyphs. Maximum difference in positions or advances "
          f"was {largest:g} design units.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=Path("fonts"))
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--dwritecore", action="store_true", help="Use the Windows App SDK DLL beside the EXE")
    parser.add_argument("--log", type=Path, help="Check probe completion in result.txt alongside --verify")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--prepare", type=Path, help="Create input for a separate Windows machine")
    modes.add_argument("--verify", type=Path, help="Read positions from a separate Windows machine")
    modes.add_argument("--exe", type=Path, help="Run the compiled DirectWrite probe locally")
    args = parser.parse_args()
    if args.log and not args.verify:
        parser.error("--log requires --verify")
    if args.prepare:
        prepare(args.fonts, args.variable_only, args.prepare)
    elif args.verify:
        log = args.log.read_text(encoding="utf-8", errors="replace") if args.log else None
        verify(args.fonts, args.variable_only, args.verify, log)
    else:
        with TemporaryDirectory() as tmp:
            manifest, results = Path(tmp) / "input.tsv", Path(tmp) / "output.txt"
            prepare(args.fonts.resolve(), args.variable_only, manifest)
            command = [args.exe.resolve()]
            if args.dwritecore:
                command.append("--dwritecore")
            with results.open("wb") as out:
                proc = subprocess.run([*command, manifest], stdout=out, stderr=subprocess.PIPE)
            log = proc.stderr.decode("utf-8", errors="replace")
            if proc.returncode:
                raise SystemExit(f"DirectWrite exited with {proc.returncode}\n{log}")
            verify(args.fonts, args.variable_only, results, log)


if __name__ == "__main__":
    main()
