"""Check a complete FontBakery Universal run against the desktop files it audited."""

import argparse
import json
from collections import Counter
from pathlib import Path


def validate(folder, reports):
    """Check each pair including split reports of the expensive outline tests."""
    files = sorted(folder.glob("*.ttf"))
    if len(files) != 2:
        raise ValueError(f"Expected two desktop fonts in {folder}")
    results = {}
    for report in reports:
        for group in report["sections"]:
            for check in group["checks"]:
                name = check.get("filename")
                test = check["key"][1].removeprefix("<FontBakeryCheck:").removesuffix(">")
                status = check["result"]
                key = name, test
                if key in results:
                    raise ValueError(f"Duplicate result for {key}")
                results[key] = status
                if status == "WARN" and test == "file_size":
                    print(f"FontBakery file_size warning for {name}")
                elif status not in ("PASS", "INFO", "SKIP"):
                    raise ValueError(f"{name or 'Family'} {test} returned {status}")
    # Per-face and family counts of the version pinned in requirements.txt.
    if Counter(name for name, _ in results) != {None: 12, **{p.name: 115 for p in files}}:
        raise ValueError("Incomplete Universal profile or unexpected font names")
    for path in files:
        required = {"ots", "ttx_roundtrip", "freetype_rasterizer", "valid_glyphnames",
                    "opentype/post_table_version", "overlapping_path_segments", "unreachable_glyphs",
                    "math_signs_width", "soft_hyphen", "stylisticset_description"}
        required.add("interpolation_issues" if "[" in path.name else "contour_count")
        for test in required:
            if results.get((path.name, test)) != "PASS":
                raise ValueError(f"Missing pass for {path.name} {test}")
        size = path.stat().st_size
        if size > 9 * 1024**2 or results.get((path.name, "file_size")) != ("WARN" if size > 1024**2 else "PASS"):
            raise ValueError(f"Inconsistent size result for {path.name}")
    return Counter(results.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(validate(args.folder, [json.loads(path.read_text()) for path in args.reports]))
