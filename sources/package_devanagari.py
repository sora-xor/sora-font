"""Package a checked --devanagari build with an offline multilingual tester."""

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import ROOT, files, require
from check_devanagari import REQUIRED
from metadata import VERSION, variable_name
from package import archive
from specimen import bundle

FAMILY = "Sora Devanagari"
README = """Sora Devanagari · देवनागरी
Version {version}

Open Sora-Devanagari.html in a browser to try Hindi, Marathi and Nepali
offline. This edition also includes Sora’s Latin and Cyrillic characters.

Install both TTFs in variable/ and choose Sora Devanagari in your app.
{static}
For the web, keep sora-devanagari.css, woff2/ and OFL.txt together.
Load the stylesheet and set the font family to "Sora Devanagari".
Use normal letter spacing and allow room above and below each line.
Choose the language of the text to enable localized forms. Try comparing
श and ल in Hindi and Marathi, or ५ and ८ in Hindi and Nepali.

Enable tabular figures to align ०१२३४५६७८९, 0123456789 and ₹ in columns.

The Devanagari outlines and layout adapt Noto Sans Devanagari 2.007.
See OFL.txt for the copyright notices and SIL Open Font License 1.1.
"""


def stylesheet():
    return "\n".join(f"""@font-face {{
  font-family: "{FAMILY}";
  src: url("woff2/{quote(variable_name(italic))}.woff2") format("woff2");
  font-style: {"italic" if italic else "normal"};
  font-weight: 100 800;
  font-display: swap;
}}
""" for italic in (False, True)).encode()


def package(fonts, output, publish, variable_only):
    static = "" if variable_only else ("For static menus, install the TTFs or OTFs instead. "
                                       "Choose one format.\n")
    entries = {"sora-devanagari.css": stylesheet(), "AUTHORS.txt": (ROOT / "AUTHORS.txt").read_bytes(),
               "README.txt": README.format(version=VERSION, static=static).encode()}
    with TTFont(fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as regular:
        repertoire = set(regular.getBestCmap())
        credits = regular["name"].getDebugName(0)
        require(REQUIRED <= repertoire and "notofonts/devanagari" in credits, "Incomplete Devanagari build")

    for rel, italic, weight in files(variable_only):
        with TTFont(fonts / rel, lazy=True) as font:
            require(font["name"].getBestFamilyName() == FAMILY, f"Use a --devanagari build for {rel}")
            require(font.getBestCmap().keys() == repertoire, f"Mixed character sets in {rel}")
            require(font["name"].getDebugName(0) == credits, f"Mixed credits in {rel}")
            require(("fvar" in font) == (weight is None) and font["OS/2"].usWeightClass == (weight or 400)
                    and bool(font["head"].macStyle & 2) == italic, f"Wrong weight or style in {rel}")
        entries[rel.as_posix()] = (fonts / rel).read_bytes()

    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    entries["OFL.txt"] = (credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]).encode()
    with TemporaryDirectory() as directory:
        license_path = Path(directory) / "OFL.txt"
        license_path.write_bytes(entries["OFL.txt"])
        html, _, _ = bundle(fonts, license_path, devanagari=True)
        require('data-sample="hi"' in html and "नीला आकाश" in html, "Incomplete Devanagari tester")
        entries["Sora-Devanagari.html"] = html.encode()

    entries["SHA256SUMS"] = "".join(f"{sha256(data).hexdigest()}  {name}\n"
                                   for name, data in sorted(entries.items())).encode()
    output.mkdir(parents=True, exist_ok=True)
    path = output / ("Sora-Devanagari-Variable.zip" if variable_only else "Sora-Devanagari.zip")
    archive(path, entries)
    with ZipFile(path) as z:
        require(z.testzip() is None, f"Invalid archive {path}")
    if publish:
        for name, data in entries.items():
            target = publish / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / ".build/devanagari")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--publish", type=Path, nargs="?", const=ROOT / "output/Sora-Devanagari",
                        help="also unpack the compact edition and its offline specimen")
    args = parser.parse_args()
    package(args.fonts, args.output, args.publish, args.variable_only)
