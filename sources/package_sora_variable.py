"""Build a single Sora family with complete desktop VFs and on-demand web delivery."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import ots
from fontbakery.codetesting import CheckTester
from fontTools.ttLib import TTFont

from check import ROOT, load_font, require
from check_bashkir import check_instance
from check_multilingual_delivery import check_web
from extensions.dzongkha_packing import positioning_graph
from extensions.variable_packing import repack
from metadata import variable_name
from multilingual_web import web_files
from package import archive
from package_multilingual import check_face, checksums


PACKAGE = "Sora-Single-Family-Variable.zip"
INTRO = """Sora variable fonts

Desktop

Install the two TTFs in fonts/variable. Choose Sora for every language.
Both files include the full multilingual set, from Thin (100) through
ExtraBold (800). Use only one edition of Sora at a time.

For a website, deploy only the WOFF2 files from fonts/ and the stylesheets
and license described below. Keep the desktop TTFs off the web server.

"""


def read_bundle(path):
    with ZipFile(path) as bundle:
        require(len(bundle.namelist()) == len(set(bundle.namelist())), "Duplicate archive member")
        entries = {name: bundle.read(name) for name in bundle.namelist()}
    manifest = entries.pop("SHA256SUMS")
    require(manifest == checksums(entries), f"Incorrect file hashes in {path}")
    return entries


def verify(source, target, italic):
    """Allow different packing, but no new points, interpolation masks or layout rules."""
    with TTFont(source, lazy=True) as before, TTFont(target, lazy=True, checkChecksums=2) as after:
        check_face(after, target, italic, None)
        require(set(before.reader.keys()) == set(after.reader.keys()), "Table inventory changed")
        for tag in before.reader.keys():
            if tag in ("GPOS", "gvar"):
                continue
            a, b = before.reader[tag], after.reader[tag]
            if tag == "head":
                a, b = a[:8] + a[12:], b[:8] + b[12:]  # checkSumAdjustment
            require(a == b, f"{target.name} changed {tag}")
        graph = positioning_graph(before)
        require(graph == positioning_graph(after), f"{target.name} changed positioning")
        order = before.getGlyphOrder()
        require(order == after.getGlyphOrder(), "Glyph identity changed")
        left, right = before["gvar"].variations, after["gvar"].variations
        for name in order:
            require(left[name] == right[name], f"Weight deltas or IUP mask changed for {name}")
        tables = {tag: len(after.reader[tag]) for tag in ("glyf", "gvar", "GPOS", "GSUB")}
        result = dict(glyphs=len(order), characters=len(after.getBestCmap()), tables=tables,
                      positioning_nodes=len(graph[0]) - 1, tuples=sum(len(left[n]) for n in order))
    ots.sanitize(str(target), capture_output=True, check=True)
    reference, candidate = load_font(source), load_font(target)
    for weight in range(100, 801, 10):
        for face in (reference, candidate):
            face.set_variations({"wght": weight})
        check_instance(candidate, reference, reference)
    require(target.stat().st_size < source.stat().st_size or target.read_bytes() == source.read_bytes(),
            f"Packing must shrink {target.name} or preserve an already compact input byte for byte")
    status, = CheckTester("file_size")([str(target)])
    require(status.status.name in ("PASS", "WARN"), f"{target.name} {status.message}")
    result.update(source_bytes=source.stat().st_size, bytes=target.stat().st_size,
                  source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  sha256=hashlib.sha256(target.read_bytes()).hexdigest(), file_size=status.status.name)
    print(f"{target.name}  {result['source_bytes']:,} to {result['bytes']:,} bytes  "
          f"stock file_size {result['file_size']}", flush=True)
    return result


def assemble(entries, desktop, report, reference, target, root, output):
    entries.update(desktop)
    entries["README.txt"] = INTRO.encode() + entries["README.txt"]
    if b"sora-bilingual.css" in entries["README.txt"]:
        entries["sora-bilingual.css"] = (ROOT / "docs/sora-bilingual.css").read_bytes()
    entries["SHA256SUMS"] = checksums(entries)
    bundle = root / PACKAGE
    archive(bundle, entries)
    require(read_bundle(bundle) == {k: v for k, v in entries.items() if k != "SHA256SUMS"},
            "Archive contents changed")
    web = check_web(bundle, target)
    print(f"{len(web['files'])} web downloads passed stock file_size")
    audit = {"reference_sha256": hashlib.sha256(reference.read_bytes()).hexdigest(),
             "desktop": report, "web": web}
    proof = root / "delivery.json"
    proof.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    for path in (bundle, proof):
        path.replace(output / path.name)


def package(reference, output):
    original = read_bundle(reference)
    output.mkdir(parents=True, exist_ok=True)
    require(reference.resolve() != (output / PACKAGE).resolve(), "Keep the reference separate")
    with TemporaryDirectory(dir=output) as folder:
        root = Path(folder)
        source, target = root / "original", root / "fonts"
        for base in (source, target):
            (base / "variable").mkdir(parents=True)
        report, desktop = {}, {}
        for italic in (False, True):
            rel = Path("variable") / (variable_name(italic) + ".ttf")
            member = "fonts/" + rel.as_posix()
            (source / rel).write_bytes(original[member])
            repack(source / rel, target / rel)
            report[member] = verify(source / rel, target / rel, italic)
            desktop[member] = (target / rel).read_bytes()

        # Subset directly from the reference to keep existing web downloads
        # cacheable. Check each generated file against the repacked desktop VF.
        entries = web_files(source, original)
        assemble(entries, desktop, report, reference, target, root, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=Path("dist/Sora-Multilingual-Variable.zip"))
    parser.add_argument("--output", type=Path, default=Path("dist/Sora-Single-Family-Variable"))
    args = parser.parse_args()
    package(args.reference, args.output)
