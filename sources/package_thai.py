"""Package a --thai build with an offline tester, web stylesheet and OFL."""

import argparse
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import ROOT, check_font, files, require
from check_thai import REQUIRED
from metadata import VERSION, variable_name
from package import archive
from package_multilingual import checksums, face_rule
from specimen import DOCS, bundle

README = f"""Sora {VERSION} · ภาษาไทย

Open Sora-Thai.html to try Thai, Latin and Cyrillic offline.
Compare the marks in น้ำ, ปี่ and ผู้ across weights and italics.

Install both files in variable/ for the full weight range.
For apps that need static weights, choose ttf/ or otf/.
This edition shares the Sora family name with multilingual Sora.
Install one edition and one desktop format at a time.

For web use, keep sora-thai.css beside woff2/ and OFL.txt. Load the
stylesheet and set the language on your Thai text.

    <link rel="stylesheet" href="sora-thai.css">
    <p lang="th" style="font-family: Sora, sans-serif">ท้องฟ้าสีคราม</p>

Use normal letter spacing and allow room for stacked marks.
Enable tabular figures (tnum) to align ๐๑๒๓๔๕๖๗๘๙, 0123456789 and ฿.

The Thai drawings adapt Noto Sans Thai by the Monotype Design Team.
See OFL.txt for credits and the SIL Open Font License 1.1.
https://github.com/notofonts/thai
"""


def package(fonts, dest):
    with TTFont(fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as font:
        repertoire = set(font.getBestCmap())
        credits = font["name"].getDebugName(0) or ""
        require(REQUIRED <= repertoire and font["meta"].data["slng"] == "Latn, Cyrl, Thai",
                "Build the compact Thai edition with --thai before packaging")
        require("Sora Project Authors" in credits and "notofonts/thai" in credits,
                "Missing Sora or Noto Thai credit")

    entries = {"README.txt": README.encode(), "Sora-Thai.png": (DOCS / "sora-thai.png").read_bytes()}
    entries["AUTHORS.txt"] = (ROOT / "AUTHORS.txt").read_bytes()
    styles = []
    for rel, italic, weight in files():
        path = fonts / rel
        check_font(path, italic, weight, repertoire)
        with TTFont(path, lazy=True) as font:
            require(font["name"].getDebugName(0) == credits, f"Mixed credits in {rel}")
        name = rel.as_posix()
        entries[name] = path.read_bytes()
        if weight is None and rel.suffix == ".woff2":
            styles.append(face_rule(name, italic, weight))
    entries["sora-thai.css"] = "\n".join(styles).encode()
    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    entries["OFL.txt"] = (credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]).encode()

    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest) as folder:
        stage = Path(folder)
        notice = stage / "OFL.txt"
        notice.write_bytes(entries["OFL.txt"])
        tester, _, _ = bundle(fonts, notice, thai=True)
        require('data-sample="th"' in tester and 'data-lang="th"' in tester and "ท้องฟ้าสีคราม" in tester,
                "Incomplete Thai specimen")
        for italic in (False, True):
            name = variable_name(italic) + ".woff2"
            data = b64encode(entries["woff2/" + name]).decode("ascii")
            require("data:font/woff2;base64," + data in tester, f"Missing embedded {name}")
        html, path = stage / "Sora-Thai.html", stage / "Sora-Thai.zip"
        entries[html.name] = tester.encode()
        entries["SHA256SUMS"] = checksums(entries)
        html.write_bytes(entries[html.name])
        archive(path, entries)
        with ZipFile(path) as z:
            require(z.namelist() == sorted(entries) and all(z.read(k) == v for k, v in entries.items()),
                    "Invalid Thai archive")
        manifest = stage / "Sora-Thai-SHA256SUMS"
        manifest.write_bytes(checksums({path.name: path.read_bytes(), html.name: entries[html.name]}))
        for output in (path, html, manifest):
            output.replace(dest / output.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / ".build/sora-th")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    package(args.fonts, args.output)
