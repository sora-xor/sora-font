"""Package the Khmer edition and its offline type tester."""

import argparse
import hashlib
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import files, require
from check_khmer import REQUIRED, proof_file
from metadata import VERSION, variable_name
from package import archive
from specimen import DOCS, bundle

ROOT = Path(__file__).resolve().parent.parent
README = f"""Sora {VERSION} · ភាសាខ្មែរ

This edition includes Khmer, Latin and Cyrillic. Open Sora-Khmer.html
in a browser to try it offline without installing fonts.

For desktop use, install both files in fonts/variable or choose static
styles in fonts/ttf or fonts/otf. Install one format at a time to avoid
duplicate Sora entries. The WOFF2 files are for web use.

For Khmer text, keep normal letter spacing. Try 1.7 line spacing for prose.
Enable tabular figures (tnum) for columns of Khmer digits and riel signs.

The Khmer sources and shaping rules are adapted from Noto Sans Khmer 2.004,
designed by Danh Hong and the Monotype Design Team, under the SIL OFL 1.1.
https://github.com/notofonts/khmer/tree/a44f559c7f4bc7e458f1cc3a095d9d03e152b4f0

Built from Sora with sources/build.sh --khmer.
https://github.com/sora-xor/sora-font
"""


def package(fonts, dest, site_fonts=None):
    with TTFont(fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as font:
        repertoire = set(font.getBestCmap())
        credits = font["name"].getDebugName(0)
        require(REQUIRED <= repertoire and font["meta"].data["slng"] == "Latn, Cyrl, Khmr",
                "Build the Khmer edition with --khmer before packaging")
        require("notofonts/khmer" in credits, "Missing Khmer source credit")

    entries = {"README.txt": README.encode(), "Sora-Khmer.png": DOCS / "sora-khmer.png"}
    for rel, _, weight in files():
        path = fonts / rel
        proof_file(path, weight, quick=True)
        with TTFont(path, lazy=True) as font:
            require(repertoire == font.getBestCmap().keys(), f"Mixed repertoire in {rel}")
            require(font["name"].getDebugName(0) == credits, f"Mixed credits in {rel}")
            require(font["name"].getDebugName(5) == "Version " + VERSION, f"Wrong version in {rel}")
        entries["fonts/" + rel.as_posix()] = path

    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    license_text = credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]
    entries["OFL.txt"] = license_text.encode()
    with TemporaryDirectory() as folder:
        notice = Path(folder) / "OFL.txt"
        notice.write_text(license_text, encoding="utf-8")
        tester, _, _ = bundle(fonts, notice, khmer=True)
    require('data-sample="km"' in tester and tester.count('data-lang="km"') == 5
            and "អក្សរខ្មែរ" in tester, "Incomplete Khmer specimen")
    for italic in (False, True):
        name = variable_name(italic) + ".woff2"
        data = entries["fonts/woff2/" + name].read_bytes()
        require("data:font/woff2;base64," + b64encode(data).decode("ascii") in tester,
                f"Missing embedded font {name}")
    dest.mkdir(parents=True, exist_ok=True)
    entries["Sora-Khmer.html"] = tester.encode()
    # Freeze all payloads once so the archive and checksums cover the same bytes.
    payload = {name: item if isinstance(item, bytes) else item.read_bytes()
               for name, item in entries.items()}
    payload["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(payload.items())
    ).encode()
    with TemporaryDirectory(dir=dest) as tmp:
        path = Path(tmp) / "Sora-Khmer.zip"
        archive(path, payload)
        with ZipFile(path) as z:
            require(set(z.namelist()) == set(payload) and
                    all(z.read(name) == data for name, data in payload.items()), "Invalid Khmer archive")
        path.replace(dest / path.name)
    (dest / "Sora-Khmer.html").write_bytes(payload["Sora-Khmer.html"])
    (dest / "Sora-Khmer-SHA256SUMS").write_text("".join(
        f"{hashlib.sha256((dest / name).read_bytes()).hexdigest()}  {name}\n"
        for name in ("Sora-Khmer.zip", "Sora-Khmer.html")
    ), encoding="utf-8")
    if site_fonts is not None:
        site_fonts.mkdir(parents=True, exist_ok=True)
        for italic in (False, True):
            name = variable_name(italic) + ".woff2"
            target = site_fonts / name.replace("Sora", "SoraKhmer", 1)
            target.write_bytes(payload["fonts/woff2/" + name])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / ".build/sora-km")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--site-fonts", type=Path, help="also refresh the Khmer webfonts in this directory")
    args = parser.parse_args()
    package(args.fonts, args.output, args.site_fonts)
