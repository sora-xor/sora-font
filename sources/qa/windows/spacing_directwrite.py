"""Prepare and verify reproducible system DirectWrite proofs of multilingual Sora."""

import argparse
import csv
import hashlib
import math
import re
import sys
from pathlib import Path, PureWindowsPath

import pathops
import uharfbuzz as hb
from fontTools import unicodedata
from fontTools.ttLib import TTFont
from PIL import Image

SOURCES = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SOURCES))
from check import files
from check_multilingual_spacing import EXTENDED, MONGOLIAN_JOINS, SAMPLES


WEIGHTS = (100, 200, 300, 400, 437, 500, 600, 625, 700, 800)
DESKTOP = tuple((p, italic, w) for p, italic, w in files() if p.suffix in (".ttf", ".otf"))
SCRIPTS = set("Latn Cyrl Hebr Arab Thaa Armn Geor Ethi Deva Beng Thai Mymr Khmr Tibt Mong Xsux Pcun Ugar Xpeo".split())
QUOTES = ("ခေါ်”", "ခေါ်’", 'ခေါ်"', "ခေါ်'")
PUNCTUATION = tuple("ခေါ်" + sign for sign in "%!})/?]")


def examples():
    code = (SOURCES / "check_multilingual_windows.cs").read_text(encoding="utf-8")
    rows = re.findall(r'\{\s*"([^"]*)",\s*"([^"]+)"\s*\}', code.split("Samples = {", 1)[1].split("};", 1)[0])
    desktop = []
    for locale, text in rows:
        script, = {unicodedata.script(c) for c in text} - {"Zyyy", "Zinh"}
        desktop.append((script, locale, text))
    if len(desktop) != 23 or {script for script, *_ in desktop} != SCRIPTS:
        raise ValueError("Unexpected desktop test coverage")
    yield from desktop
    for script, language, _, *texts in SAMPLES + EXTENDED:
        for text in texts:
            yield script, language, text
    for text in MONGOLIAN_JOINS:
        yield "Mong", "mn", text


def inputs(fonts, quotes):
    manifest = []
    samples = tuple(examples())
    representatives = {}
    for script, _, text in samples:
        for c in text:
            if unicodedata.script(c) == script:
                representatives.setdefault(script, c)
    if len(DESKTOP) != 34:
        raise ValueError("Expected 34 desktop files")
    for path, italic, weight in DESKTOP:
        font = fonts / path
        manifest.append(f"{hashlib.sha256(font.read_bytes()).hexdigest()}  {path.as_posix()}")
        with TTFont(font, lazy=True) as tt:
            cmap = tt.getBestCmap()
            if len(cmap) != 4349 or any(ord(c) not in cmap for _, _, text in samples for c in text):
                raise ValueError(f"Missing coverage in {font}")
            if ("fvar" in tt) != (weight is None):
                raise ValueError(f"Unexpected variation status in {font}")
    lines = []
    for path, italic, weight in DESKTOP:
        for axis in (0,) if weight else WEIGHTS:
            for index, (script, locale, text) in enumerate(samples):
                # Numeric-only samples inherit their requested script, as
                # they do in the project's multilingual outline checks.
                probe = next((c for c in text if unicodedata.script(c) == script), representatives[script])
                rtl = int(script in ("Arab", "Hebr", "Thaa"))
                capture = int(not weight and axis == (800 if italic else 400) and index < 23)
                row = [PureWindowsPath(path), axis, probe, locale, rtl, capture, text]
                lines.append("\t".join(map(str, row)))
            if quotes:
                for text in QUOTES + PUNCTUATION:
                    lines.append(f"{PureWindowsPath(path)}\t{axis}\tခ\tmy\t0\t1\t{text}")
    return ("\n".join(manifest) + "\n").encode(), ("\n".join(lines) + "\n").encode()


def prepare(fonts, directory, quotes):
    hashes, samples = inputs(fonts, quotes)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "fonts.sha256").write_bytes(hashes)
    (directory / "samples.tsv").write_bytes(samples)
    print(f"Prepared {len(samples.splitlines())} runs for {len(DESKTOP)} desktop files.")


def proofs(path, rows, out, quotes):
    """Read DirectWrite's captured alpha planes. Preserve the native pixel scale."""
    images, quote_images = {}, {}
    with path.open("rb") as stream:
        for number, row in enumerate(rows, 1):
            name, axis, _, _, _, save, text = row.split("\t")
            if save != "1":
                continue
            tag, left, top, width, height = map(int, stream.readline().split())
            if tag != number or not 0 < width <= 4096 or not 0 < height <= 512:
                raise ValueError(f"Wrong texture header at row {number}")
            mask = Image.frombytes("L", (width, height), stream.read(width * height))
            if mask.getextrema()[1] < 20:
                raise ValueError(f"Blank proof at row {number}")
            if quotes and text in QUOTES + PUNCTUATION:
                kind = PureWindowsPath(name).parent.name
                style = "Italic" if "Italic" in name else "Upright"
                group = "Quotes" if text in QUOTES else "Punctuation"
                quote_images.setdefault((group, kind, style), []).append((top, mask))
            else:
                images.setdefault((name, axis), []).append((top, mask))
        if stream.read(1):
            raise ValueError("Unexpected trailing alpha data")
    if len(images) != 2 or {len(group) for group in images.values()} != {23}:
        raise ValueError("Expected two complete desktop proofs")
    if quotes and len(quote_images) != 12:
        raise ValueError("Expected both styles in all three formats")
    for (name, axis), group in images.items():
        style = "Italic" if "Italic" in name else "Upright"
        sheet(group, 1, out, f"{style}-{axis}.png")
    for (title, kind, style), group in quote_images.items():
        columns = len(QUOTES if title == "Quotes" else PUNCTUATION)
        expected = len(WEIGHTS) if kind == "variable" else 8
        if len(group) != columns * expected:
            raise ValueError(f"Incomplete {kind} {title} proofs")
        sheet(group, columns, out, f"{title}-{kind}-{style}.png")


def sheet(group, columns, out, name):
    if not out:
        return
    margin = 20
    width = max(mask.width for _, mask in group) + 2 * margin
    above = max(-top for top, _ in group)
    below = max(top + mask.height for top, mask in group)
    step = above + below + 10
    page = Image.new("L", (width * columns, step * (len(group) // columns) + 2 * margin), 255)
    for i, (top, mask) in enumerate(group):
        row, column = divmod(i, columns)
        page.paste(0, (margin + column * width, margin + row * step + above + top), mask)
    out.mkdir(exist_ok=True, parents=True)
    page.save(out / name)


def check_punctuation(fonts, rows, results, output):
    """Apply DirectWrite's positions to each outline. No second shaping pass."""
    previous = None
    records = []
    for row, result in zip(rows, results, strict=True):
        name, axis, _, _, _, capture, text = row.split("\t")
        if capture != "1" or text not in QUOTES + PUNCTUATION:
            continue
        if (name, axis) != previous:
            previous = name, axis
            font = hb.Font(hb.Face((fonts / PureWindowsPath(name).as_posix()).read_bytes()))
            if int(axis):
                font.set_variations({"wght": int(axis)})
        paths, advance = [], 0
        for glyph in result.split("\t")[4:]:
            gid, width, dx, dy = map(float, glyph.split(","))
            path = pathops.Path()
            font.draw_glyph_with_pen(int(gid), path.getPen())
            path.simplify()
            paths.append(path.transform(translateX=advance + dx, translateY=dy))
            advance += width
        punctuation = paths.pop()
        if not paths or int(gid) != font.get_nominal_glyph(ord(text[-1])):
            raise ValueError(f"Unexpected final glyph in {text}")
        gap = punctuation.bounds[0] - max(p.bounds[2] for p in paths)
        # Mirror the clearance requirement in check_multilingual_spacing,
        # using the glyphs and positions recorded by the Windows analyzer.
        margin = 24
        if gap < margin:
            border = punctuation.transform()
            border.stroke(2 * margin, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 1)
            border.convertConicsToQuads(.05)
            for path in paths:
                for region in (punctuation, border):
                    overlap = pathops.op(path, region, pathops.PathOp.INTERSECTION)
                    if abs(overlap.area) > .01:
                        raise ValueError(f"{name} {axis} {text} has less than {margin} units of clearance")
        records.append((name, axis, text, f"{gap:.3f}"))
    if output:
        with (output / "clearance.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(("font", "axis", "sample", "horizontal_bbox_gap"))
            writer.writerows(records)
    print(f"Verified {len(records)} Myanmar punctuation placements against outlines.")


def verify(fonts, directory, output, quotes):
    hashes, samples = inputs(fonts, quotes)
    if (directory / "fonts.sha256").read_bytes() != hashes:
        raise ValueError("Desktop files differ from the test manifest")
    if (directory / "samples.tsv").read_bytes() != samples:
        raise ValueError("Windows sample list differs from this source revision")
    rows = samples.decode().splitlines()
    results = (directory / "run.tsv").read_text(encoding="ascii").splitlines()
    positions = {}
    count = 0
    for number, (row, result) in enumerate(zip(rows, results, strict=True), 1):
        index, script, ascent, descent, *glyphs = result.split("\t")
        if int(index) != number or int(script) < 0 or not glyphs or int(ascent) <= 0 or int(descent) <= 0:
            raise ValueError(f"Invalid result on row {number}")
        path, axis, _ = row.split("\t", 2)
        if int(axis):
            positions.setdefault(path, {}).setdefault(axis, []).append(tuple(glyphs))
        width = 0
        for glyph in glyphs:
            gid, *values = glyph.split(",")
            if not int(gid) or len(values) != 3 or not all(math.isfinite(float(x)) for x in values):
                raise ValueError(f"Invalid glyph on row {number}")
            width += float(values[0])
            count += 1
        if width <= 0:
            raise ValueError(f"No advance on row {number} for {row}")
    for path, settings in positions.items():
        if len({tuple(values) for values in settings.values()}) != len(WEIGHTS):
            raise ValueError(f"Indistinguishable weight settings in {path}")
    faces = len({tuple(row.split("\t", 2)[:2]) for row in rows})
    captures = sum(row.split("\t")[5] == "1" for row in rows)
    summary = (f"{faces} faces, {len(rows)} shaped runs, {3 * len(rows)} checked textures, "
               f"{captures} captured proofs")
    log = (directory / "engine.txt").read_text(encoding="ascii")
    if ("Using DWriteCreateFactory" not in log or summary not in log
            or "\\system32\\dwrite.dll" not in log.lower()):
        raise ValueError(f"Unexpected engine log\n{log}")
    proofs(directory / "proof.bin", rows, output, quotes)
    if quotes:
        check_punctuation(fonts, rows, results, output)
    print(f"{len(DESKTOP)} desktop files, {len(SCRIPTS)} scripts, {count} glyphs. {summary}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--quotes", action="store_true", help="Add four Myanmar quote and seven punctuation captures per setting")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", type=Path)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--proofs", type=Path, help="Save the two native resolution proof sheets")
    args = parser.parse_args()
    if args.prepare:
        prepare(args.fonts, args.prepare, args.quotes)
    else:
        verify(args.fonts, args.verify, args.proofs, args.quotes)
