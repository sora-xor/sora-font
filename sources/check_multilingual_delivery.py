"""Check the published CSS ranges and run FontBakery's size check on each web download."""

import argparse
import hashlib
import json
import re
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fontbakery.codetesting import CheckTester
from fontbakery.status import PASS
from fontTools.ttLib import TTFont

from check import load_font
from check_bashkir import check_web_subset
from metadata import VENDOR_ID
from multilingual_web import RUN_PUNCTUATION
from multilingual_web_marks import MARK_FAMILIES, language_stylesheet, mark_stylesheet

# The dotted circle, join controls and variation selector may have to
# travel with different bases when the browser splits a shaping run.
SHARED_CONTROLS = {0x200C, 0x200D, 0x25CC, 0xFE00}
# These inherited marks need overlapping CSS ranges. Check their exact
# owners independently of the Unicode data used by the subset builder.
MARK_RANGES = {
    "latin-cyrillic": {0x0303, 0x0307, 0x0308, 0x0951, 0x0952, 0x20F0},
    "armenian": {0x0308},
    "hebrew": {0x0307, 0x0308},
    "indic": {0x0951, 0x0952, 0x20F0},
    "thai": {0x0303},
}
SHARED_MARKS = set.union(*MARK_RANGES.values())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ranges(text):
    codes = set()
    for token in text.split(","):
        match = re.fullmatch(r"U\+([A-F0-9]+)(?:-([A-F0-9]+))?", token.strip())
        require(match, f"Invalid CSS range {token}")
        start, end = match.groups()
        lo, hi = int(start, 16), int(end or start, 16)
        require(lo <= hi <= 0x10FFFF, f"Invalid CSS range {token}")
        interval = set(range(lo, hi + 1))
        require(codes.isdisjoint(interval), f"Overlapping CSS range {token}")
        codes.update(interval)
    return codes


def axes(font):
    return [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes]


def advances(font):
    metrics = font["hmtx"]
    return {cp: metrics[name][0] for cp, name in font.getBestCmap().items()}


def check_web(archive, fonts):
    # FontBakery 1.1.0's CLI ignores .woff2. Its Python runner accepts the
    # same file directly. Pass a single path per call and keep default limits.
    size_check = CheckTester("file_size")
    report = {"archive": archive.name, "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
              "fontbakery": version("fontbakery"), "files": []}
    with ZipFile(archive) as bundle, TemporaryDirectory() as tmp:
        require(len(bundle.namelist()) == len(set(bundle.namelist())), "Duplicate archive member")
        require(bundle.read("sora-marks.css") == mark_stylesheet(), "Stale language-specific web CSS")
        packed = {name for name in bundle.namelist() if name.endswith(".woff2")}
        css = bundle.read("sora.css")
        localized = language_stylesheet(RUN_PUNCTUATION)
        require(css.endswith(localized), "Missing or stale punctuation rules in sora.css")
        rules = re.findall(r"@font-face\s*\{([^}]+)\}", css.removesuffix(localized).decode())
        aliases = re.findall(r'url\("([^"]+)"\)', bundle.read("sora-marks.css").decode())
        require(aliases and set(aliases) <= packed, "Missing fonts for combining mark examples")
        require(packed and len(packed) == len(rules), "Wrong number of web fonts or CSS rules")
        seen = set()
        for style, suffix in (("normal", ""), ("italic", "-Italic")):
            desktop = fonts / "variable" / f"Sora{suffix}[wght].ttf"
            desktop_face = load_font(desktop)
            with TTFont(desktop, lazy=True) as source:
                reference = advances(source)
                design = axes(source)
                units = source["head"].unitsPerEm
            require(design == [("wght", 100, 400, 800)], f"Unexpected axes in {desktop}")
            covered = set()
            for rule in rules:
                fields = dict(tuple(s.strip() for s in item.split(":", 1))
                              for item in rule.split(";") if item.strip())
                if fields["font-style"] != style:
                    continue
                require(fields["font-family"].strip('"') == "Sora" and fields["font-weight"] == "100 800",
                        "Incorrect CSS family or weight range")
                src = re.fullmatch(r'url\("(fonts/[\w-]+\.woff2)"\) format\("woff2"\)', fields["src"])
                require(src and src[1] in packed and src[1] not in seen, f"Unexpected source {fields['src']}")
                name = src[1]
                seen.add(name)
                codes = ranges(fields["unicode-range"])
                duplicated = (covered & codes) - SHARED_CONTROLS - SHARED_MARKS
                require(not duplicated, f"Duplicate CSS character assignment in {name}: {duplicated}")
                group = name.removeprefix("fonts/Sora-").removesuffix(f"-{style}.woff2")
                require(codes & SHARED_MARKS == MARK_RANGES.get(group, set()),
                        f"Incorrect inherited mark coverage in {name}")
                # Explicitly guard the controls in the browser regressions.
                controls = {0x25CC} if group in MARK_FAMILIES else set()
                if group in {"indic", "thai"}:
                    controls.add(0x200D)
                if group in {"myanmar", "latin-cyrillic"}:
                    controls = SHARED_CONTROLS
                require(codes & SHARED_CONTROLS == controls, f"Incorrect shared controls in {name}")
                covered.update(codes)
                path = Path(tmp) / Path(name).name
                path.write_bytes(bundle.read(name))
                result, = size_check([str(path)])
                require(result.status == PASS, f"{name} {result.status.name} {result.message}")
                with TTFont(path, lazy=True) as font:
                    require(font.flavor == "woff2" and font["head"].unitsPerEm == units,
                            f"Incorrect flavor or units per em in {name}")
                    require(axes(font) == design and bool(font["OS/2"].fsSelection & 1) == (style == "italic"),
                            f"Incorrect axes or style in {name}")
                    os2 = font["OS/2"]
                    require(os2.achVendID == VENDOR_ID, f"Incorrect vendor in {name}")
                    require(os2.xAvgCharWidth == os2.recalcAvgCharWidth(font),
                            f"Stale average advance in {name}")
                    widths = advances(font)
                    required = set(map(ord, RUN_PUNCTUATION.get(group, "")))
                    require(required <= widths.keys(), f"Missing punctuation for {name}")
                    maximum = max(width for width, _ in font["hmtx"].metrics.values())
                    require(font["hhea"].advanceWidthMax == maximum,
                            f"Stale maximum advance in {name}")
                    # Extra punctuation and spaces are available to the
                    # language aliases even outside the main CSS ranges.
                    require(codes <= widths.keys() <= reference.keys(), f"CSS coverage mismatch in {name}")
                    require(all(width == reference[cp] for cp, width in widths.items()),
                            f"Advance changed in {name}")
                check_web_subset(path, codes, desktop_face)
                report["files"].append({"file": name, "style": style, "css_codes": len(codes),
                                        "bytes": path.stat().st_size, "file_size": result.status.name})
            require(covered == reference.keys(), f"CSS does not cover the full {style} repertoire")
            print(f"{style} covers all {len(covered):,} code points")
        require(seen == packed, "Unreferenced web fonts")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=Path("fonts"))
    parser.add_argument("--archive", type=Path, default=Path("dist/Sora-Multilingual-Web.zip"))
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = check_web(args.archive, args.fonts)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    sizes = [item["bytes"] for item in report["files"]]
    print(f"{len(sizes)} WOFF2 files passed FontBakery file_size, {min(sizes):,}–{max(sizes):,} bytes")


if __name__ == "__main__":
    main()
