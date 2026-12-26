"""Run Sora SC's native Android rendering test on a running API 36 emulator.

Use the project's Python dependencies, JDK 17 on PATH and ANDROID_HOME pointing
to an SDK with platform-tools, platforms/android-36 and build-tools/36.0.0.
Start a test emulator, get its serial from adb devices, then run, for example:

    python sources/test_sc_android.py --serial emulator-5554

Select another build with --fonts DIR, where DIR contains variable/. The test
installs nothing. It removes its temporary guest directory on exit and saves
the SHA-256 list, Android results and PNG proof in --output.
"""

import argparse
from hashlib import sha256
from itertools import product
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from fontTools.subset import Subsetter
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(__file__).with_suffix("") / "SoraSCProbe.java"


def prepare(fonts, work):
    coverage = None
    hashes = []
    for suffix, name in (("", "upright.ttf"), ("-Italic", "italic.ttf")):
        path = fonts / "variable" / f"SoraSC{suffix}[wght].ttf"
        with TTFont(path, lazy=True) as font:
            if font["name"].getDebugName(1) != "Sora SC":
                raise ValueError(f"Wrong family in {path}")
            codes = set(font.getBestCmap())
            if coverage is not None and coverage != codes:
                raise ValueError("Upright and italic coverage differ")
            coverage = codes
        shutil.copyfile(path, work / name)
        hashes.append(f"{sha256((work / name).read_bytes()).hexdigest()}  {name}\n")

    han = {c for c in coverage if 0x3400 <= c <= 0x4DBF or 0x4E00 <= c <= 0x9FFF
           or 0xF900 <= c <= 0xFAFF or 0x20000 <= c < 0x34000}
    gbk = set()
    for lead, trail in product(range(0x81, 0xFF), range(0x40, 0xFF)):
        try:
            gbk.add(ord(bytes((lead, trail)).decode("gbk")))
        except UnicodeDecodeError:
            pass
    if len(han) < 34184 or len(gbk) != 21791 or not gbk <= coverage:
        raise ValueError("Incomplete Sora SC or GBK repertoire")
    for name, codes in (("han", han), ("gbk-other", gbk - han)):
        text = "".join(map(chr, sorted(codes)))
        groups = (text[i:i + 128] for i in range(0, len(text), 128))
        (work / name).write_text("\n".join(groups), encoding="utf-8")

    # A distinct fallback lets the on-device check catch missing Latin letters, too.
    with TTFont(ROOT / "fonts/ttf/Sora-Regular.ttf") as font:
        subset = Subsetter()
        subset.populate(unicodes=range(32, 127))
        if "meta" in font:
            del font["meta"]
        subset.subset(font)
        font.save(work / "ascii.ttf")
    return "".join(hashes)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--serial", required=True, help="ADB serial of the test emulator")
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / ".build/sc-android")
    parser.add_argument("--sdk", type=Path, default=os.environ.get("ANDROID_HOME"))
    args = parser.parse_args()
    if not args.sdk or not re.fullmatch(r"emulator-[0-9]+", args.serial):
        parser.error("Select the SDK with ANDROID_HOME or --sdk, and a running emulator with --serial")
    sdk = args.sdk.resolve()
    api = sdk / "platforms/android-36/android.jar"
    d8 = sdk / "build-tools/36.0.0" / ("d8.bat" if sys.platform == "win32" else "d8")
    adb = [str(sdk / "platform-tools/adb"), "-s", args.serial]

    def shell(command):
        return subprocess.check_output([*adb, "shell", command], text=True, encoding="utf-8").strip()

    if shell("getprop ro.kernel.qemu") != "1" or shell("getprop ro.build.version.sdk") != "36":
        parser.error("The test requires an Android 16 (API 36) emulator")
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        hashes = prepare(args.fonts, work)
        subprocess.run(["javac", "-encoding", "UTF-8", "--release", "11", "-cp", api,
                        "-d", work, SOURCE], check=True)
        subprocess.run([d8, "--min-api", "36", "--lib", api, "--output", work / "probe.jar",
                        work / "SoraSCProbe.class"], check=True)
        guest = shell("mktemp -d /data/local/tmp/sorasc.XXXXXXXX")
        if not re.fullmatch(r"/data/local/tmp/sorasc\.[a-zA-Z0-9]+", guest):
            raise RuntimeError(f"Unexpected temporary path {guest!r}")
        try:
            files = [work / f for f in ("probe.jar", "upright.ttf", "italic.ttf", "ascii.ttf", "han", "gbk-other")]
            subprocess.run([*adb, "push", *files, guest + "/"], check=True)
            actual = shell(f"cd {guest} && sha256sum upright.ttf italic.ttf")
            if actual != hashes.strip():
                raise ValueError("The guest TTFs differ from the local files")
            (args.output / "SHA256SUMS").write_text(hashes, encoding="ascii")
            command = (f"cd {guest} && chmod 444 probe.jar && CLASSPATH={guest}/probe.jar "
                       f"app_process /system/bin SoraSCProbe {hashes.split()[0]} {hashes.split()[2]}")
            result = subprocess.run([*adb, "shell", command], stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, encoding="utf-8")
            (args.output / "result.log").write_text(result.stdout, encoding="utf-8")
            print(result.stdout, end="")
            result.check_returncode()
            if not result.stdout.rstrip().endswith("PASS"):
                raise RuntimeError("Incomplete Android test")
            subprocess.run([*adb, "pull", f"{guest}/proof.png", args.output / "proof.png"], check=True)
        finally:
            shell(f"rm -rf {guest}")


if __name__ == "__main__":
    main()
