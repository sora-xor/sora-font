"""Check the published CSS ranges and run FontBakery's size check on each web download."""

import argparse
import hashlib
import json
import re
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import category
from zipfile import ZipFile

from fontbakery.codetesting import CheckTester
from fontbakery.status import PASS
from fontTools.ttLib import TTFont

from check import glyph_positions, load_font
from check_bashkir import check_web_subset, drawing
from metadata import VENDOR_ID
from multilingual_web import (ADDITIONAL_GROUPS, ADDITIONAL_INDIC, EXPANDED_NAMES, EXPANDED_RUN_PUNCTUATION,
                              MYANMAR_SIGNS, RUN_PUNCTUATION, WEB_GROUPS, shape)
from multilingual_web_marks import (EXPANDED_MARK_FAMILIES, MARK_FAMILIES, language_stylesheet,
                                    mark_stylesheet)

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
GREEK_MARKS = {0x0300, 0x0301, 0x0304, 0x0306, 0x0308, 0x0313, 0x0314, 0x0342, 0x0343, 0x0344, 0x0345}
EXPANDED_MARK_RANGES = {
    **MARK_RANGES,
    "latin-cyrillic": MARK_RANGES["latin-cyrillic"] | GREEK_MARKS,
    "greek": GREEK_MARKS,
    "indic": MARK_RANGES["indic"] | {0x1CD0, 0x1CD2, 0x1CD5, 0x1CD6, 0x1CD8, 0x1CDA, 0x1CF4},
    "gujarati": {0x0951, 0x0952},
    "gurmukhi": {0x0951, 0x0952},
    "odia": {0x0951, 0x0952, 0x1CDA},
    "tamil": {0x0951, 0x0952, 0x1CDA},
    "telugu": {0x0951, 0x0952, 0x1CD5, 0x1CD6, 0x1CD8, 0x1CDA},
    "kannada": {0x0951, 0x0952, 0x1CD0, 0x1CD2, 0x1CDA, 0x1CF4},
    "malayalam": {0x0951, 0x0952, 0x1CDA},
}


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


def check_new_script(path, group, codes, desktop):
    """Compare the exported subset to desktop after WOFF2 decoding and OTS."""
    web = load_font(path)
    digits = "".join(chr(cp) for cp in sorted(codes) if category(chr(cp)) in ("Nd", "Sc"))
    if digits:
        for weight in (100, 400, 575, 800):
            web.set_variations({"wght": weight})
            desktop.set_variations({"wght": weight})
            reference = glyph_positions(desktop, digits, tnum=True)
            for (original, _), (glyph, pos) in zip(reference, glyph_positions(web, digits, tnum=True), strict=True):
                require(pos.x_advance == 676 and glyph.codepoint and
                        drawing(web, glyph.codepoint) == drawing(desktop, original.codepoint),
                        f"Changed tabular figures in {path.name} at {weight}")
    for lang, text in ADDITIONAL_GROUPS[group][1]:
        require(set(map(ord, text)) - {0x20} <= codes, f"CSS splits {text!r} in {path.name}")
        for weight in (100, 400, 575, 800):
            original = shape(desktop, lang, text, weight)
            packaged = shape(web, lang, text, weight)
            require(packaged and len(original) == len(packaged), f"Changed shaping in {path.name} for {text!r}")
            for (base, *placement), (gid, *actual) in zip(original, packaged, strict=True):
                require(base and gid and placement == actual and drawing(desktop, base) == drawing(web, gid),
                        f"Changed {lang} glyph or placement at {weight} in {path.name} for {text!r}")


def check_web(archive, fonts):
    # FontBakery 1.1.0's CLI ignores .woff2. Its Python runner accepts the
    # same file directly. Pass a single path per call and keep default limits.
    size_check = CheckTester("file_size")
    report = {"archive": archive.name, "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
              "fontbakery": version("fontbakery"), "files": []}
    with TTFont(fonts / "variable" / "Sora[wght].ttf", lazy=True) as upright:
        expanded = upright["name"].getDebugName(5) in EXPANDED_NAMES
    families = EXPANDED_MARK_FAMILIES if expanded else MARK_FAMILIES
    punctuation = EXPANDED_RUN_PUNCTUATION if expanded else RUN_PUNCTUATION
    marks = EXPANDED_MARK_RANGES if expanded else MARK_RANGES
    shared_marks = set.union(*marks.values()) if expanded else SHARED_MARKS
    with ZipFile(archive) as bundle, TemporaryDirectory() as tmp:
        require(len(bundle.namelist()) == len(set(bundle.namelist())), "Duplicate archive member")
        require(bundle.read("sora-marks.css") == mark_stylesheet(families), "Stale language-specific web CSS")
        packed = {name for name in bundle.namelist() if name.endswith(".woff2")}
        if expanded:
            expected = {f"fonts/Sora-{group}-{style}.woff2" for group in WEB_GROUPS for style in ("normal", "italic")}
            require(packed == expected, "Incorrect set of expanded web fonts")
        css = bundle.read("sora.css")
        localized = language_stylesheet(punctuation, families)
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
                revision = source["head"].fontRevision
                identity = {key: source["name"].getDebugName(key) for key in (3, 5)}
            require((identity[5] in EXPANDED_NAMES) == expanded, f"Mixed web editions in {desktop}")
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
                duplicated = (covered & codes) - SHARED_CONTROLS - shared_marks
                require(not duplicated, f"Duplicate CSS character assignment in {name}: {duplicated}")
                group = name.removeprefix("fonts/Sora-").removesuffix(f"-{style}.woff2")
                require(codes & shared_marks == marks.get(group, set()),
                        f"Incorrect inherited mark coverage in {name}")
                # Explicitly guard the controls in the browser regressions.
                controls = {0x25CC} if group in families else set()
                if group in {"indic", "thai"}:
                    controls.add(0x200D)
                if expanded and group in ADDITIONAL_INDIC:
                    controls.update({0x200C, 0x200D})
                if group in {"myanmar", "latin-cyrillic"}:
                    controls = SHARED_CONTROLS
                require(codes & SHARED_CONTROLS == controls, f"Incorrect shared controls in {name}")
                covered.update(codes)
                path = Path(tmp) / Path(name).name
                path.write_bytes(bundle.read(name))
                result, = size_check([str(path)])
                require(result.status == PASS, f"{name} {result.status.name} {result.message}")
                with TTFont(path, lazy=True) as font:
                    require(font["head"].fontRevision == revision and
                            all(font["name"].getDebugName(k) == v for k, v in identity.items()),
                            f"Mixed release versions in {name}")
                    require(font.flavor == "woff2" and font["head"].unitsPerEm == units,
                            f"Incorrect flavor or units per em in {name}")
                    require(axes(font) == design and bool(font["OS/2"].fsSelection & 1) == (style == "italic"),
                            f"Incorrect axes or style in {name}")
                    os2 = font["OS/2"]
                    require(os2.achVendID == VENDOR_ID, f"Incorrect vendor in {name}")
                    require(os2.xAvgCharWidth == os2.recalcAvgCharWidth(font),
                            f"Stale average advance in {name}")
                    widths = advances(font)
                    required = set(map(ord, punctuation.get(group, "")))
                    if group == "myanmar" and identity[5] in {"Version 2.102", "Version 2.104", *EXPANDED_NAMES}:
                        required.update(MYANMAR_SIGNS.intersection(reference))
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
                if expanded and group in ADDITIONAL_GROUPS:
                    check_new_script(path, group, codes, desktop_face)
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
