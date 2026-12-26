"""Validate the three stock Universal reports for the complete desktop family."""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from fontbakery.codetesting import CheckTester
from fontbakery.profiles import opentype, universal
from fontTools.ttLib import TTFont

from check import ROOT, files, require


# A replacement or omitted check can leave the total unchanged. Compare
# against the installed, pinned Universal profile, excluding source checks.
DESKTOP_CHECKS = {
    f"<FontBakeryCheck:{name}>": section
    for profile in (opentype.PROFILE, universal.PROFILE)
    for section, names in profile["sections"].items() if section != "UFO Sources"
    for name in names
}


def input_hashes(fonts):
    """Match the paths in the distribution even for a staged build."""
    for rel, _, _ in files():
        with (fonts / rel).open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        yield f"{digest}  fonts/{rel.as_posix()}"


def verify_advisory(path, check, tester):
    """Reproduce the full diagnostic, including repeated rows, on the actual file."""
    result, = tester([str(path)])
    expected = {"code": result.message.code, "message": result.message.message}
    require(check["result"] == result.status.name and
            check["logs"] == [{"status": result.status.name, "message": expected}],
            f"{path.name} {check['key'][1]} differs from a fresh FontBakery check")


# The static TrueTypes have been compared with the unhinted variable and
# CFF outlines. These are visible parts of the drawings, including the
# visarga headline, the counter in १ and the solid centre of ๏.
REVIEWED_CONTOURS = {
    "visargadeva": (0x0903, 3), "khadeva": (0x0916, 2),
    "chadeva": (0x091B, 1), "khhadeva": (0x0959, 3),
    "onedeva": (0x0967, 2), "bbadeva": (0x097F, 2),
    "uni0E10": (0x0E10, 2), "uni0E4F": (0x0E4F, 3), "uni0E55": (0x0E55, 2),
}


def reviewed_contours(path, warning):
    """Verify every reported name and count, including duplicate Thai entries."""
    if path.parent.name != "ttf" or warning["code"] != "contour-count":
        return False
    text = warning["message"]
    items = re.findall(r"Glyph name: (\S+)\s+Contours detected: (\d+)\s+Expected:", text)
    if not items or len(items) != text.count("Glyph name:") or "--full-lists" in text:
        return False
    with TTFont(path, lazy=True) as font:
        if "fvar" in font or "glyf" not in font:
            return False
        cmap, glyf = font.getBestCmap(), font["glyf"]
        for name, count in items:
            cp, expected = REVIEWED_CONTOURS.get(name, (None, None))
            if cmap.get(cp) != name or int(count) != expected or glyf[name].numberOfContours != expected:
                return False
    return True


def validate_face(path, results):
    """A skipped regression check still counts towards the profile total."""
    require(len(results) == 115, f"Incomplete Universal checks for {path.name}")
    required = {
        "ots", "ttx_roundtrip", "freetype_rasterizer", "caps_vertically_centered",
        "unreachable_glyphs", "valid_glyphnames",
    }
    if path.suffix == ".ttf":
        required.add("overlapping_path_segments")
    if path.parent.name == "variable":
        required.add("interpolation_issues")
    for check in sorted(required):
        status = results.get(f"<FontBakeryCheck:{check}>", "missing")
        require(status == "PASS", f"{path.name} {check} was {status}")

    # WARN payloads are checked separately against the actual binary.
    expected_size = "WARN" if path.stat().st_size > 1024 ** 2 else "PASS"
    require(results.get("<FontBakeryCheck:file_size>") == expected_size,
            f"File size result missing or inconsistent with {path.name}")
    contours = results.get("<FontBakeryCheck:contour_count>")
    allowed = ("PASS", "WARN") if path.parent.name == "ttf" else ("SKIP",)
    require(contours in allowed, f"Unexpected contour count status for {path.name}: {contours}")


def validate(report, paths):
    """Report reviewed advisories and reject new ones, errors and incomplete runs."""
    names = {p.name: p for p in paths}
    counts = Counter()
    results = {name: {} for name in names}
    results[None] = {}  # Family checks have no filename.
    problems = []
    size = CheckTester("file_size")
    contours = CheckTester("contour_count")
    for section in report["sections"]:
        title = section["key"][0]
        totals = Counter(c["result"] for c in section["checks"])
        require(totals == Counter(section["result"]), f"Inconsistent totals for {title}")
        for check in section["checks"]:
            status = check["result"]
            counts[status] += 1
            key = check["key"][1]
            filename = check.get("filename")
            require(DESKTOP_CHECKS.get(key) == title, f"Unexpected check {key} in {title}")
            require(filename in results, f"Unexpected file {filename}")
            require(key not in results[filename], f"Repeated result for {filename} {key}")
            levels = {log["status"] for log in check["logs"]}
            require(status in levels and levels <= {status, "PASS"},
                    f"Inconsistent logs for {filename} {key}")
            results[filename][key] = status
            if filename and key == "<FontBakeryCheck:file_size>":
                verify_advisory(names[filename], check, size)
            if (filename and key == "<FontBakeryCheck:contour_count>"
                    and names[filename].parent.name == "ttf"):
                verify_advisory(names[filename], check, contours)
            if status in ("PASS", "INFO", "SKIP"):
                continue
            if status == "WARN" and filename:
                warnings = [log["message"] for log in check["logs"] if log["status"] == "WARN"]
                if len(warnings) == 1:
                    warning = warnings[0]
                    path = names[filename]
                    if ((key == "<FontBakeryCheck:file_size>" and warning["code"] == "large-font"
                         and 1024 ** 2 < path.stat().st_size <= 9 * 1024 ** 2)
                            or (key == "<FontBakeryCheck:contour_count>" and reviewed_contours(path, warning))):
                        print(f"{filename}  WARN  {warning['message']}")
                        continue
            problems.append(f"{status} {filename or 'family'} {key}")
    require(not problems, "\n".join(problems))
    require(counts == Counter(report["result"]), "Incomplete FontBakery report")
    # FontBakery 1.1.0 Universal runs 115 checks per file and 12 per family.
    # A profile upgrade should explicitly review new or retired checks.
    require(len(results[None]) == 12, "Incomplete family checks")
    for name, path in names.items():
        require(results[None].keys() | results[name].keys() == DESKTOP_CHECKS.keys(),
                f"Missing Universal checks for {name}")
        validate_face(path, results[name])
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--reports", type=Path, required=True, help="Folder with variable.json, ttf.json and otf.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--record-inputs", action="store_true", help="Save fonts.sha256 before running FontBakery and exit")
    mode.add_argument("--require-manifest", action="store_true", help="Reject reports without fonts.sha256")
    args = parser.parse_args()
    manifest = args.reports / "fonts.sha256"
    if args.record_inputs:
        args.reports.mkdir(parents=True, exist_ok=True)
        manifest.write_text("\n".join(input_hashes(args.fonts)) + "\n", encoding="utf-8")
        return
    if manifest.is_file() or args.require_manifest:
        recorded = manifest.read_text(encoding="utf-8").splitlines()
        require(sorted(recorded) == sorted(input_hashes(args.fonts)),
                f"FontBakery inputs differ from {manifest}")
        print(f"Verified {len(recorded)} font hashes against {manifest}")
    else:
        print("No fonts.sha256 supplied. Checking report contents only.")
    for fmt in ("variable", "ttf", "otf"):
        paths = [args.fonts / rel for rel, _, _ in files() if rel.parent.name == fmt]
        require(all(p.is_file() for p in paths), f"Missing {fmt} files")
        report = json.loads((args.reports / f"{fmt}.json").read_text(encoding="utf-8"))
        counts = validate(report, paths)
        print(f"{fmt}  {len(paths)} files  {dict(counts)}")


if __name__ == "__main__":
    main()
