"""Bundle the Sora Divehi fonts with their offline tester and bilingual proof."""

import argparse
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import ROOT, check_font, files, require
from check_thaana import LETTERS, MARKS
from metadata import VERSION, variable_name
from package import archive
from specimen import DOCS, bundle

README = f"""Sora {VERSION} · Divehi · ދިވެހިބަސް

This edition includes Thaana, Latin and Cyrillic with Arabic-Indic figures and punctuation.
Open Sora-Divehi.html in a browser to try the eight weights and their italics offline.

Install both files in variable/ to choose any weight from Thin (100) to ExtraBold (800).
For apps that need fixed weights, install a set from ttf/ or otf/ instead.
This edition uses the same desktop family name as multilingual Sora. Install one
edition and one format at a time. Keep multilingual Sora if you need other scripts.

For websites, keep sora-divehi.css beside woff2/ and load it in the document head.
The stylesheet uses a separate CSS family name, normal tracking and 1.5 line spacing.

<link rel="stylesheet" href="sora-divehi.css">
<p class="sora-divehi" lang="dv" dir="rtl">ދިވެހި ރާއްޖެ</p>

The license and redistribution terms are in OFL.txt.
"""


def stylesheet():
    faces = []
    for italic in (False, True):
        path = quote(variable_name(italic) + ".woff2")
        faces.append(f"""@font-face {{
  font-family: "Sora Divehi";
  src: url("woff2/{path}") format("woff2");
  font-style: {"italic" if italic else "normal"};
  font-weight: 100 800;
  font-display: swap;
}}""")
    faces.append(""".sora-divehi {
  font-family: "Sora Divehi", sans-serif;
  letter-spacing: normal;
  line-height: 1.5;
}
""")
    return "\n\n".join(faces).encode()


def package(fonts, dest):
    with TTFont(fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as font:
        repertoire = set(font.getBestCmap())
        credits = font["name"].getDebugName(0)
        require({*LETTERS, *MARKS} <= repertoire and font["meta"].data["slng"] == "Latn, Cyrl, Thaa",
                "Build the Divehi edition with --thaana before packaging")

    notice = ROOT / "documentation/googlefonts/OFL.txt"
    require(notice.read_text(encoding="utf-8").splitlines()[0] == credits, "License and font credits differ")
    entries = {"README.txt": README.encode(), "Sora-Divehi.png": DOCS / "sora-divehi.png",
               "sora-divehi.css": stylesheet(), "OFL.txt": notice, "AUTHORS.txt": ROOT / "AUTHORS.txt"}
    for rel, italic, weight in files():
        check_font(fonts / rel, italic, weight, repertoire)
        with TTFont(fonts / rel, lazy=True) as font:
            require(font["name"].getDebugName(0) == credits, f"Different credits in {rel}")
            require(font["meta"].data["slng"] == "Latn, Cyrl, Thaa", f"Wrong script list in {rel}")
        entries[rel.as_posix()] = fonts / rel

    tester, _, _ = bundle(fonts, notice, thaana=True)
    require('data-sample="dv"' in tester and 'data-ranges="0780-07B1"' in tester
            and 'lang="dv" value="ދިވެހި ބަސް"' in tester and 'download="OFL.txt"' in tester
            and 'data-ranges="0660-066D 060C 061B 061F"' in tester,
            "Incomplete Divehi specimen")
    dest.mkdir(parents=True, exist_ok=True)
    entries["Sora-Divehi.html"] = tester.encode()
    html = dest / "Sora-Divehi.html"
    html.write_bytes(entries["Sora-Divehi.html"])
    path = dest / "Sora-Divehi.zip"
    archive(path, {"Sora-Divehi/" + name: data for name, data in entries.items()})
    with ZipFile(path) as z:
        require(z.testzip() is None, "Invalid Divehi archive")
    sums = "".join(f"{sha256(file.read_bytes()).hexdigest()}  {file.name}\n" for file in (path, html))
    (dest / "Sora-Divehi-SHA256SUMS").write_text(sums, encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "dist/Sora-Divehi")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    package(args.fonts, args.output)
