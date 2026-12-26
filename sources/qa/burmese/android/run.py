"""Run the Burmese native rendering checks on an explicitly selected Android 16 AVD."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
from math import ceil
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

from fontTools.subset import Subsetter
from fontTools.ttLib import TTFont
import pathops
import uharfbuzz as hb

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from check_burmese import CLEARANCE_CASES, shape, _touching
from metadata import WEIGHTS, static_name, variable_name

# Share visual-order indices with the desktop checks, then add Android samples.
PAIRS = {word: (count, i, j) for word, count, i, j in CLEARANCE_CASES}
PAIRS.update({
    "ကြည့်ရှူး": (8, 5, 6), "ကြည့်ရှူ": (7, 5, 6), "ရွှေ": (3, 1, 2),
    "ရွှေ့ပါ": (6, 1, 2), "မွှား": (4, 0, 1), "တရရှု": (4, 2, 3),
    "တိရစ္ဆာန်": (8, 3, 4), "နွှာသည်": (6, 0, 1), "ရွေးချယ်ပါ": (10, 1, 2),
})
REPEATED = "ကြယ်ရောင်"
# Dot below NA must clear its own base and the following glyphs, including
# lower medials and numerals which extend towards the preceding syllable.
NA_DOTS = {"စက္ကန့်": 4, "စက္ကန့်၂": 4, "အမိန့်ညွှန်ကြားချက်": 4, "န့်ဍ": 1, "န့်ရွှံ့": 1, "န့်ဉုံ": 1}
SIZES = (12, 14, 16, 18, 20, 24, 32, 40, 48, 72, 100)
WORDS = [
    *PAIRS, REPEATED, "မင်္ဂလာပါ", "မြန်မာစာ", "ကျောင်း", "သင်္ကြန်", "ကမ္ဘာ", "နွေဦး၊", "ဝတ္ထု",
    "လပြည့်ည", "မိုးကောင်းကင်", "၀၁၂၃၄၅၆၇၈၉", "ဝo၀", "ဉာဏ်", "စိတ်ကူး", "ရှုခင်း",
    "ခါးပိုက်နှိုက်", "နှုံ", "မြှုံး", "ယုံ့ရွဲ့", "ညီအောင်ညှိသူ", "ညှို", "ကိုင်းရှိုင်းသည်",
    "စိုးရွံ့သည်", "ရုဠှီ", "ရှံ့တန့်", "ကျရှုံးသည်", "စောင်းညှို့",
]


def fonts(folder, variable_only):
    for italic in (False, True):
        slant = "i" if italic else "r"
        yield folder / "variable" / (variable_name(italic) + ".ttf"), "v", slant, 400
        if not variable_only:
            for weight in WEIGHTS:
                for kind, ext in [("s", "ttf"), ("o", "otf")]:
                    path = folder / ext / (static_name(weight, italic) + "." + ext)
                    yield path, kind, slant, weight


def stage(editions, variable_only, payload, output):
    rows, sources, manifest = [], {}, {}
    for prefix, folder in editions.items():
        for source, kind, slant, weight in fonts(folder, variable_only):
            name = f"{prefix}{kind}{weight}{slant}{source.suffix}"
            data = source.read_bytes()
            sources[source] = (name, sha256(data).hexdigest())
            (payload / name).write_bytes(data)
            checksum = crc32(data)
            for w in sorted([*WEIGHTS, 375, 625]) if kind == "v" else [weight]:
                key = f"{prefix}{kind}{w}{slant}"
                axis = w if kind == "v" else "-"
                manifest[key] = (name, axis)
                rows.append(f"{name}\t{key}\t{axis}\t{checksum}\n")
    fallback_source, _ = next(iter(manifest.values()))
    with TTFont(payload / fallback_source) as font:
        if "meta" in font:
            del font["meta"]
        subset = Subsetter()
        subset.populate(unicodes=[*range(32, 127), 0x2022])
        subset.subset(font)
        font.save(payload / "fallback.ttf")
    (payload / "words.txt").write_text("\n".join(WORDS) + "\n", encoding="utf-8")
    (payload / "manifest.tsv").write_text("".join(rows), encoding="utf-8")
    (output / "inputs.tsv").write_text("".join(f"{digest}\t{name}\t{source}\n"
                                              for source, (name, digest) in sources.items()), encoding="utf-8")
    print(f"Prepared {len(sources)} files, {len(rows)} instances and {len(WORDS)} strings", flush=True)
    return manifest, sources


def compile_probe(payload, build):
    sdk = Path(os.environ["ANDROID_HOME"])
    jar = sdk / "platforms/android-36/android.jar"
    subprocess.run(["javac", "--release", "11", "-encoding", "UTF-8", "-cp", jar,
                    "-d", build, HERE / "Probe.java"], check=True)
    subprocess.run(["d8", "--min-api", "36", "--lib", jar, "--output", payload / "probe.jar",
                    build / "org/sora/qa/burmese/Probe.class"], check=True)


def render(args, payload, output):
    if not re.fullmatch(r"emulator-\d+", args.emulator) or not args.avd_dir.is_dir():
        raise ValueError("Supply the emulator serial and existing AVD directory")
    # Require an existing local server. Never let a default serial pick a device.
    with socket.create_connection(("127.0.0.1", args.adb_port), timeout=5):
        pass

    def adb(*command, stdout=subprocess.PIPE):
        return subprocess.run(["adb", "-H", "127.0.0.1", "-P", str(args.adb_port),
                               "-s", args.emulator, *command], stdout=stdout, check=True,
                              encoding="utf-8", timeout=900).stdout

    path = adb("emu", "avd", "path").splitlines()[0]
    if (Path(path).resolve() != args.avd_dir.resolve() or
            adb("shell", "getprop", "ro.kernel.qemu").strip() != "1" or
            adb("shell", "getprop", "ro.build.version.sdk").strip() != "36"):
        raise RuntimeError("Expected an explicitly selected private Android 16 emulator")
    guest = adb("shell", "mktemp -d /data/local/tmp/sora-burmese.XXXXXXXX").strip()
    if not re.fullmatch(r"/data/local/tmp/sora-burmese\.[a-zA-Z0-9]+", guest):
        raise RuntimeError("Unexpected emulator scratch directory")
    try:
        adb("push", f"{payload}/.", f"{guest}/")
        with (output / "native.tsv").open("w", encoding="utf-8") as stream:
            adb("shell", f"cd {guest} && chmod 444 probe.jar && CLASSPATH={guest}/probe.jar "
                "app_process /system/bin org.sora.qa.burmese.Probe", stdout=stream)
        adb("pull", f"{guest}/android.png", output / "android.png")
    finally:
        adb("shell", f"rm -rf {guest}")


def decode(glyph):
    gid, x, y = glyph.split(",")
    return int(gid), float(x), -float(y)  # Android's Y axis points down.


def overlaps(font, text, glyphs, step):
    outlines = []
    for gid, x, y in glyphs:
        path = pathops.Path()
        font.draw_glyph_with_pen(gid, path.getPen())
        if path:
            path.simplify()
            outlines.append(path.transform(translateX=x, translateY=y))
    if text == REPEATED:
        second = [p.transform(translateY=-10 * step) for p in outlines]  # 100 px to 1000 px
        return any(_touching(p, q) for p, q in product(outlines, second))
    count, first, second = PAIRS[text]
    if len(outlines) != count:
        raise ValueError(f"Expected {count} visible glyphs for {text}, saw {len(outlines)}")
    if text in NA_DOTS:
        dot = NA_DOTS[text]
        return any(_touching(outlines[dot], p) for i, p in enumerate(outlines) if i != dot)
    return _touching(outlines[first], outlines[second])


def validate(payload, output, manifest, sources):
    """Use the exact bytes sent to Android and verify the sources did not change."""
    for source, (name, digest) in sources.items():
        if not sha256(source.read_bytes()).hexdigest() == digest == sha256((payload / name).read_bytes()).hexdigest():
            raise ValueError(f"Input changed during the test: {source}")
    steps, margins, seen = {}, {}, defaultdict(set)
    max_position, max_advance = defaultdict(float), defaultdict(float)
    checks = Counter()
    report, errors = [], []
    key = None
    rows = (output / "native.tsv").read_text(encoding="utf-8").splitlines()
    if not rows or rows[-1] != f"END\t{len(manifest)}\t{len(WORDS)}":
        raise ValueError("Incomplete Android output")
    for row in rows[:-1]:
        kind, *fields = row.split("\t")
        if kind in ("SDK", "FALLBACK"):
            report.append(row)
        elif kind == "L":
            key, step = fields
            if key in steps:
                raise ValueError(f"Duplicate Android instance {key}")
            steps[key] = int(step)
            tag = key[:3]
            name, axis = manifest[key]
            font = hb.Font(hb.Face((payload / name).read_bytes()))
            if axis != "-":
                font.set_variations({"wght": axis})
            if font.face.upem != 1000:
                raise ValueError(f"Expected 1000 units per em in {name}")
            line = font.get_font_extents("ltr")
            expected = (line.ascender - line.descender + line.line_gap) / 10
            if abs(expected - steps[key]) > 1:
                errors.append(f"{key} baseline {step} px, expected {expected} px")
        elif kind == "M":
            label, size, left, right, top, bottom = fields
            size = int(size)
            if label != key or (key, size) in margins:
                raise ValueError(f"Unexpected margin measurement for {label}")
            margins[key, size] = tuple(map(int, (left, right, top, bottom)))
            if min(margins[key, size][2:]) < 0:
                errors.append(f"{key} at {size} px exceeds line height: top {top}, bottom {bottom}")
            # Preserve italic strokes and final dots in labels clipped to their box.
            padding = ceil(size / 8) + 1
            if min(margins[key, size][:2]) + padding < 0:
                errors.append(f"{key} at {size} px exceeds {padding} px inline padding")
        elif kind == "S":
            label, word, advance, *items = fields
            if label != key or word in seen[key]:
                raise ValueError(f"Unexpected or duplicate run {label} {word}")
            seen[key].add(word)
            glyphs = [decode(item) for item in items]
            reference, width = [], 0
            for gid, adv, dx, dy in shape(font, word):
                reference.append((gid, width + dx, dy))
                width += adv
            if [g[0] for g in glyphs] != [g[0] for g in reference]:
                errors.append(f"{key} {word} glyph sequence mismatch")
                continue
            delta = max(max(abs(x - xx), abs(y - yy))
                        for (_, x, y), (_, xx, yy) in zip(glyphs, reference))
            difference = abs(float(advance) - width)
            max_position[tag] = max(max_position[tag], delta)
            max_advance[tag] = max(max_advance[tag], difference)
            if delta > 2 or difference > 2:
                errors.append(f"{key} {word} position delta {delta:g}, advance delta {difference:g}")
            if word in PAIRS or word == REPEATED:
                checks[tag] += 1
                if overlaps(font, word, glyphs, steps[key]):
                    errors.append(f"{key} {word} ink touches")
        else:
            raise ValueError(f"Unexpected probe row {row}")
    if (set(steps) != set(manifest) or set(margins) != set(product(manifest, SIZES))
            or any(seen[k] != set(WORDS) for k in manifest)):
        raise ValueError("Missing Android settings or strings")
    for tag, title in [("cmp", "Compact"), ("all", "Multilingual")]:
        keys = [k for k in manifest if k.startswith(tag)]
        if not keys:
            continue
        count = len({manifest[k][0] for k in keys})
        def minimum(size):
            return [min(values) for values in zip(*(margins[k, size] for k in keys))]

        report += [
            f"{title} Sora | {count} files | {len(keys)} settings | {len(keys) * len(WORDS)} native runs",
            f"Default line spacing at 100 px: {sorted({steps[k] for k in keys})} px",
            f"Label measurements at {len(SIZES)} sizes: {len(keys) * len(SIZES)}",
            f"Minimum margins before padding (left, right, top, bottom): 16 px {minimum(16)}, 100 px {minimum(100)}",
            f"Maximum HarfBuzz deltas at 1000 px: position {max_position[tag]:.4f}, advance {max_advance[tag]:.4f}",
            f"Outline clearance checks at Android positions: {checks[tag]}",
        ]
    report += [f"Failures: {len(errors)}", *errors]
    (output / "summary.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report[:30]))
    if errors:
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emulator", required=True, help="Private emulator serial, e.g. emulator-5632")
    parser.add_argument("--avd-dir", type=Path, required=True, help="Exact private emulator .avd directory")
    parser.add_argument("--adb-port", type=int, required=True, help="Running local adb server port")
    parser.add_argument("--compact", type=Path, help="Compact Sora distribution directory")
    parser.add_argument("--multilingual", type=Path, help="Multilingual Sora distribution directory")
    parser.add_argument("--variable-only", action="store_true", help="Only test variable TTFs")
    parser.add_argument("--output", type=Path, required=True, help="New directory for reports and Android PNG")
    args = parser.parse_args()
    editions = {k: v for k, v in (("cmp", args.compact), ("all", args.multilingual)) if v}
    if not editions:
        parser.error("Supply --compact, --multilingual or both")
    args.output.mkdir(parents=True)
    with TemporaryDirectory(dir=args.output) as tmp:
        payload = Path(tmp) / "payload"
        payload.mkdir()
        manifest, sources = stage(editions, args.variable_only, payload, args.output)
        compile_probe(payload, Path(tmp))
        render(args, payload, args.output)
        validate(payload, args.output, manifest, sources)


if __name__ == "__main__":
    main()
