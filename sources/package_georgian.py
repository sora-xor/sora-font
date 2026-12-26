"""Package a --georgian build and its offline type specimen."""

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import ROOT, check_font, files, require
from check_georgian import GEORGIAN
from metadata import VERSION, variable_name
from package import archive
from specimen import bundle

README = f"""Sora Georgian {VERSION} · ქართული

Open Sora-Georgian.html in a browser to try the fonts offline. This edition
includes modern Georgian, Latin and Cyrillic. Compare ქართული and ᲥᲐᲠᲗᲣᲚᲘ
to see the Mkhedruli letters and their Mtavruli capitals.

For desktop use, install both files in variable/ and select Sora Georgian.
Weights range from Thin (100) to ExtraBold (800) in upright and italic.
For apps that need static fonts, choose individual styles from ttf/ or otf/.
Install one desktop format at a time.

For websites, keep sora-georgian.css, woff2/ and OFL.txt together. Try

<link rel="stylesheet" href="sora-georgian.css">
<p lang="ka" style="font-family: 'Sora Georgian', sans-serif">თბილისი · Tbilisi</p>

Enable tabular figures (tnum) to align the lari sign with digits in prices.
See OFL.txt for credits and license terms.
"""


def stylesheet():
    return "\n".join(f"""@font-face {{
  font-family: "Sora Georgian";
  src: url("woff2/{quote(variable_name(italic))}.woff2") format("woff2");
  font-style: {"italic" if italic else "normal"};
  font-weight: 100 800;
  font-display: swap;
}}
""" for italic in (False, True)).encode()


def package(fonts, output, publish=None):
    entries = {"README.txt": README.encode(), "AUTHORS.txt": (ROOT / "AUTHORS.txt").read_bytes(),
               "sora-georgian.css": stylesheet()}
    with TTFont(fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as reference:
        repertoire = set(reference.getBestCmap())
        credits = reference["name"].getDebugName(0)
        require(GEORGIAN <= repertoire and credits, "Build with --georgian before packaging")

    for rel, italic, weight in files():
        path = fonts / rel
        check_font(path, italic, weight, repertoire)
        with TTFont(path, lazy=True) as font:
            require(font["name"].getBestFamilyName() == "Sora Georgian", f"Wrong family in {rel}")
            require(font["name"].getDebugName(0) == credits, f"Mixed credits in {rel}")
        entries[rel.as_posix()] = path.read_bytes()

    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    entries["OFL.txt"] = (credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]).encode()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as folder:
        stage = Path(folder)
        notice = stage / "OFL.txt"
        notice.write_bytes(entries["OFL.txt"])
        html, _, _ = bundle(fonts, notice, georgian=True)
        require('data-sample="ka"' in html and 'data-lang="ka"' in html
                and "ლურჯი ცა" in html and "data:font/woff2;base64," in html, "Incomplete Georgian tester")
        entries["Sora-Georgian.html"] = html.encode()
        entries["SHA256SUMS"] = "".join(f"{sha256(data).hexdigest()}  {name}\n"
                                        for name, data in sorted(entries.items())).encode()
        path = stage / "Sora-Georgian.zip"
        archive(path, entries)
        with ZipFile(path) as release:
            require(release.namelist() == sorted(entries) and all(release.read(k) == v for k, v in entries.items()),
                    "Invalid Georgian archive")
        path.replace(output / path.name)
    (output / "Sora-Georgian.html").write_bytes(entries["Sora-Georgian.html"])
    if publish:
        for name, data in entries.items():
            dest = publish / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        print(f"Updated {publish}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / ".build/ka/release")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--publish", type=Path, nargs="?", const=ROOT / "output/Sora-Georgian",
                        help="also unpack into output/Sora-Georgian or a specified directory")
    args = parser.parse_args()
    package(args.fonts, args.output, args.publish)
