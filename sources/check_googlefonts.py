"""Run the Google Fonts profile on the staged family in isolation."""

import argparse
from importlib.metadata import version
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import name

from fontTools.ttLib import TTFont
from gfsubsets import CodepointsInSubset


# Reviewed omissions in gfsubsets 2025.11.4. A smaller gap is fine. Replacing
# one omitted character with another must not slip through a count-only check.
REVIEWED_GAPS = {
    0x02D8, 0x02D9, 0x02DB, 0x0302, 0x0306, 0x0307, 0x030A, 0x030B, 0x030C,
    0x0312, 0x031B, 0x0326, 0x0327, 0x0328, 0x0331, 0x0335, 0x0336, 0x17DB,
    0x2007, 0x2021, 0x202F, 0x2030, 0x2074, 0x2264, 0x2265, 0x25CC, 0xE000,
    0xFB01, 0xFB02,
}


def regressions(data, missing, online):
    """Keep all findings visible and reject changes to the reviewed warnings."""
    for cp in sorted(missing - REVIEWED_GAPS):
        yield f"New web coverage gap U+{cp:04X}"
    seen = set()
    for section in data["sections"]:
        for group in section["checks"]:
            for check in group if isinstance(group, list) else [group]:
                if check["result"] != "WARN":
                    continue
                check_id = check["key"][1].removeprefix("<FontBakeryCheck:").removesuffix(">")
                filename = check.get("filename", "family")
                key = (check_id, filename)
                messages = [log["message"] for log in check["logs"] if log["status"] == "WARN"]
                msg = messages[0] if len(messages) == 1 and isinstance(messages[0], dict) else {}
                text = msg.get("message", "")
                code = msg.get("code")
                known = (
                    (check_id == "googlefonts/vendor_id" and code == "unknown"
                     and "VendorID value 'NONE'" in text)
                    or (online and check_id == "googlefonts/metadata/designer_profiles"
                        and code == "profile-not-found" and "Jonathan Barnbrook" in text)
                    or (check_id == "googlefonts/metadata/unreachable_subsetting"
                        and code == "unreachable-subsetting" and missing
                        and {int(cp, 16) for cp in re.findall(r"U\+([0-9A-F]+)", text)} == missing)
                )
                if not known or key in seen or filename not in {"Sora[wght].ttf", "Sora-Italic[wght].ttf"}:
                    yield f"Review {filename} {check_id} [{code}]"
                seen.add(key)
    if len(seen) != data["result"].get("WARN", 0):
        yield "FontBakery warning count differs from the reviewed results"


def web_coverage(family, fonts, report):
    """List the difference between self-hosted and hosted character sets."""
    metadata = (family / "METADATA.pb").read_text(encoding="utf-8")
    subsets = re.findall(r'^subsets:\s*"([^"]+)"', metadata, re.MULTILINE)
    # "menu" is a preview, not a writing system served via CSS.
    subsets = [s for s in subsets if s != "menu"]
    served = set().union(*(CodepointsInSubset(s) for s in subsets))
    repertoires = []
    for path in fonts:
        with TTFont(path) as font:
            repertoires.append(set(font.getBestCmap()))
    if not subsets or repertoires[0] != repertoires[1]:
        raise ValueError("Expected declared subsets and identical upright and italic coverage")
    missing = repertoires[0] - served
    lines = [
        "# Sora · Google Fonts web coverage", "",
        f"The full variable files each contain {len(repertoires[0])} code points. "
        f"The {', '.join(subsets)} definitions in gfsubsets {version('gfsubsets')} "
        f"leave {len(missing)} outside the proposed web subsets.", "",
        "This compares local definitions with the submitted fonts. Test live CSS delivery "
        "after the update. For full coverage, use the two complete WOFF2s in the main ZIP.", "",
        "| Code point | Unicode name |", "| --- | --- |",
    ]
    for cp in sorted(missing):
        label = "Private-use Sora sign" if cp == 0xE000 else name(chr(cp), "Unnamed")
        lines.append(f"| U+{cp:04X} | {label} |")
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return missing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", type=Path, nargs="?", default=Path("dist/googlefonts/ofl/sora"))
    parser.add_argument("--report", type=Path, default=Path("dist/googlefonts.md"))
    parser.add_argument("--online", action="store_true",
                        help="also check published family metadata, links and language shaping")
    parser.add_argument("--check-warnings", action="store_true",
                        help="fail on new warnings or new hosted coverage gaps")
    args = parser.parse_args()
    args.report.parent.mkdir(exist_ok=True, parents=True)
    # FontBakery also searches the enclosing Git root for licenses. Check the
    # submission on its own so the repository-wide extension notices don't
    # count as a second copy of the submission's OFL.
    with TemporaryDirectory() as work:
        dest = Path(work) / "ofl/sora"
        shutil.copytree(args.family, dest)
        fonts = sorted(dest.glob("*.ttf"))
        if len(fonts) != 2:
            parser.error("Expected two Sora variable fonts")
        missing = web_coverage(dest, fonts, args.report.with_name("web-coverage.md"))
        results = Path(work) / "fontbakery.json"
        cmd = [sys.executable, "-m", "fontbakery", "check-googlefonts",
               "--loglevel", "INFO", "--succinct", "--full-lists", "--no-colors",
               "--error-code-on", "FAIL", "--ghmarkdown", args.report.resolve(), "--json", results, *fonts]
        if not args.online:
            cmd.insert(4, "--skip-network")
        result = subprocess.call(cmd, cwd=work)
        if result or not args.check_warnings:
            return result
        issues = list(regressions(json.loads(results.read_text()), missing, args.online))
        for issue in issues:
            print(issue, file=sys.stderr)
        return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
