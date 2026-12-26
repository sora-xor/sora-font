"""Compare complete Sora release and stock Universal audits of the same fonts."""

import argparse
from collections import Counter
import json
from pathlib import Path

from fontTools.ttLib import TTFont

from check import ROOT, files, require
from check_multilingual_fontbakery import DESKTOP_CHECKS, input_hashes, validate_face
from fontbakery_sora import REQUIRED
from package_multilingual import SCRIPTS, check_face


def results(path):
    """Index actual check executions by face and ID, including family checks."""
    report = json.loads(path.read_text(encoding="utf-8"))
    rows = {}
    for section in report["sections"]:
        counts = Counter()
        for check in section["checks"]:
            key = check.get("filename"), check["key"][1]
            status = check["result"]
            require(key not in rows, f"{path} repeats {key}")
            levels = {log["status"] for log in check["logs"]}
            require(status in levels and levels <= {status, "PASS"}, f"{path} inconsistent logs for {key}")
            rows[key] = status
            counts[status] += 1
        require(counts == Counter(section["result"]), f"{path} inconsistent section totals")
    require(Counter(rows.values()) == Counter(report["result"]), f"{path} inconsistent totals")
    return rows


def compare(fmt, names, universal, release):
    """Require every unaffected check to give the same result as in Universal."""
    family = {check for name, check in universal if name is None}
    require(len(family) == 12 and family <= DESKTOP_CHECKS.keys(), f"{fmt} incomplete family checks")
    individual = DESKTOP_CHECKS.keys() - family
    want = {(None, check) for check in family}
    want.update((name, check) for name in names for check in individual)
    require(universal.keys() == want, f"{fmt} incomplete stock Universal report")

    expected = universal.copy()
    for name in names:
        # Record both audits separately. Only the size and contour references
        # differ. The three design checks are additional requirements.
        expected[name, "<FontBakeryCheck:file_size>"] = "PASS"
        del expected[name, "<FontBakeryCheck:contour_count>"]
        expected[name, "<FontBakeryCheck:sora/contour_count>"] = "PASS" if fmt == "ttf" else "SKIP"
        for check in ("desktop_growth", "multilingual_coverage", "ink_topology"):
            expected[name, f"<FontBakeryCheck:sora/{check}>"] = "PASS"
    require(release.keys() == expected.keys(), f"{fmt} missing or unexpected Sora check executions")
    for key, status in release.items():
        require(status in {"PASS", "SKIP", "INFO"} and status == expected[key],
                f"{fmt} {key} expected {expected[key]}, got {status}")


def verify(fonts, universal, release):
    require(universal.resolve() != release.resolve(), "Keep the two audits in separate directories")
    hashes = sorted(input_hashes(fonts))
    for folder in (universal, release):
        manifest = folder / "fonts.sha256"
        require(sorted(manifest.read_text(encoding="utf-8").splitlines()) == hashes,
                f"Font inputs differ from {manifest}")
    # Check every shipped web file too. FontBakery's CLI only takes desktop fonts.
    repertoire = None
    for rel, italic, weight in files():
        with TTFont(fonts / rel, lazy=True) as font:
            check_face(font, rel, italic, weight)
            codes = set(font.getBestCmap())
            if repertoire is None:
                repertoire = codes
            require(REQUIRED <= codes and codes == repertoire, f"Repertoire mismatch for {rel}")
    print(f"{len(hashes)} main Sora files, {len(repertoire):,} characters, all {len(SCRIPTS)} scripts")
    for fmt in ("variable", "ttf", "otf"):
        paths = [fonts / rel for rel, _, _ in files() if rel.parent.name == fmt]
        names = {path.name for path in paths}
        stock = results(universal / f"{fmt}.json")
        project = results(release / f"{fmt}.json")
        for path in paths:
            validate_face(path, {key: status for (name, key), status in stock.items() if name == path.name})
        compare(fmt, names, stock, project)
        print(f"{fmt}  {len(names)} fonts  Universal {dict(Counter(stock.values()))}  "
              f"Sora {dict(Counter(project.values()))}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--universal", type=Path, required=True, help="Validated stock Universal reports")
    parser.add_argument("--release", type=Path, required=True, help="Full Sora release profile reports")
    args = parser.parse_args()
    verify(args.fonts, args.universal, args.release)
