"""Package Sora with cuneiform, independently of the core review artifacts."""

import argparse
from base64 import b64encode
import csv
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.ttLib import TTFont

from check import CUNEIFORM_CODES, files, require
from metadata import VERSION, static_name, variable_name
from package import archive
from specimen import DOCS, bundle

ROOT = Path(__file__).resolve().parent.parent
README = f"""# Sora {VERSION} with cuneiform

This edition includes all 1,638 cuneiform characters in Unicode 18 across
eight weights with matching italics. It also includes Latin and Cyrillic.

Install one format at a time. This edition shares its family name with
the smaller Sora core edition. Remove any earlier Sora installation first.
The two variable TTFs provide the full weight range from 100 to 800.

Read the first eight lines of the Epic of Gilgamesh in [Akkadian and
English](Gilgamesh-Sora.html).
The page works offline and prints on one landscape US Letter page.

Use Unicode signs directly. The font does not convert transliterations.
Scribal traditions differ. See the [historical review](CuneiformReview.md),
[comparison sheet](Sora-Cuneiform-Changes.png) and [sign index](CuneiformIndex.tsv).

Sora is distributed under the [SIL Open Font License 1.1](OFL.txt).
The cuneiform drawings adapt Noto Sans Cuneiform, Noto Sans Old Persian
and Noto Sans Ugaritic. Copyright 2022 The Noto Project Authors.
"""


def review_files():
    docs = ROOT / "documentation"
    index = docs / "CuneiformIndex.tsv"
    with index.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    require(len(rows) == len(CUNEIFORM_CODES) and
            {row["Code point"] for row in rows} == {f"U+{cp:05X}" for cp in CUNEIFORM_CODES},
            "Cuneiform index does not match the font repertoire")
    for row in rows:
        code = row["Code point"]
        require(row["Sign"] == chr(int(code[2:], 16)) and
                row["Unicode chart"].endswith("#" + code[2:].lower()) and
                row["Review"] in {"Retained", "Revised"} and
                bool(row["Drawing change"]) == (row["Review"] == "Revised"),
                f"Check cuneiform index entry for {code}")
    return {path.name: path for path in
            (index, docs / "CuneiformReview.md", docs / "Cuneiform-Unicode-License.txt",
             docs / "Sora-Cuneiform-Changes.png")}


def check_revisions(font, italic, path):
    """Catch older builds with the same cmap but missing the revised strokes."""
    # Interior points in Sora's 1000-unit em, clear of edges at all eight weights.
    # The italic pivots about y=365. The high horizontal in HUNDRED shifts 44 units.
    samples = (
        (0x12195, (590, 365), False),  # KAK, open centre
        (0x12120, (1090, 365), False),  # GUD × KUR, gap beside the angles
        (0x1204A, (330, 270), True),  # BI × A, lower hatching
        (0x1266A, (328, 365), True),  # N22 flat, inset divider
        (0x10392, (282, 370), True),  # SAMKA, central join
        (0x103D5, (390 if italic else 346, 640), True),  # HUNDRED, upper join
    )
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    for code, point, expected in samples:
        pen = PointInsidePen(glyphs, point)
        glyphs[cmap[code]].draw(pen)
        require(pen.getResult() == expected, f"Check revised U+{code:05X} in {path}")


def package(fonts, dest, variable_only=False):
    # A failed preflight or corrupt archive must leave the last good package intact.
    dest.mkdir(parents=True, exist_ok=True)
    require(not variable_only or not (dest / "Sora-Cuneiform.zip").exists(),
            "Use a separate --output for variable-only builds to keep the full release intact")
    with TemporaryDirectory(dir=dest) as directory:
        stage = Path(directory)
        assemble(fonts, stage, variable_only)
        for path in sorted(stage.iterdir(), key=lambda p: p.name.endswith("SHA256SUMS")):
            path.replace(dest / path.name)


def assemble(fonts, dest, variable_only):
    paths = list(files(variable_only))
    variable = fonts / "variable" / (variable_name(False) + ".ttf")
    with TTFont(variable, lazy=True) as font:
        repertoire = set(font.getBestCmap())
        credits = font["name"].getDebugName(0)
    require(CUNEIFORM_CODES <= repertoire, "Build Sora with --cuneiform before packaging")
    require(all("/" + repo in credits for repo in ("cuneiform", "old-persian", "ugaritic")),
            "Missing cuneiform source credits")
    desktop, all_fonts = {}, {}
    for rel, italic, weight in paths:
        path = fonts / rel
        with TTFont(path, lazy=True) as font:
            require(repertoire == font.getBestCmap().keys(), f"Mixed repertoire in {rel}")
            require(set(font["meta"].data["slng"].replace(" ", "").split(",")) ==
                    {"Latn", "Cyrl", "Xsux", "Pcun", "Ugar", "Xpeo"},
                    f"Unexpected script coverage in {rel}. Build the dedicated --cuneiform edition")
            require(font["name"].getDebugName(0) == credits, f"Mixed credits in {rel}")
            require(font["name"].getDebugName(5) == "Version " + VERSION, f"Wrong version in {rel}")
            require(font["name"].getDebugName(6) == static_name(weight or 400, italic) and
                    ("fvar" in font) == (weight is None) and
                    ("CFF " in font) == (path.suffix == ".otf") and
                    font.flavor == ("woff2" if path.suffix == ".woff2" else None),
                    f"Wrong font style or format in {rel}")
            check_revisions(font, italic, rel)
            if "CFF " in font:
                require("The Noto Project Authors" in font["CFF "].cff.topDictIndex[0].Copyright,
                        f"Rebuild {rel} with the current credits")
        if rel.parent.name == "variable":
            desktop[rel.name] = path
        all_fonts["fonts/" + rel.as_posix()] = path

    # Keep the actual font contributors and the complete, unchanged OFL terms.
    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    license_text = credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]
    with TemporaryDirectory() as folder:
        license_path = Path(folder) / "OFL.txt"
        license_path.write_text(license_text, encoding="utf-8")
        tester, _, assets = bundle(fonts, license_path, cuneiform=True)
    require(tester.count("data-ranges=") == 6 and 'data-sample="sux"' in tester,
            "Cuneiform character sets missing in the specimen")
    web = variable_name(False) + ".woff2"
    reader = (DOCS / "gilgamesh.html").read_text(encoding="utf-8")
    for name in ("docs/index.html", "docs/specimen.js", "docs/proof.html", "gilgamesh.html"):
        content = reader if name == "gilgamesh.html" else assets[name].decode("utf-8")
        missing = {ord(c) for c in content if not c.isspace()} - repertoire
        require(not missing, f"Unsupported characters in {name}: " +
                ", ".join(f"U+{cp:04X}" for cp in sorted(missing)))
    asset = "fonts/" + quote(web)
    require(reader.count(asset) == 1, "Missing Gilgamesh webfont reference")
    reader = reader.replace(asset, "data:font/woff2;base64," +
                            b64encode((fonts / "woff2" / web).read_bytes()).decode())
    reader = reader.replace("</body>", '<script type="text/plain" id="license">' +
                            license_text + "</script>\n</body>")
    common = {"OFL.txt": license_text.encode(), "AUTHORS.txt": ROOT / "AUTHORS.txt",
              "Gilgamesh-Sora.html": reader.encode(), **review_files()}
    (dest / "Sora-Cuneiform.html").write_text(tester, encoding="utf-8")
    (dest / "Gilgamesh-Sora.html").write_text(reader, encoding="utf-8")
    packages = {"Sora-Cuneiform-Variable.zip": {**desktop, "README.md": README.encode()}}
    if not variable_only:
        notes = README + """
In this full package the installable variable fonts are in fonts/variable.
Static TrueType and OpenType styles are in fonts/ttf and fonts/otf. For the
web use fonts/woff2. Open docs/index.html to try the type tester offline.
"""
        packages["Sora-Cuneiform.zip"] = {**all_fonts, **assets, "README.md": notes.encode()}
    for name, entries in packages.items():
        path = dest / name
        contents = {**common, **entries}
        archive(path, contents)
        with ZipFile(path) as z:
            require(sorted(z.namelist()) == sorted(contents), f"Wrong file list in {name}")
            for member, source in contents.items():
                expected = source if isinstance(source, bytes) else source.read_bytes()
                require(z.read(member) == expected, f"Mismatch in {name} for {member}")
    names = [*packages, "Sora-Cuneiform.html", "Gilgamesh-Sora.html"]
    with (dest / "Sora-Cuneiform-SHA256SUMS").open("w", encoding="utf-8") as sums:
        for name in sorted(names):
            sums.write(f"{hashlib.sha256((dest / name).read_bytes()).hexdigest()}  {name}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / ".build/cuneiform-release")
    parser.add_argument("--output", type=Path, help="output directory for this release")
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    default = ROOT / (".build/cuneiform-preview" if args.variable_only else "dist")
    package(args.fonts, args.output or default, args.variable_only)
