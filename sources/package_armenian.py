"""Package the --armenian family with its offline tester and web stylesheet."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import ARMENIAN, ROOT, check_font, files, require
from metadata import variable_name
from package import archive
from package_multilingual import checksums
from specimen import bundle


def stylesheet():
    return "\n".join(f"""@font-face {{
  font-family: "Sora Armenian";
  src: url("woff2/{quote(variable_name(italic))}.woff2") format("woff2");
  font-style: {"italic" if italic else "normal"};
  font-weight: 100 800;
  font-display: swap;
}}
""" for italic in (False, True)).encode()


def package(fonts, output, dist):
    # The compact edition contains only original Sora outlines.
    notice = ROOT / "documentation/googlefonts/OFL.txt"
    credits = notice.read_text(encoding="utf-8").splitlines()[0]
    entries = {"OFL.txt": notice.read_bytes(), "sora-armenian.css": stylesheet()}
    repertoire = None
    for rel, italic, weight in files():
        path = fonts / rel
        with TTFont(path, lazy=True) as font:
            if repertoire is None:
                repertoire = set(font.getBestCmap())
                require(ARMENIAN <= repertoire, "Build with --armenian before packaging")
            require(font["name"].getBestFamilyName() == "Sora Armenian"
                    and font["meta"].data["slng"] == "Latn, Cyrl, Armn", f"Wrong edition in {rel}")
            require(font["name"].getDebugName(0) == credits, f"License and credits differ in {rel}")
        check_font(path, italic, weight, repertoire)
        entries[rel.as_posix()] = path.read_bytes()

    html, _, _ = bundle(fonts, notice, armenian=True)
    require('data-sample="hy"' in html and 'data-lang="hy"' in html and "Երևան · Yerevan" in html
            and "data:font/woff2;base64," in html, "Incomplete Armenian tester")
    entries["Sora-Armenian.html"] = html.encode()
    entries["SHA256SUMS"] = checksums(entries)
    dist.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dist) as folder:
        path = Path(folder) / "Sora-Armenian.zip"
        archive(path, entries)
        with ZipFile(path) as release:
            require(release.namelist() == sorted(entries) and all(release.read(k) == v for k, v in entries.items()),
                    "Invalid Armenian archive")
            release.extractall(output)
        path.replace(dist / path.name)
    print(f"Updated {output} and {dist / 'Sora-Armenian.zip'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / ".build/hy/compact")
    parser.add_argument("--output", type=Path, default=ROOT / "output/Sora-Armenian")
    parser.add_argument("--dist", type=Path, default=ROOT / "dist", help="directory for Sora-Armenian.zip")
    args = parser.parse_args()
    package(args.fonts, args.output, args.dist)
