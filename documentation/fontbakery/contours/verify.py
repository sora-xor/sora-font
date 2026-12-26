"""Compare stock FontBakery with an isolated copy containing just the proposed data."""

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
STOCK = "0f972c7dad6004882f060cbc9f5f558d85191b5ef978102e4ff71c4ec60f6a76"
PATCHED = "f882eeb7946a527c897c046683cdff57e2ffa7d36fc6df23999b0852c4b5fdc3"
# Each pair gives the number of filled regions and the number of counters.
DEVA = {0x0903: (3, 0), 0x0916: (1, 1), 0x091B: (1, 0),
        0x0959: (2, 1), 0x0967: (1, 1), 0x097F: (1, 1)}
THAI = {0x0E10: (2, 0), 0x0E4F: (2, 1), 0x0E55: (1, 1)}
NOTO = [
    ("Devanagari", "2.007", DEVA, "820c7da45b1e63562cb41c0a8cac5d9a4202312043a3a040ed1325857ef469b1"),
    ("Thai", "2.002", THAI, "af889cc673fc714060ce5e4e088fbad32aa4c0571a19958efeaff128a22da485"),
]


def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def references(work, archives):
    for script, version, _, digest in NOTO:
        family = "NotoSans" + script
        release = f"{family}-v{version}"
        if archives:
            data = (archives / f"{release}.zip").read_bytes()
        else:
            url = f"https://github.com/notofonts/{script.lower()}/releases/download/{release}/{release}.zip"
            with urllib.request.urlopen(url, timeout=60) as response:
                data = response.read()
        require(hashlib.sha256(data).hexdigest() == digest, f"Unexpected archive for {release}")
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            name = f"{family}-Regular.ttf"
            (work / name).write_bytes(archive.read(f"{family}/hinted/ttf/{name}"))


def observe(package, work, fonts):
    # Import only after selecting the package in this process.
    import fontbakery
    from fontbakery.checks.contour_count import check_contour_count
    from fontbakery.configuration import Configuration
    from fontbakery.utils import glyph_contour_count

    require(Path(fontbakery.__file__).resolve().parent == package, "Wrong FontBakery import path")

    def result(font):
        (status, message), = check_contour_count(font, Configuration(full_lists=True))
        if status.name == "PASS":
            return "PASS", []
        require((status.name, message.code) in {("WARN", "contour-count"), ("FAIL", "no-contour")},
                str(message))
        names = re.findall(r"Glyph name: (\S+)", message.message)
        require(names and "--full-lists" not in message.message, "Incomplete diagnostic")
        return status.name, sorted(names)

    def inspect(path, topology):
        face = hb.Font(hb.Face(path.read_bytes()))
        with TTFont(path, lazy=True) as font:
            require("glyf" in font and "fvar" not in font, path)
            names = []
            for cp, expected in topology.items():
                name = font.getBestCmap()[cp]
                names.append(name)
                raw = glyph_contour_count(font, name)
                ink = pathops.Path()
                face.draw_glyph_with_pen(face.get_nominal_glyph(cp), ink.getPen())
                ink.simplify(clockwise=False)
                parts = list(ink.contours)
                holes = sum(p.clockwise for p in parts)
                require(raw == len(parts) and all(p.area for p in parts)
                        and (raw - holes, holes) == expected, f"{path.name} U+{cp:04X}")
            status, flagged = result(font)
            return status, names, flagged

    results = {p.name: inspect(p, DEVA | THAI) for p in fonts}
    for script, _, topology, _ in NOTO:
        path = work / f"NotoSans{script}-Regular.ttf"
        results[path.name] = inspect(path, topology)

    # Exercise every revised code point and an unrelated number sign.
    # These synthetic glyphs exist only inside this in-memory test font.
    with TTFont(fonts[0], lazy=True) as font:
        names = {font.getBestCmap()[cp] for cp in [*DEVA, *THAI, 0x23]}
        for count, expected in [(6, "WARN"), (0, "FAIL")]:
            pen = TTGlyphPen(None)
            for x in range(0, count * 80, 80):
                pen.moveTo((x, 0))
                pen.lineTo((x, 40))
                pen.lineTo((x + 40, 40))
                pen.lineTo((x + 40, 0))
                pen.closePath()
            glyph = pen.glyph()
            for name in names:
                font["glyf"][name] = glyph
            status, flagged = result(font)
            require(status == expected and set(flagged) == names, (status, flagged))
    return results


def compare(work, args):
    import fontbakery

    original = Path(fontbakery.__file__).resolve().parent
    require(fontbakery.__version__ == "1.1.0", "Use FontBakery 1.1.0")
    require(hashlib.sha256((original / "glyphdata.py").read_bytes()).hexdigest() == STOCK,
            "The installed reference data differs from the upstream snapshot")
    fonts = sorted(args.fonts.resolve().glob("Sora-*.ttf"))
    require(len(fonts) == 16 and len({p.resolve() for p in fonts}) == 16, "Expected 16 Sora static TTFs")
    references(work, args.archives)
    before = observe(original, work, fonts)
    copy = work / "Lib/fontbakery"
    shutil.copytree(original, copy, ignore=shutil.ignore_patterns("__pycache__"), copy_function=shutil.copyfile)
    subprocess.run(["git", "apply", HERE / "reference-counts.patch"], cwd=work, check=True,
                   env={**os.environ, "GIT_CEILING_DIRECTORIES": str(work.parent)})
    require(hashlib.sha256((copy / "glyphdata.py").read_bytes()).hexdigest() == PATCHED,
            "Unexpected patched data")
    # A fresh isolated process cannot reuse stock modules from sys.modules.
    child = subprocess.check_output([sys.executable, "-I", "-B", __file__, "--trial", *fonts], cwd=work)
    after = json.loads(child)
    for filename, (status, names, flagged) in before.items():
        new_status, new_names, new_flagged = after[filename]
        remaining = [name for name in flagged if name not in names]
        require(status == "WARN" and set(names) <= set(flagged), filename)
        require(new_names == names and new_flagged == remaining, filename)
        require(new_status == ("WARN" if remaining else "PASS"), filename)
        if filename.startswith("Sora-"):
            require(not remaining, filename)
        else:
            print(f"{filename} matched {len(names)} proposed counts, "
                  f"{len(set(remaining))} unrelated flagged glyphs unchanged")
    print("16 Sora static TTFs moved from WARN to PASS for contour_count only")
    print("All 153 real glyphs matched the expected ink regions and counters")
    print("Stock and trial both warned on six contours and failed on zero at all 10 test positions")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--trial"]:
        lib = Path.cwd() / "Lib"
        sys.path.insert(0, str(lib))
        print(json.dumps(observe(lib / "fontbakery", Path.cwd(), list(map(Path, sys.argv[2:])))))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--fonts", type=Path, default=HERE.parents[2] / "fonts/ttf")
        parser.add_argument("--archives", type=Path, help="Read the two release ZIPs from this directory")
        with tempfile.TemporaryDirectory() as tmp:
            compare(Path(tmp).resolve(), parser.parse_args())
