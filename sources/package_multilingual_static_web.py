"""Build complete static CFF webfonts and verify their desktop origins."""

import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
from fontbakery.codetesting import CheckTester
from fontbakery.status import PASS
from fontTools.ttLib import TTFont

from check import ROOT, files, require
from check_webfonts import normalize_head
from package import archive
from package_multilingual import check_face, checksums, face_rule

NAME = "Sora-Multilingual-Static-Web"
README = """Sora · complete static webfonts

Each of the 16 files contains the entire 4,349-character repertoire.
Use this kit for text in multiple scripts or pages combining isolated
marks and joiners. Each style uses its own file. The CSS offers eight
weights from 100 through 800 in upright and italic.

Keep fonts/ and OFL.txt next to sora.css. In your document head, include

    <link rel="stylesheet" href="sora.css">
    <style>body { font-family: "Sora", sans-serif; }</style>

Use the appropriate lang and dir attributes in the document. Use vertical-lr
for traditional Mongolian and Manchu. Enable tabular figures with
font-variant-numeric: tabular-nums on a column of monetary values.

Load one Sora stylesheet at a time. The browser requests only the styles
used on the page. Specimen.html deliberately uses all 16 styles. For a
continuous weight slider, use the separate variable kit.

See OFL.txt for the credits and license. SHA256SUMS covers the contents.
"""


def check_pair(desktop, web, size_test):
    """Every original sfnt table must survive WOFF2 compression."""
    with TTFont(desktop, lazy=True) as otf, TTFont(web, lazy=True) as woff:
        require(otf.flavor is None and woff.flavor == "woff2" and "CFF " in woff,
                f"Expected CFF-based WOFF2 for {web}")
        require(set(otf.reader.keys()) == set(woff.reader.keys()), f"Tables differ for {web}")
        for tag in otf.reader.keys():
            a, b = otf.reader[tag], woff.reader[tag]
            if tag == "head":
                a, b = normalize_head(a), normalize_head(b)
            require(a == b, f"{tag} in {web.name} differs from {desktop.name}")
        count = woff["maxp"].numGlyphs
    ots.sanitize(str(web), check=True, capture_output=True)
    result, = size_test([str(web)])
    require(result.status == PASS, f"{web.name} {result.status.name} {result.message}")
    return {
        "file": web.name, "bytes": web.stat().st_size, "glyphs": count,
        "file_size": result.status.name, "ots": "PASS",
        "source_sha256": hashlib.sha256(desktop.read_bytes()).hexdigest(),
        "sha256": hashlib.sha256(web.read_bytes()).hexdigest(),
    }


def package(fonts, output, reuse=None):
    size_test = CheckTester("file_size")
    rows, css, entries = [], [], {}
    codes = None
    credits = None
    output.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp)
        for rel, italic, weight in files():
            if rel.suffix != ".otf":
                continue
            source = fonts / rel
            target = stage / rel.with_suffix(".woff2").name
            with TTFont(source, lazy=True, recalcTimestamp=False) as font:
                check_face(font, rel, italic, weight)
                current = set(font.getBestCmap())
                credit = font["name"].getDebugName(0)
                if codes is None:
                    codes, credits = current, credit
                require(current == codes and len(current) == 4349, f"Coverage changed in {source}")
                require(credit == credits and "notofonts/" in credit, f"Credits changed in {source}")
                if reuse:
                    target.write_bytes((reuse / target.name).read_bytes())
                else:
                    font.flavor = "woff2"
                    font.save(target)
            row = check_pair(source, target, size_test)
            rows.append(row)
            name = "fonts/" + target.name
            css.append(face_rule(name, italic, weight))
            entries[name] = target.read_bytes()
            print(f"{name}  {row['bytes']:,} bytes  PASS", flush=True)
        require(len(rows) == len(entries) == 16, "Expected all 16 static fonts")
        entries["sora.css"] = "\n".join(css).encode()
        entries["Specimen.html"] = (ROOT / "sources/multilingual-specimen.html").read_bytes()
        entries["README.txt"] = README.encode()
        terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
        entries["OFL.txt"] = (credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]).encode()
        for filename in ("AUTHORS.txt", "CONTRIBUTORS.txt", "FONTLOG.txt"):
            entries[filename] = (ROOT / filename).read_bytes()
        entries["SHA256SUMS"] = checksums(entries)
        zip_path = stage / (NAME + ".zip")
        archive(zip_path, entries)
        report = {"fontbakery": version("fontbakery"), "codepoints": len(codes), "files": rows,
                  "archive": zip_path.name, "sha256": hashlib.sha256(zip_path.read_bytes()).hexdigest()}
        report_path = stage / (NAME + ".json")
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        for path in (zip_path, report_path):
            path.replace(output / path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--reuse", type=Path, help="Verify already encoded files in this folder against the CFFs")
    args = parser.parse_args()
    package(args.fonts, args.output, args.reuse)
