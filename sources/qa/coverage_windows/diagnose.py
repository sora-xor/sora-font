"""Prepare and verify focused 2.200 static TrueType line-box diagnostics."""

import argparse
import csv
import gzip
from functools import lru_cache
import json
from pathlib import Path
import shutil

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

from coverage import DESKTOP, digest

LANGUAGES = {"ps", "ckb", "sd-Arab", "ug", "fa", "az-Latn", "el", "vi", "yo", "ar-SA",
             "ha", "ur-PK", "ig", "ff-Latn", "pcm", "bm", "tw"}
ISOLATED = ("ڕ", "ڵ", "ڵا", "سڵا", "ژ", "رژ", "سڵاو ڕۆژ باش")


def cases(table, groups):
    rows = table.read_text(encoding="utf-8").splitlines()
    tests, manifest = [], []
    for kind, folder in groups.items():
        for rel, _, _ in sorted(DESKTOP):
            if rel.parent.name != "ttf":
                continue
            path = folder / rel.name
            manifest.append(f"{digest(path)}  {kind}/{path.name}")
            guest = f"{kind}-{path.name}"
            for row in rows:
                fields = row.split("\t")
                if fields[0] == path.name and fields[3] in LANGUAGES:
                    fields[0] = guest
                    fields[5] = "1" if fields[3] == "ckb" else "0"
                    tests.append("\t".join(fields))
            for text in ISOLATED:
                tests.append(f"{guest}\t0\tا\tckb\t1\t0\t{text}")
    return tests, manifest


@lru_cache(maxsize=32)
def glyphs(path):
    with TTFont(path, lazy=True) as font:
        return font.getGlyphOrder()


def compare_rasters(source, tests, output):
    """Place the actual guest coverage masks at a common baseline."""
    masks = {}
    with (source / "proof.bin").open("rb") as stream:
        for number, text in enumerate(tests, 1):
            filename, axis, probe, language, rtl, save, value = text.split("\t")
            if save == "0":
                continue
            line, left, top, width, height = map(int, stream.readline().split())
            if number != line or not (0 < width <= 4096 and 0 < height <= 512):
                raise ValueError(f"Missing mask at {number}")
            mask = Image.frombytes("L", (width, height), stream.read(width * height))
            if mask.getextrema()[1] < 20:
                raise ValueError(f"No visible ink at {number}")
            masks[filename] = (left, top, mask)
        if stream.read(1):
            raise ValueError("Unexpected trailing diagnostic captures")
    names = ("Medium", "SemiBold", "Bold", "ExtraBold")
    rows = [(name, kind, *masks[f"{kind}-Sora-{name}.ttf"]) for name in names
            for kind in ("before", "candidates")]
    x = 162 - min(left for _, _, left, _, _ in rows)
    width = x + max(left + mask.width for _, _, left, _, mask in rows) + 20
    above = max(-top for _, _, _, top, _ in rows)
    below = max(top + mask.height for _, _, _, top, mask in rows)
    step = above + below + 16
    page = Image.new("L", (width, 42 + step * len(rows)), 255)
    draw = ImageDraw.Draw(page)
    draw.text((18, 11), "Sora 2.200    /    Sorani Kurdish    /    Windows DirectWrite    /    48 ppem",
              fill=45, font_size=15)
    for i, (name, kind, left, top, mask) in enumerate(rows):
        base = 45 + step * i + above
        if not i % 2:
            draw.line((18, base - above - 8, width - 18, base - above - 8), fill=196)
        draw.text((18, base - 25), name, fill=10, font_size=15)
        draw.text((18, base - 4), "Original" if kind == "before" else "Corrected",
                  fill=100, font_size=13)
        page.paste(0, (x + left, base + top, x + left + mask.width, base + top + mask.height), mask)
    page.save(output / "Sorani.png")


def verify(guest, output, table, groups):
    tests, manifest = cases(table, groups)
    for name, rows in (("samples.tsv", tests), ("fonts.sha256", manifest)):
        if (guest / name).read_text(encoding="utf-8").splitlines() != rows:
            raise ValueError(f"Changed {name} for the diagnostic run")
        shutil.copyfile(guest / name, output / name)
    records = (guest / "run.tsv").read_text(encoding="ascii").splitlines()
    for i, (row, record) in enumerate(zip(tests, records, strict=True), 1):
        index, _, _, _, *shapes = record.split("\t")
        if i != int(index) or not shapes or any(int(t.split(",")[0]) <= 0 for t in shapes):
            raise ValueError(f"Invalid diagnostic row {i}")
    engine = (guest / "engine.txt").read_text(encoding="ascii")
    if f"{len(tests)} shaped runs" not in engine or "coverage 0" not in (guest / "boot.txt").read_text():
        raise ValueError("Incomplete guest test")
    report = {name: {"runs": len(tests) // 2, "outside_nominal": 0, "outside_windows": 0,
                     "glyphs": set()} for name in groups}
    with (output / "spill.tsv").open("w", encoding="utf-8", newline="") as f:
        tsv = csv.writer(f, delimiter="\t", lineterminator="\n")
        tsv.writerow(("case", "set", "face", "lang", "ppem", "glyph", "min_y", "max_y", "nominal", "windows"))
        for line in engine.splitlines():
            if not line.startswith("spill\t"):
                continue
            index, px, gid, ymin, ymax, peak, win = map(int, line.split("\t")[1:])
            fields = tests[index-1].split("\t")
            kind, filename = fields[0].split("-", 1)
            glyph = "run" if gid < 0 else glyphs(groups[kind] / filename)[gid]
            if gid < 0:
                report[kind]["outside_nominal"] += 1
                report[kind]["outside_windows"] += bool(win)
            else:
                report[kind]["glyphs"].add(glyph)
            tsv.writerow((index, kind, filename, fields[3], px, glyph, ymin, ymax, peak, win))
    for data in report.values():
        data["glyphs"] = sorted(data["glyphs"])
    (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for name in ("boot.txt", "engine.txt"):
        shutil.copyfile(guest / name, output / name)
    for name in ("run.tsv", "proof.bin"):
        (output / (name + ".gz")).write_bytes(gzip.compress((guest / name).read_bytes(), mtime=0))
    compare_rasters(guest, tests, output)
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", required=True, type=Path, help="Full 2.200 coverage samples.tsv")
    parser.add_argument("--before", required=True, type=Path, help="Directory with old static TTFs")
    parser.add_argument("--candidates", required=True, type=Path, help="Directory with corrected static TTFs")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    groups = {"before": args.before, "candidates": args.candidates}
    if args.verify:
        verify(args.verify, args.output, args.table, groups)
    else:
        tests, manifest = cases(args.table, groups)
        (args.output / "samples.tsv").write_bytes(("\n".join(tests) + "\n").encode())
        (args.output / "fonts.sha256").write_bytes(("\n".join(manifest) + "\n").encode())
        for row in manifest:
            prefix, name = row.split("  ")[1].split("/")
            shutil.copyfile(groups[prefix] / name, args.output / f"{prefix}-{name}")
