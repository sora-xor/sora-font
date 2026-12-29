"""Build the full desktop Sora family with compact layout and new TrueType drawings."""

import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import ots
import uharfbuzz as hb
from fontbakery.codetesting import CheckTester
from fontbakery.status import PASS
from fontTools.agl import toUnicode
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable

from check import ROOT, files, require
from check_armenian import check_file
from extensions.desktop_forms import apply as draw_static_forms
from extensions.desktop_hints import optimize as compact_hints
from extensions.dzongkha_packing import compact_gvar, pack_graph, positioning_graph
from package import archive
from package_multilingual import check_face, checksums

PACKAGE = "Sora-Multilingual-Desktop.zip"


def raw_table(font, tag, data):
    table = DefaultTable(tag)
    table.data = data
    font[tag] = table


def pack_layout(font):
    # Deduplicate whole subtables. Keep the original when alignment, offsets
    # or extension lookup placement would make the packed version larger.
    for tag in ("GSUB", "GPOS"):
        graph = positioning_graph(font, tag)
        data = pack_graph(*graph)
        if len(data) < font.reader.tables[tag].length:
            raw_table(font, tag, data)
        else:
            raw_table(font, tag, font.reader[tag])


def compact_cff(font):
    """Shorten internal CFF glyph names, preserving Adobe text extraction."""
    top = font["CFF "].cff.topDictIndex[0]
    require(not hasattr(top, "ROS"), "Expected name-keyed source CFF")
    # Retain every encoded PostScript name. Build the CFF name index only
    # after compiling layout with the original names and glyph order.
    used = set(top.charset)
    encoded = {n for t in font["cmap"].tables for n in t.cmap.values()}
    names = []
    for gid, old in enumerate(top.charset):
        name = old
        if gid and old not in encoded:
            text = toUnicode(old)
            # AGL recognises dot suffixes as variants of the same text.
            if text and all(ord(c) <= 0xFFFF for c in text):
                base = "uni" + "".join(f"{ord(c):04X}" for c in text)
                base = min(base, old.split(".")[0], key=len)
                for suffix in "abcdefghijklmnopqrstuvwxyz":
                    trial = base + "." + suffix
                    if trial not in used:
                        break
            else:
                trial = f"g{gid}"
            if len(trial) < len(old) and trial not in used and toUnicode(trial) == text:
                name = trial
                used.add(name)
        names.append(name)
    cs = top.CharStrings
    cs.charStrings = {n: cs.charStrings[old] for n, old in zip(names, top.charset)}
    top.charset = names


def verify(path, source, italic, weight, rel):
    ots.sanitize(str(path), check=True, capture_output=True)
    if rel.parent.name == "ttf":
        (result,) = CheckTester("contour_count")([str(path)])
        require(result.status == PASS, f"{rel} failed stock contour_count: {result.message}")
    with TTFont(source, lazy=True) as a, TTFont(path, lazy=True, checkChecksums=2) as b:
        check_face(b, rel, italic, weight)
        if rel.suffix == ".otf":
            require(a.getBestCmap() == b.getBestCmap(), f"{rel} changed encoded glyph names")
            for old, new in zip(a.getGlyphOrder(), b.getGlyphOrder(), strict=True):
                require(old == new or toUnicode(old) == toUnicode(new), f"{rel} changed text for {old}")
        for tag in ("GSUB", "GPOS"):
            require(
                positioning_graph(a, tag) == positioning_graph(b, tag),
                f"{path.name} changed {tag} lookup data",
            )
        if "gvar" in a:
            require(
                all(a["gvar"].variations[n] == b["gvar"].variations[n] for n in a.getGlyphOrder()),
                f"{path.name} changed variation data",
            )
        require(set(a.reader.keys()) == set(b.reader.keys()), f"{path.name} changed table list")
        for tag in set(a.reader.keys()) - {
            "head",
            "GSUB",
            "GPOS",
            "CFF ",
            "gvar",
            "glyf",
            "loca",
            "hmtx",
            "maxp",
        }:
            require(a.reader[tag] == b.reader[tag], f"{path.name} changed {tag}")
    src, dst = [hb.Font(hb.Face(p.read_bytes())) for p in (source, path)]
    require(src.face.glyph_count == dst.face.glyph_count, f"{path.name} glyph count mismatch")
    require(
        set(src.face.unicodes) == set(dst.face.unicodes)
        and all(src.get_nominal_glyph(c) == dst.get_nominal_glyph(c) for c in src.face.unicodes),
        f"{path.name} changed Unicode coverage",
    )
    for gid in range(src.face.glyph_count):
        require(
            src.get_glyph_h_advance(gid) == dst.get_glyph_h_advance(gid),
            f"{path.name} changed advance of glyph {gid}",
        )
    check_file(path, source, all_weights=weight is None)


def make_face(source, dest, rel, italic, weight):
    src = source / rel
    path = dest / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with TTFont(src, lazy=True, recalcBBoxes=False, recalcTimestamp=False) as font:
        check_face(font, rel, italic, weight)
        pack_layout(font)
        if weight is None:
            data = compact_gvar(font)
            # Keep the main build's packed runs instead of re-encoding them
            # when the additional desktop compaction only improves GSUB.
            raw_table(font, "gvar", min(font.reader["gvar"], data, key=len))
        elif rel.suffix == ".otf":
            compact_cff(font)
        else:
            draw_static_forms(font)
            compact_hints(font)
        # Retain shared string offsets in the original name table.
        raw_table(font, "name", font.reader["name"])
        font.save(path)
    verify(path, src, italic, weight, rel)
    require(path.stat().st_size < src.stat().st_size, f"No size gain in {rel}")
    print(f"{rel}  {src.stat().st_size:,} to {path.stat().st_size:,} bytes", flush=True)
    return {
        "source_sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
        "before": src.stat().st_size,
        "after": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def build(source, dest, jobs):
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest) as temp:
        folder = Path(temp)
        entries = {}
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            tasks = {
                "fonts/" + rel.as_posix(): pool.submit(make_face, source, folder / "fonts", rel, i, w)
                for rel, i, w in files()
                if rel.suffix != ".woff2"
            }
            report = {key: task.result() for key, task in tasks.items()}
        for name in report:
            entries[name] = (folder / name).read_bytes()
        finish_package(source, folder, dest, entries, report)


def finish_package(source, folder, dest, entries, report):
    expected = {"fonts/" + rel.as_posix() for rel, _, _ in files() if rel.suffix != ".woff2"}
    require(set(entries) == set(report) == expected, "Incomplete desktop family")
    for name, record in report.items():
        original = (source / Path(name).relative_to("fonts")).read_bytes()
        require(
            record
            == {
                "before": len(original),
                "after": len(entries[name]),
                "source_sha256": hashlib.sha256(original).hexdigest(),
                "sha256": hashlib.sha256(entries[name]).hexdigest(),
            },
            f"{name} changed during packaging",
        )
    # An extracted release carries its own credits and changelog. A build
    # directory with only the font files uses the current project documents.
    documents = ("AUTHORS.txt", "CONTRIBUTORS.txt", "FONTLOG.txt")
    credits_dir = source.parent if all((source.parent / n).is_file() for n in documents) else ROOT
    for name in documents:
        entries[name] = (credits_dir / name).read_bytes()
    with TTFont(source / "ttf/Sora-Regular.ttf", lazy=True) as font:
        credits = font["name"].getDebugName(0)
    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    entries["OFL.txt"] = (credits + "\n\n" + terms[terms.index("This Font Software is licensed") :]).encode()
    entries["README.txt"] = (
        "Sora multilingual desktop · optimized edition\n\n"
        "These are separate builds. For the Windows Office proofs, use the\n"
        "original static TrueTypes from Sora-Multilingual.zip.\n\n"
        "Every file contains all 4,349 characters across 19 scripts, including\n"
        "99 Armenian characters. Try Հայերեն · Երևան · Բարե՛վ, աշխարհ։ · 12 500 ֏\n\n"
        "Install one format at a time. All three use the same Sora menu names.\n"
        "Remove any previous copy before replacing it.\n\n"
        "fonts/variable   Install both TTFs for weights 100 to 800 and italics.\n"
        "fonts/ttf        Choose from 16 static styles with revised Devanagari\n"
        "                 and Thai forms for ः ख छ ख़ १ ॿ ฐ ๏ ๕ and related forms.\n"
        "                 These 31 glyphs per style have no TrueType hints.\n"
        "fonts/otf        Choose from 16 CFF styles. Some unencoded alternates have\n"
        "                 shorter internal names. Encoded names stay unchanged.\n"
        "                 OTFs and variable TTFs keep the original drawings.\n\n"
        "Armenian punctuation keeps its spacing with discretionary ligatures.\n"
        "The fraction feature affects the digits on each side of the bar.\n\n"
        "All 34 files are smaller than their source builds. They still exceed\n"
        "the stock FontBakery 1 MiB warning threshold. See sizes.json for byte\n"
        "counts and SHA-256 hashes of the source and desktop files.\n"
    ).encode()
    entries["sizes.json"] = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    entries["SHA256SUMS"] = checksums(entries)
    out = folder / PACKAGE
    archive(out, entries)
    with ZipFile(out) as z:
        require(
            sorted(entries) == z.namelist() and all(z.read(k) == v for k, v in entries.items()),
            "ZIP verification failed",
        )
    out.replace(dest / PACKAGE)
    manifest = PACKAGE.removesuffix(".zip") + "-SHA256SUMS"
    (dest / manifest).write_bytes(checksums({PACKAGE: (dest / PACKAGE).read_bytes()}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    build(args.fonts, args.output, args.jobs)
