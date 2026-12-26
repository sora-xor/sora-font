"""Package a --bengali build with the bilingual specimen and web stylesheet."""

import argparse
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import ROOT, check_font, files, require
from check_bengali import REQUIRED
from metadata import VERSION, variable_name
from package import archive
from package_multilingual import checksums
from specimen import DOCS, bundle

# The compact family predates Sora's built-in Bengali weight adjustment.
COMPACT_WEIGHTS = """
/* In Sora Bengali, pair English 400 with Bengali 360 and keep the
   endpoints of the weight axis unchanged. */
.sora-bilingual:lang(en),
.sora-bilingual [lang]:lang(en) {
  font-weight: var(--sora-weight, 400);
}
.sora-bilingual:lang(bn),
.sora-bilingual [lang]:lang(bn) {
  font-weight: max(
    calc(100 + (var(--sora-weight, 400) - 100) * 13 / 15),
    calc(var(--sora-weight, 400) * 1.1 - 80)
  );
}
"""

README = f"""Sora Bengali {VERSION} · বাংলা

Open Sora-Bengali.html to try Bengali, Latin and Cyrillic offline.
Read the short story in Reading.html to compare text from 12 to 48 px.
Choose Mixed text for Bengali and English together. Turn on Same sentence
to compare a single line at all eight sizes.
Compare the conjuncts in শিক্ষা and বন্ধু, or try কো and কৌ to see
vowels on both sides of a consonant.

Install both files in variable/ and select Sora Bengali in your app.
{{static}}
For the web, keep sora-bengali.css, woff2/ and OFL.txt together.

    <link rel="stylesheet" href="sora-bengali.css">
    <p lang="bn" style="font-family: 'Sora Bengali', sans-serif">নীল আকাশ</p>

For mixed paragraphs, load sora-bilingual.css after sora-bengali.css.
This optional style pairs English 400 with Bengali 360 by default.

    <p class="sora-bilingual" lang="en">Read <span lang="bn">বাংলা </span>today.</p>

Use Unicode text and normal letter spacing. Try a line height of 1.7
for paragraphs. Tabular figures (tnum) align ০১২৩৪৫৬৭৮৯ and ৳ with
English digits in columns of amounts.

The Bengali outlines and shaping rules adapt Noto Sans Bengali by the
Noto Project Authors. See OFL.txt for credits and the SIL Open Font
License 1.1.
https://github.com/notofonts/bengali
"""


def specimen(fonts, notice, entries):
    html, _, _ = bundle(fonts, notice, bengali=True)
    start = '<div class="downloads">'
    require(start in html and 'data-sample="bn"' in html and 'data-lang="bn"' in html
            and "নীল আকাশ" in html and "Sora বাংলা" in html, "Incomplete Bengali specimen")
    links = []
    for italic in (False, True):
        name = variable_name(italic) + ".ttf"
        data = b64encode(entries["variable/" + name]).decode("ascii")
        label = "Sora Bengali Italic" if italic else "Sora Bengali"
        links.append(f'<a download="{name}" href="data:font/ttf;base64,{data}">{label} '
                     '<span>TTF</span><svg aria-hidden="true"><use href="#download-arrow"/></svg></a>')
    return html.replace(start, start + "\n" + "\n".join(links), 1).encode()


def package(fonts, output, publish=None, variable_only=False):
    with TTFont(fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as font:
        repertoire = set(font.getBestCmap())
        require(REQUIRED <= repertoire and font["meta"].data["slng"] == "Latn, Cyrl, Beng"
                and font["name"].getBestFamilyName() == "Sora Bengali", "Build with --bengali before packaging")
        credits = font["name"].getDebugName(0) or ""
        notices = " ".join(line for line in credits.splitlines() if "notofonts/bengali" in line)
        require("Sora Project Authors" in credits and "2022" in notices and "2025" in notices,
                "Missing Sora or Noto Bengali credit")

    static = ("For apps that need static weights, install styles from ttf/ or otf/\n"
              "instead. Choose one desktop format at a time.\n")
    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    entries = {"README.txt": README.format(static="" if variable_only else static).encode(),
               "OFL.txt": (credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]).encode(),
               "AUTHORS.txt": (ROOT / "AUTHORS.txt").read_bytes(),
               "sora-bengali.png": (DOCS / "sora-bengali.png").read_bytes()}
    styles = []
    for rel, italic, weight in files(variable_only):
        path = fonts / rel
        check_font(path, italic, weight, repertoire)
        with TTFont(path, lazy=True) as font:
            require(font["name"].getDebugName(0) == credits, f"Mixed credits in {rel}")
            if rel.suffix == ".woff2":
                ttf = fonts / ("variable" if weight is None else "ttf") / (rel.stem + ".ttf")
                with TTFont(ttf, lazy=True) as desktop:
                    for tag in ("GDEF", "GSUB", "GPOS", "hhea", "OS/2"):
                        require(font.getTableData(tag) == desktop.getTableData(tag), f"Stale {tag} in {rel}")
        entries[rel.as_posix()] = path.read_bytes()
        if weight is None and rel.suffix == ".woff2":
            styles.append(f"""@font-face {{
  font-family: "Sora Bengali";
  src: url("{quote(rel.as_posix())}") format("woff2");
  font-style: {"italic" if italic else "normal"};
  font-weight: 100 800;
  font-display: swap;
}}
""")
    entries["sora-bengali.css"] = "\n".join(styles).encode()
    bilingual = (DOCS / "sora-bilingual.css").read_text(encoding="utf-8")
    entries["sora-bilingual.css"] = (bilingual.replace('"Sora"', '"Sora Bengali"') + COMPACT_WEIGHTS).encode()
    proof = (DOCS / "bengali.html").read_text(encoding="utf-8")
    # The public proof uses the main multilingual family. Point its offline
    # copy at this kit's compact fonts and show the installed family name.
    proof = proof.replace('"Sora"', '"Sora Bengali"').replace(">Sora couldn’t", ">Sora Bengali couldn’t")
    proof = proof.replace("<span>Sora</span>", "<span>Sora Bengali</span>")
    for italic in (False, True):
        name = variable_name(italic) + ".woff2"
        source = "fonts/" + quote(name)
        require(source in proof, f"Missing {source} in Bengali reading proof")
        proof = proof.replace(source, "woff2/" + quote(name))
    proof = proof.replace("index.html?lang=bn", "Sora-Bengali.html").replace("index.html", "Sora-Bengali.html")
    entries["Reading.html"] = proof.replace("the fonts folder", "the woff2 folder").encode()
    entries["sora.svg"] = (DOCS / "sora.svg").read_bytes()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as folder:
        stage = Path(folder)
        notice = stage / "OFL.txt"
        notice.write_bytes(entries["OFL.txt"])
        html = stage / "Sora-Bengali.html"
        entries[html.name] = specimen(fonts, notice, entries)
        html.write_bytes(entries[html.name])
        entries["SHA256SUMS"] = checksums(entries)
        path = stage / ("Sora-Bengali-Variable.zip" if variable_only else "Sora-Bengali.zip")
        archive(path, entries)
        with ZipFile(path) as z:
            require(z.namelist() == sorted(entries) and all(z.read(k) == v for k, v in entries.items()),
                    "Invalid Bengali archive")
        path.replace(output / path.name)
        html.replace(output / html.name)
    if publish:
        for name, data in entries.items():
            target = publish / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        # The download list also offers this smaller pair of webfonts.
        web = DOCS / "fonts"
        web.mkdir(parents=True, exist_ok=True)
        for italic in (False, True):
            name = variable_name(italic) + ".woff2"
            (web / name.replace("Sora", "SoraBengali", 1)).write_bytes(entries["woff2/" + name])
        print(f"Updated {publish} and Bengali webfonts in {web}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / ".build/bengali")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--variable-only", action="store_true", help="package just the four variable files")
    parser.add_argument("--publish", type=Path, nargs="?", const=ROOT / "output/Sora-Bengali",
                        help="update docs/fonts and unpack into output/Sora-Bengali or a specified directory")
    args = parser.parse_args()
    package(args.fonts, args.output, args.publish, args.variable_only)
