"""Validate and package the compact --arabic and --arabic-thaana editions."""

import argparse
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import ROOT, check_font, files, require
from check_arabic import REQUIRED as ARABIC
from check_thaana import LETTERS, MARKS
from check_urdu import REQUIRED as URDU
from metadata import VERSION, variable_name
from package import archive
from specimen import DOCS, bundle


README = f"""Sora {VERSION} · العربية

This edition includes Arabic, Urdu, Latin and Cyrillic. Open Sora-Arabic.html
in a browser to test the fonts offline. Try لِإِعَادَةِ, لِآثَارِ and جَزِيرَةٌ.

Install the two TTFs in variable/ for adjustable weight and matching italics.
For a static installation, choose your weights from either ttf/ or otf/.
The multilingual and compact Arabic editions share the Sora family name.
Use one edition and one desktop format at a time.

For the web, keep sora-arabic.css, woff2/ and OFL.txt together.

    <link rel="stylesheet" href="sora-arabic.css">
    <p class="sora-arabic" lang="ar" dir="rtl">أَهْلًا وَسَهْلًا</p>

Use normal letter spacing. The stylesheet allows room for stacked vowels.
Choose lang="ur" for Urdu forms and enable tnum for tabular figures.
This family covers modern Arabic. It omits some Qur’anic annotation signs.

See OFL.txt for the license. To check the files after extraction on macOS,
run shasum -a 256 -c SHA256SUMS in the folder containing this README.
"""


def stylesheet():
    faces = []
    for italic in (False, True):
        name = quote(variable_name(italic) + ".woff2")
        faces.append(f"""@font-face {{
  font-family: "Sora Arabic";
  src: url("woff2/{name}") format("woff2");
  font-style: {"italic" if italic else "normal"};
  font-weight: 100 800;
  font-display: swap;
}}""")
    faces.append(""".sora-arabic {
  font-family: "Sora Arabic", sans-serif;
  letter-spacing: normal;
  line-height: 1.9;
}
""")
    return "\n\n".join(faces).encode()


def offline_tester(fonts, notice, thaana=False):
    # Both editions use the same Arabic and Urdu samples and glyph grids.
    html, _, _ = bundle(fonts, notice, urdu=True, thaana=thaana)
    html = html.replace('<html lang="en" data-sample="ur">', '<html lang="en" data-sample="ar">')
    html = html.replace("Sora — Urdu · اردو", "Sora — Arabic · العربية")
    html = html.replace("Urdu, Arabic, Latin", "Arabic, Urdu, Latin")
    html = html.replace('value="Sora" maxlength=', 'lang="ar" value="سماء صافية" maxlength=')
    html = html.replace('id="counter">02 / 12', 'id="counter">' + ("07 / 14" if thaana else "05 / 12"))
    if thaana:
        html = html.replace("Sora — Arabic · العربية", "Sora — Arabic and Thaana · العربية · ދިވެހި")
        html = html.replace("Arabic, Urdu, Latin", "Arabic, Divehi, Urdu, Latin")
        require('data-lang="dv"' in html and 'ދިވެހި ބަސް' in html, "Missing Divehi specimen")
    uri = "data:text/plain;base64," + b64encode(notice.read_bytes()).decode()
    html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                        f'download="OFL.txt" href="{uri}"')
    require(all(s in html for s in ('data-sample="ar"', 'data-lang="ar"', 'data-lang="ur"',
                                   'Sora — Arabic', 'أَهْلًا وَسَهْلًا', 'download="OFL.txt"')),
            "Incomplete Arabic specimen")
    return html.encode()


def package(fonts, dest, thaana=False):
    edition = "Sora-Arabic-Thaana" if thaana else "Sora-Arabic"
    scripts = "Latn, Cyrl, Arab, Thaa" if thaana else "Latn, Cyrl, Arab"
    readme = README
    if thaana:
        readme = (readme.replace("· العربية", "· العربية · ދިވެހި")
                  .replace("Arabic, Urdu, Latin", "Arabic, Divehi, Urdu, Latin")
                  .replace("Sora-Arabic.html", edition + ".html")
                  .replace("Use normal letter spacing.",
                           '    <p class="sora-arabic" lang="dv" dir="rtl">ދިވެހި ބަސް</p>\n\n'
                           'Use normal letter spacing.'))
    notice = ROOT / "documentation/googlefonts/OFL.txt"
    credits = notice.read_text(encoding="utf-8").splitlines()[0]
    with TTFont(fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as font:
        repertoire = set(font.getBestCmap())
    require(ARABIC | set(map(ord, URDU)) <= repertoire, "Missing Arabic or Urdu characters")
    if thaana:
        require({*LETTERS, *MARKS} <= repertoire, "Missing Thaana characters")
    entries = {}
    for rel, italic, weight in files():
        path = fonts / rel
        with TTFont(path, lazy=True) as font:
            require(font["meta"].data["slng"] == scripts
                    and font["name"].getBestFamilyName() == "Sora", f"Expected {edition} in {rel}")
            require(font["name"].getDebugName(0) == credits, f"Incorrect credits in {rel}")
        require(path.stat().st_size <= 1024 ** 2, f"{rel} exceeds the 1 MiB compact font budget")
        check_font(path, italic, weight, repertoire)
        entries[rel.as_posix()] = path.read_bytes()
    tester = offline_tester(fonts, notice, thaana)
    entries.update({"README.txt": readme.encode(), "OFL.txt": notice.read_bytes(),
                    "AUTHORS.txt": (ROOT / "AUTHORS.txt").read_bytes(),
                    edition + ".html": tester, "Sora-Arabic.png": (DOCS / "sora-arabic.png").read_bytes(),
                    "sora-arabic.css": stylesheet()})
    entries["SHA256SUMS"] = "".join(f"{sha256(data).hexdigest()}  {name}\n"
                                    for name, data in sorted(entries.items())).encode()
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest) as temp:
        path = Path(temp) / (edition + ".zip")
        archive(path, entries)
        with ZipFile(path) as z:
            require(sorted(z.namelist()) == sorted(entries) and
                    all(z.read(name) == data for name, data in entries.items()), "Invalid Arabic archive")
        path.replace(dest / path.name)
    (dest / (edition + ".html")).write_bytes(tester)
    print(f"Verified {edition} at {dest} ({len(repertoire)} characters per font)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path)
    parser.add_argument("--thaana", action="store_true", help="package the --arabic-thaana build")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    default = ROOT / "output" / ("Sora-Arabic-Thaana" if args.thaana else "Sora-Arabic")
    package(args.fonts or default, args.output, args.thaana)
