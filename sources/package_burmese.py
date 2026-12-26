"""Package a checked --burmese build with its offline specimen and OFL notices."""

import argparse
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import files, require
from check_burmese import MYANMAR
from metadata import VERSION, variable_name
from package import ROOT, archive
from specimen import DOCS, bundle

README = f"""Sora · မြန်မာစာ
Version {VERSION} release candidate

This edition includes Burmese, Latin and Cyrillic. Open Sora-Burmese.html
in a browser to try the font offline and explore letters and vowel signs.

Install the two TTF files in variable/ and select Sora Burmese in your app.
{{static}}
For websites, deploy sora-burmese.css, woff2/ and OFL.txt together. Load the
stylesheet and apply font-family: "Sora Burmese", sans-serif to your text.

Use Unicode Burmese with normal letter spacing. For paragraphs, try a
line height of 1.7 to leave room for marks and stacks. In tightly cropped
labels, try 0.125 em plus 1 px of padding on both sides for overhanging signs.
Tabular figures (tnum) align ၀၁၂၃၄၅၆၇၈၉ with 0123456789.

Try မင်္ဂလာပါ, မြန်မာစာ, ကျောင်း and ကမ္ဘာ to compare the height and
spacing of vowels, the kinzi and subjoined consonants.

Sora’s Myanmar outlines and OpenType rules adapt Noto Sans Myanmar 2.107
by the Monotype Design Team for the Noto Project. The font is released
under the SIL Open Font License 1.1. See OFL.txt for credits and terms.
"""


def stylesheet():
    return "\n".join(f"""@font-face {{
  font-family: "Sora Burmese";
  src: url("woff2/{variable_name(italic)}.woff2") format("woff2");
  font-style: {"italic" if italic else "normal"};
  font-weight: 100 800;
  font-display: swap;
}}
""" for italic in (False, True)).encode()


def specimen(fonts, license_file):
    html, _, _ = bundle(fonts, license_file, burmese=True)
    # Include installable files alongside the webfonts in the standalone proof.
    links = []
    for italic in (False, True):
        name = variable_name(italic) + ".ttf"
        data = b64encode((fonts / "variable" / name).read_bytes()).decode("ascii")
        label = "Sora Burmese Italic" if italic else "Sora Burmese"
        links.append(f'<a download="{name}" href="data:font/ttf;base64,{data}">{label} '
                     '<span>TTF</span><svg aria-hidden="true"><use href="#download-arrow"/></svg></a>')
    start = '<div class="downloads">'
    require(start in html and 'data-sample="my"' in html and 'data-lang="my"' in html
            and "မင်္ဂလာပါ" in html and "၁၂,၁၀၈" in html, "Incomplete Burmese specimen")
    return html.replace(start, start + "\n" + "\n".join(links), 1).encode("utf-8")


def package(fonts, output, publish=None, variable_only=False, site_fonts=None):
    with TTFont(fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as font:
        repertoire = set(font.getBestCmap())
        require(MYANMAR <= repertoire and font["meta"].data["slng"] == "Latn, Cyrl, Mymr",
                "Build the Burmese edition with --burmese before packaging")
        credits = font["name"].getDebugName(0) or ""
        require("Sora Project Authors" in credits and "notofonts/myanmar" in credits,
                "Missing Sora or Noto Myanmar credit")

    static = ("For apps with static menus, choose either ttf/ or otf/ instead.\n"
              "Install only one desktop format at a time.")
    entries = {"README.txt": README.format(static="" if variable_only else static).encode(),
               "AUTHORS.txt": ROOT / "AUTHORS.txt", "sora-burmese.css": stylesheet(),
               "sora-burmese.png": DOCS / "sora-burmese.png"}
    for rel, italic, weight in files(variable_only):
        path = fonts / rel
        with TTFont(path, lazy=True) as font:
            require(font["name"].getBestFamilyName() == "Sora Burmese", f"Wrong family in {rel}")
            require(font.getBestCmap().keys() == repertoire, f"Mixed character coverage in {rel}")
            require(font["name"].getDebugName(0) == credits, f"Mixed credits in {rel}")
            require(font["name"].getDebugName(5) == "Version " + VERSION, f"Wrong version in {rel}")
            require(("fvar" in font) == (weight is None), f"Wrong font format in {rel}")
            require(font["OS/2"].usWeightClass == (weight or 400), f"Wrong weight in {rel}")
            require(bool(font["head"].macStyle & 2) == italic, f"Wrong style in {rel}")
            if rel.suffix == ".woff2":
                ttf = fonts / ("variable" if weight is None else "ttf") / (rel.stem + ".ttf")
                with TTFont(ttf, lazy=True) as desktop:
                    for tag in ("GDEF", "GSUB", "GPOS", "hhea", "OS/2"):
                        require(font.getTableData(tag) == desktop.getTableData(tag), f"Stale {tag} in {rel}")
        entries[rel.as_posix()] = path

    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    notice = credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]
    entries["OFL.txt"] = notice.encode("utf-8")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as folder:
        license_file = Path(folder) / "OFL.txt"
        license_file.write_bytes(entries["OFL.txt"])
        entries["Sora-Burmese.html"] = specimen(fonts, license_file)

    entries = {name: data if isinstance(data, bytes) else data.read_bytes() for name, data in entries.items()}
    entries["SHA256SUMS"] = "".join(f"{sha256(data).hexdigest()}  {name}\n"
                                   for name, data in sorted(entries.items())).encode()
    path = output / ("Sora-Burmese-Variable.zip" if variable_only else "Sora-Burmese.zip")
    archive(path, entries)
    with ZipFile(path) as package_file:
        require(package_file.testzip() is None, "Invalid Burmese archive")
        (output / "Sora-Burmese.html").write_bytes(entries["Sora-Burmese.html"])
        if publish:
            for name in entries:
                target = publish / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(package_file.read(name))
            print(f"Updated {publish}")
        if site_fonts:
            site_fonts.mkdir(parents=True, exist_ok=True)
            for italic in (False, True):
                name = variable_name(italic) + ".woff2"
                target = site_fonts / name.replace("Sora", "SoraBurmese", 1)
                target.write_bytes(package_file.read("woff2/" + name))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / ".build/burmese")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--variable-only", action="store_true", help="package just the four variable files")
    parser.add_argument("--site-fonts", type=Path, help="also refresh the dedicated Burmese webfonts here")
    parser.add_argument("--publish", type=Path, nargs="?", const=ROOT / "output/Sora-Burmese",
                        help="also unpack into output/Sora-Burmese or a specified directory")
    args = parser.parse_args()
    package(args.fonts, args.output, args.publish, args.variable_only, args.site_fonts)
