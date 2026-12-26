"""Check main Sora's Divehi shaping and rasterization on an Android 16 emulator.

Use JDK 17 on PATH and ANDROID_HOME with platform-tools, platforms/android-36
and build-tools/36.0.0 installed. Run from the project's Python environment:
    python sources/check_thaana_android.py --serial emulator-5554
No system fonts or apps are installed. A temporary guest directory is removed
at exit. The proof, source hashes and positions are kept under --output.
"""

import argparse
from hashlib import sha256
from itertools import product
from math import isfinite
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from fontTools.subset import Subsetter
from fontTools.ttLib import TTFont

from check_thaana import LETTERS, MARKS, PUNCTUATION, load_font, shape
from metadata import WEIGHTS, static_name, variable_name

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources/test_divehi_android/DivehiProbe.java"
PAIRS = [chr(base) + chr(mark) for base, mark in product(LETTERS, MARKS)]
SAMPLES = PAIRS + [
    "ދިވެހި ބަސް", "މާލެ", "ދިވެހި ރާއްޖެ، މާލެ؟", "ހުޅުމާލެ", "ބާ އަތޮޅު",
    "ކީޣޮ ކީޣޮ", "ޤޫފޫޙާ", "ޙީ ޠޮ ޥާ ޱް",
] + [f"ޤޫ{ch}ޤޫ" for ch in PUNCTUATION]
PROOF = ["VF100", "VF400", "VF445i", "VF800i", "TTF400", "TTF700i", "OTF400"]


def prepare(fonts, work, output, variable_only=False):
    proof = ["VF100", "VF200i", "VF400", "VF445i", "VF600", "VF700", "VF800i"] if variable_only else PROOF
    cases = {}
    rows, hashes = [], []
    for italic in (False, True):
        sources = [(Path("variable") / (variable_name(italic) + ".ttf"), "VF", None)]
        if not variable_only:
            for fmt, weight in product(("ttf", "otf"), WEIGHTS):
                sources.append((Path(fmt) / (static_name(weight, italic) + "." + fmt), fmt.upper(), weight))
        for relative, fmt, weight in sources:
            path = fonts / relative
            # Give the guest simple filenames, including for variable fonts.
            name = fmt + str(weight or "") + ("i" if italic else "") + path.suffix
            shutil.copyfile(path, work / name)
            digest = sha256((work / name).read_bytes()).hexdigest()
            hashes.append(f"{digest}  {relative.as_posix()}")
            for w in [weight] if weight else [*WEIGHTS, 375, 445, 625]:
                key = fmt + str(w) + ("i" if italic else "")
                cases[key] = work / name, None if weight else w
                index = proof.index(key) if key in proof else -1
                rows.append(f"{key}\t{name}\t{'-' if weight else w}\t{digest}\t{index}")
    (work / "faces").write_text("\n".join(rows) + "\n", encoding="ascii")
    (work / "samples").write_text("\n".join(SAMPLES) + "\n", encoding="utf-8")
    (output / "SHA256SUMS").write_text("\n".join(hashes) + "\n", encoding="ascii")
    with TTFont(work / "VF.ttf") as font:
        if "meta" in font:
            del font["meta"]
        subsetter = Subsetter()
        subsetter.populate(unicodes=range(32, 127))
        subsetter.subset(font)
        font.save(work / "ascii.ttf")
    return cases


def compare(cases, positions):
    count = 0
    maximum = width_error = 0
    precision = 64  # Compare 26.6 fixed point coordinates against Android fractional positions.
    current = None
    with positions.open(encoding="utf-8") as records:
        for (key, (path, weight)), s in product(cases.items(), SAMPLES):
            if key != current:
                font = load_font(path)
                font.scale = (font.face.upem * precision,) * 2
                if weight:
                    font.set_variations({"wght": weight})
                current = key
            fields = records.readline().rstrip("\n").split("\t")
            if fields[:2] != [key, s]:
                raise ValueError(f"Incomplete Android output at {key} {s!r}")
            run = shape(font, s)
            if len(fields) != len(run) + 3:
                raise ValueError(f"{key} {s!r} has an unexpected glyph count")
            pen = 0
            for (gid, pos), entry in zip(run, fields[3:], strict=True):
                native, x, y = entry.split(",")
                if not gid or gid != int(native):
                    raise ValueError(f"{key} {s!r} expected glyph {gid} but got {native}")
                x, y = float(x), float(y)
                if not isfinite(x) or not isfinite(y):
                    raise ValueError(f"{key} {s!r} has a non-finite glyph position")
                delta = max(abs(x - (pen + pos.x_offset) / precision),
                            abs(y - pos.y_offset / precision))
                # Android and HarfBuzz can round interpolated coordinates differently.
                if delta > 1:
                    raise ValueError(f"{key} {s!r} glyph {gid} shifted by {delta:g} units")
                maximum = max(maximum, delta)
                pen += pos.x_advance
                count += 1
            pen /= precision
            advance = float(fields[2])
            if not isfinite(advance) or abs(advance - pen) > 1:
                raise ValueError(f"{key} {s!r} changed advance from {pen} to {fields[2]}")
            width_error = max(width_error, abs(advance - pen))
        if records.readline():
            raise ValueError("Unexpected trailing Android output")
    print(f"Compared {count} glyphs in {len(cases) * len(SAMPLES)} RTL runs. "
          f"Maximum position difference {maximum:g}, advance difference {width_error:g} design units.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--serial", required=True, help="ADB serial of a running Android 16 emulator")
    parser.add_argument("--variable-only", action="store_true", help="test just the two variable TTFs")
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / ".build/thaana/platform/android")
    parser.add_argument("--sdk", type=Path, default=os.environ.get("ANDROID_HOME"))
    args = parser.parse_args()
    if not args.sdk or not re.fullmatch(r"emulator-[0-9]+", args.serial):
        parser.error("Set ANDROID_HOME or --sdk and specify the emulator with --serial")
    sdk = args.sdk.resolve()
    api = sdk / "platforms/android-36/android.jar"
    d8 = sdk / "build-tools/36.0.0" / ("d8.bat" if os.name == "nt" else "d8")
    adb = [str(sdk / "platform-tools/adb"), "-s", args.serial]

    def shell(command):
        return subprocess.check_output([*adb, "shell", command], encoding="utf-8").strip()

    if shell("getprop ro.kernel.qemu") != "1" or shell("getprop ro.build.version.sdk") != "36":
        parser.error("An Android 16 emulator is required")
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output) as tmp:
        work = Path(tmp)
        cases = prepare(args.fonts, work, args.output, args.variable_only)
        subprocess.run(["javac", "-encoding", "UTF-8", "--release", "11", "-cp", api,
                        "-d", work, SOURCE], check=True)
        subprocess.run([d8, "--min-api", "36", "--lib", api, "--output", work / "probe.jar",
                        work / "DivehiProbe.class"], check=True)
        guest = shell("mktemp -d /data/local/tmp/soradv.XXXXXXXX")
        if not re.fullmatch(r"/data/local/tmp/soradv\.[a-zA-Z0-9]+", guest):
            raise RuntimeError(f"Invalid temporary directory {guest!r}")
        try:
            subprocess.run([*adb, "push", str(work) + "/.", guest + "/"], check=True)
            log = shell(f"cd {guest} && chmod 444 probe.jar && CLASSPATH={guest}/probe.jar "
                        "app_process /system/bin DivehiProbe")
            print(log)
            if f"PASS {len(cases)} instances, {len(cases) * len(PAIRS) * 3} marked bitmaps" not in log:
                raise RuntimeError("Incomplete Android rendering test")
            for name in ("positions.tsv", "proof.png"):
                subprocess.run([*adb, "pull", f"{guest}/{name}", args.output / name], check=True)
        finally:
            shell(f"rm -rf {guest}")
        compare(cases, args.output / "positions.tsv")


if __name__ == "__main__":
    main()
