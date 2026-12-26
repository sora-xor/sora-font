"""Compare the main Sora desktop fonts with the pinned 2.100 reference."""

import argparse
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from check import ROOT, files, require
from fontbakery_sora import BASELINE, REQUIRED, TOPOLOGY


def registrations(face):
    """Keep the script, language and feature relationship, even for default languages."""
    rows = set()
    for table in ("GSUB", "GPOS"):
        for i, script in enumerate(face.get_table_script_tags(table)):
            languages = face.get_script_language_tags(table, i)
            for j, language in [(0xFFFF, "dflt"), *enumerate(languages)]:
                rows.add((table, script, language, ""))
                for feature in face.get_language_feature_tags(table, i, j):
                    rows.add((table, script, language, feature))
    return rows


def compare_outlines(reference, candidate, codes, label):
    """Compare the actual paths, including control points, before any simplification."""
    for cp in codes:
        old = reference.get_nominal_glyph(cp)
        new = candidate.get_nominal_glyph(cp)
        require(old and new, f"{label} missing U+{cp:04X}")
        a, b = RecordingPen(), RecordingPen()
        reference.draw_glyph_with_pen(old, a)
        candidate.draw_glyph_with_pen(new, b)
        require(a.value == b.value, f"{label} changed drawing for U+{cp:04X}")
        require(reference.get_glyph_h_advance(old) == candidate.get_glyph_h_advance(new),
                f"{label} changed advance for U+{cp:04X}")


def compare_face(path, original):
    data = path.read_bytes()
    before, after = hb.Face(original), hb.Face(data)
    require(before.upem == after.upem and before.axis_infos == after.axis_infos,
            f"{path.name} changed design units or axes")
    require(set(before.unicodes) == REQUIRED, f"Invalid reference coverage for {path.name}")
    missing = REQUIRED.difference(after.unicodes)
    require(not missing, f"{path.name} lost characters {sorted(map(hex, missing))[:5]}")
    systems = registrations(before)
    lost = systems - registrations(after)
    require(not lost, f"{path.name} missing language or feature registrations {sorted(lost)[:5]}")
    with TTFont(BytesIO(original), lazy=True) as old, TTFont(BytesIO(data), lazy=True) as new:
        scripts = set(old["meta"].data["slng"].split(", "))
        require(scripts <= set(new["meta"].data["slng"].split(", ")),
                f"{path.name} lost script tags")
        require(new["name"].getBestFamilyName() == old["name"].getBestFamilyName() == "Sora",
                f"{path.name} changed family")
    # Check every encoded character at the three masters and in each static.
    # Count the nine reviewed forms again at intermediate integer weights.
    left, right = hb.Font(before), hb.Font(after)
    weights = range(100, 801) if before.axis_infos else [None]
    comparisons = 0
    for weight in weights:
        if weight is not None:
            for font in (left, right):
                font.set_variations({"wght": weight})
        codes = REQUIRED if weight in (None, 100, 400, 800) else TOPOLOGY
        compare_outlines(left, right, codes, f"{path.name} {weight or 'static'}")
        comparisons += len(codes)
    return {
        "sha256": sha256(data).hexdigest(), "reference_sha256": sha256(original).hexdigest(),
        "bytes": len(data), "codepoints": len(after.unicodes), "scripts": sorted(scripts),
        "preserved_registrations": len(systems), "drawing_and_advance_pairs": comparisons,
        "reviewed_forms": len(TOPOLOGY) * len(weights),
    }


def audit(fonts, reference):
    with reference.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    require(digest == BASELINE["archive_sha256"], "Expected the original Sora 2.100 full archive")
    rows = {}
    with ZipFile(reference) as archive:
        for rel, _, _ in files():
            if rel.suffix == ".woff2":
                continue
            original = archive.read("fonts/" + rel.as_posix())
            rows[rel.as_posix()] = compare_face(fonts / rel, original)
            print(f"{rel} passed", flush=True)
    require(len(rows) == 34, "Expected 34 desktop fonts")
    return {"reference_archive_sha256": digest, "files": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--reference", type=Path, required=True, help="Original 2.100 Sora-Multilingual.zip")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    results = audit(args.fonts, args.reference)
    args.report.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {sum(r['drawing_and_advance_pairs'] for r in results['files'].values()):,} drawings and advances.")
