"""Check the extracted Sora desktop release against its sources and stock Universal reports."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import uharfbuzz as hb
from fontTools.agl import toUnicode
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from check import ROOT, check_font, files, require
from check_multilingual_fontbakery import validate
from package_multilingual import check_face


def drawing(font, gid):
    pen = RecordingPen()
    font.draw_glyph_with_pen(gid, pen)
    return pen.value


def compare(source, desktop, record, rel, italic, weight):
    original, packed = source.read_bytes(), desktop.read_bytes()
    require(record == {
        "before": len(original), "after": len(packed),
        "source_sha256": hashlib.sha256(original).hexdigest(),
        "sha256": hashlib.sha256(packed).hexdigest(),
    } and len(packed) < len(original), f"Size or hash mismatch for {rel}")

    old, new = (hb.Font(hb.Face(data)) for data in (original, packed))
    require(old.face.glyph_count == new.face.glyph_count, f"Glyph count changed in {rel}")
    static_ttf = rel.parent.name == "ttf"
    check_font(desktop, italic, weight, set(old.face.unicodes), desktop_forms=static_ttf)
    changes = set()
    with TTFont(desktop, lazy=True) as font:
        check_face(font, rel, italic, weight)
        if rel.suffix == ".otf":
            with TTFont(source, lazy=True) as ref:
                require(ref.getBestCmap() == font.getBestCmap(), f"Encoded names changed in {rel}")
                for a, b in zip(ref.getGlyphOrder(), font.getGlyphOrder(), strict=True):
                    require(a == b or toUnicode(a) == toUnicode(b), f"AGL mapping changed for {a} in {rel}")
        if static_ttf:
            cmap = font.getBestCmap()
            forms = {cmap[ord(c)] for c in "ःखछख़१ॿฐ๏๕"} | {"onedeva.tnum", "uni0E10.less", "uni0E55.tnum"}
            changes = {font.getGlyphID(name) for name in forms}
            require(len(changes) == 12, f"Missing text forms in {rel}")
            for name in forms:
                require(not font["glyf"][name].program, f"Stale hints in {rel} {name}")
    for gid in range(old.face.glyph_count):
        require(old.get_glyph_h_advance(gid) == new.get_glyph_h_advance(gid),
                f"Advance changed in {rel} glyph {gid}")
        changed = drawing(old, gid) != drawing(new, gid)
        require(changed == (gid in changes), f"Unexpected outline in {rel} glyph {gid}")


def check(source, folder, reports):
    sizes = json.loads((folder / "sizes.json").read_text())
    faces = [(rel, i, w) for rel, i, w in files() if rel.suffix != ".woff2"]
    paths = {folder / "fonts" / rel for rel, _, _ in faces}
    require(paths == {p for p in (folder / "fonts").rglob("*") if p.is_file()},
            "Unexpected desktop file list")
    require(set(sizes) == {p.relative_to(folder).as_posix() for p in paths}, "Incomplete sizes.json")
    counts = Counter()
    for fmt in ("variable", "ttf", "otf"):
        group = sorted(p for p in paths if p.parent.name == fmt)
        data = json.loads((reports / (fmt + ".json")).read_text())
        counts.update(validate(data, group))
        # validate() checks each stock diagnostic against the actual file.
        # The original build can have contour advisories. This one cannot.
        for section in data["sections"]:
            for result in section["checks"]:
                if fmt == "otf" and result["key"][1] == "<FontBakeryCheck:typoascender_exceeds_Agrave>":
                    require(result["result"] == "PASS", f"Missing capital accent check in {result['filename']}")
                if result["result"] == "WARN":
                    require(result["key"][1] == "<FontBakeryCheck:file_size>",
                            f"Unexpected desktop warning in {result.get('filename')} {result['key'][1]}")
    for rel, italic, weight in faces:
        compare(source / rel, folder / "fonts" / rel, sizes["fonts/" + rel.as_posix()], rel, italic, weight)
    print(f"Verified {len(faces)} desktop fonts against the main family. Stock Universal {dict(counts)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--desktop", type=Path, required=True, help="Extracted distribution root")
    parser.add_argument("--reports", type=Path, required=True, help="Universal JSON report directory")
    args = parser.parse_args()
    check(args.fonts, args.desktop, args.reports)
