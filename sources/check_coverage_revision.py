"""Compare every Sora 2.202 font with 2.201 and allow only the intended changes.

Variable, regional, Cuneiform and on-demand web fonts may change nothing but
the version. The static main fonts may also redraw the adapted scripts and
their tabular figures. All layout tables, character maps, widths and the
other outlines must stay identical. This ties the 2.201 shaping, Windows and
Office results to the new files.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from build_coverage import KIT, ROOT
from check import files, require
from check_static_overlaps import adapted

BEFORE = ROOT / "output/Sora-2.201"
VERSION = {"head", "name"}
OUTLINES = {"glyf", "loca", "maxp", "hmtx", "hhea", "CFF "}


def table(font, tag):
    """Read decoded data without rebuilding it, including transformed WOFF2 tables."""
    if font.flavor == "woff2":
        entry = font.reader.tables[tag]
        return entry.transformVersion, entry.origLength, entry.loadData(font.reader.transformBuffer)
    return font.reader[tag]


def names(font):
    return sorted((n.nameID, n.platformID, n.platEncID, n.langID,
                   n.toUnicode().replace("2.201", "#").replace("2.202", "#")) for n in font["name"].names)


def drawing(glyphs, name):
    pen = RecordingPen()
    glyphs[name].draw(pen)
    return pen.value


def compare(before, after, rel, static):
    with TTFont(before / rel, lazy=True) as a, TTFont(after / rel, lazy=True) as b:
        require(a.flavor == b.flavor and set(a.reader.keys()) == set(b.reader.keys()), f"Changed tables in {rel}")
        changed = {t for t in a.reader.keys() if t != "GlyphOrder" and table(a, t) != table(b, t)}
        allowed = VERSION | (OUTLINES if static else {"CFF "})
        require(changed <= allowed, f"Unexpected changes in {rel}: {sorted(changed - allowed)}")
        require(names(a) == names(b), f"Changed names in {rel}")
        x, y = dict(vars(a["head"])), dict(vars(b["head"]))
        for key in ("tableTag", "checkSumAdjustment", "fontRevision"):
            x.pop(key), y.pop(key)
        require(x == y, f"Changed head metadata in {rel}")
        order = a.getGlyphOrder()
        require(order == b.getGlyphOrder(), f"Changed glyph order in {rel}")
        redrawn = 0
        if changed & OUTLINES:
            require(all(a["hmtx"][g][0] == b["hmtx"][g][0] for g in order), f"Changed widths in {rel}")
            expected = set(adapted(a)) if static else set()
            left, right = a.getGlyphSet(), b.getGlyphSet()
            for name in order:
                if drawing(left, name) != drawing(right, name):
                    require(name in expected, f"Unexpected outline change in {rel} {name}")
                    redrawn += 1
            if "hhea" in changed:
                for key, value in vars(a["hhea"]).items():
                    require(key in ("minLeftSideBearing", "minRightSideBearing", "xMaxExtent") or
                            value == getattr(b["hhea"], key), f"Changed {key} in {rel}")
    return rel, sorted(changed), redrawn


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, default=BEFORE)
    parser.add_argument("--kit", type=Path, default=KIT)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    paths = [{p.relative_to(root).as_posix() for ext in ("ttf", "otf", "woff2") for p in root.rglob("*." + ext)}
             for root in (args.before, args.kit)]
    require(paths[0] == paths[1] and len(paths[0]) == 158, "Expected the same 158 fonts in both releases")
    static = {"fonts/" + rel.as_posix() for rel, _, _ in files() if "[wght]" not in rel.name}
    with ProcessPoolExecutor(args.jobs) as pool:
        jobs = [pool.submit(compare, args.before, args.kit, rel, rel in static) for rel in sorted(paths[0])]
        rows = [job.result() for job in jobs]
    result = dict(before="2.201", after="2.202", fonts=len(rows), static_fonts=len(static),
                  version_only=sum(not redrawn for _, _, redrawn in rows),
                  files=[dict(file=rel, tables=tables, redrawn_glyphs=redrawn) for rel, tables, redrawn in rows])
    require(all((row["redrawn_glyphs"] > 0) == (row["file"] in static) for row in result["files"]),
            "Expected new outlines in every static main font and nowhere else")
    if args.report:
        args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    counts = [row["redrawn_glyphs"] for row in result["files"] if row["redrawn_glyphs"]]
    print(f"{len(rows)} fonts compared. {result['version_only']} changed only their version. "
          f"{len(counts)} static fonts have {min(counts)}-{max(counts)} cleaned glyphs with identical widths and layout.")


if __name__ == "__main__":
    main()
