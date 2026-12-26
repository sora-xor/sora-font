"""Package Sora's --amharic build with a self-contained tester and web CSS."""

import argparse
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import ROOT, check_font, files, require
from check_amharic import REQUIRED
from metadata import VERSION, variable_name
from package import archive
from package_multilingual import checksums, face_rule
from specimen import DOCS, bundle

README = f"""Sora {VERSION} · አማርኛ

Open Sora-Amharic.html in a browser to try Amharic, Latin and Cyrillic
offline. Compare ሰማያዊ ሰማይ and Blue sky across weights and italics.
Try all seven forms of ሀ ሁ ሂ ሃ ሄ ህ ሆ and the numerals ፩ ፪ ፫ ፲ ፻ ፼.

Install both TTFs in variable/ and choose Sora Amharic in your app.
{{static}}Install one desktop format at a time.

For web use, keep sora-amharic.css beside woff2/ and OFL.txt.

    <link rel="stylesheet" href="sora-amharic.css">
    <p lang="am" style="font-family: 'Sora Amharic', sans-serif">ሰላም ዓለም።</p>

The Ethiopic drawings adapt Noto Sans Ethiopic by the Noto Project.
See OFL.txt for the credits and SIL Open Font License 1.1.
https://github.com/notofonts/ethiopic
"""


def package(fonts, output, publish=None, variable_only=False, update_site=False):
    with TTFont(fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as font:
        repertoire = set(font.getBestCmap())
        credits = font["name"].getDebugName(0) or ""
        require(REQUIRED <= repertoire and font["meta"].data["slng"] == "Latn, Cyrl, Ethi",
                "Build the compact edition with --amharic before packaging")
        require("Sora Project Authors" in credits and "notofonts/ethiopic" in credits,
                "Missing Sora or Noto Ethiopic credit")

    static = "For apps with static menus, choose the weights you need in ttf/ or otf/.\n"
    entries = {"README.txt": README.format(static="" if variable_only else static).encode(),
               "AUTHORS.txt": (ROOT / "AUTHORS.txt").read_bytes(),
               "sora-amharic.png": (DOCS / "sora-amharic.png").read_bytes()}
    styles = []
    for rel, italic, weight in files(variable_only):
        path = fonts / rel
        check_font(path, italic, weight, repertoire)
        with TTFont(path, lazy=True) as font:
            require(font["name"].getDebugName(0) == credits, f"Mixed credits in {rel}")
            if rel.suffix == ".woff2":
                ttf = fonts / ("variable" if weight is None else "ttf") / (rel.stem + ".ttf")
                with TTFont(ttf, lazy=True) as desktop:
                    for tag in ("GDEF", "GSUB", "GPOS", "hmtx"):
                        require(font.getTableData(tag) == desktop.getTableData(tag), f"Stale {tag} in {rel}")
        entries[rel.as_posix()] = path.read_bytes()
        if weight is None and rel.suffix == ".woff2":
            styles.append(face_rule(rel.as_posix(), italic, weight).replace('"Sora"', '"Sora Amharic"'))
    entries["sora-amharic.css"] = "\n".join(styles).encode()
    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    entries["OFL.txt"] = (credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]).encode()

    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as folder:
        stage = Path(folder)
        notice = stage / "OFL.txt"
        notice.write_bytes(entries["OFL.txt"])
        tester, _, _ = bundle(fonts, notice, amharic=True)
        require('data-sample="am"' in tester and 'data-lang="am"' in tester and "ሰማያዊ ሰማይ" in tester,
                "Incomplete Amharic specimen")
        for italic in (False, True):
            name = variable_name(italic) + ".woff2"
            data = b64encode(entries["woff2/" + name]).decode("ascii")
            require("data:font/woff2;base64," + data in tester, f"Missing embedded {name}")
        stem = "Sora-Amharic-Variable" if variable_only else "Sora-Amharic"
        html, path = stage / "Sora-Amharic.html", stage / (stem + ".zip")
        entries[html.name] = tester.encode()
        entries["SHA256SUMS"] = checksums(entries)
        html.write_bytes(entries[html.name])
        archive(path, entries)
        with ZipFile(path) as z:
            require(z.namelist() == sorted(entries) and all(z.read(k) == v for k, v in entries.items()),
                    "Invalid Amharic archive")
            if publish:
                z.extractall(publish)
        manifest = stage / (stem + "-SHA256SUMS")
        manifest.write_bytes(checksums({path.name: path.read_bytes(), html.name: entries[html.name]}))
        for artifact in (path, html, manifest):
            artifact.replace(output / artifact.name)
    if update_site:
        (DOCS / "fonts").mkdir(exist_ok=True)
        for italic in (False, True):
            name = variable_name(italic) + ".woff2"
            (DOCS / "fonts" / name.replace("Sora", "SoraAmharic")).write_bytes(entries["woff2/" + name])
    print(f"Packaged {stem}.zip with {sum(1 for _ in files(variable_only))} fonts in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / ".build/am/fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--variable-only", action="store_true", help="package just the four variable files")
    parser.add_argument("--publish", type=Path, nargs="?", const=ROOT / "output/Sora-Amharic",
                        help="also unpack the archive into output/Sora-Amharic or another directory")
    parser.add_argument("--update-site", action="store_true", help="copy the Amharic webfonts to docs/fonts/")
    args = parser.parse_args()
    package(args.fonts, args.output, args.publish, args.variable_only, args.update_site)
