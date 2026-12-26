"""Package the variable and static Sora Hebrew releases from one --hebrew build."""

import argparse
import hashlib
import re
from pathlib import Path
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import HEBREW, REQUIRED, ROOT, files, require
from metadata import VERSION, static_name
from package import archive
from specimen import DOCS, bundle

README = """Sora {version} · עברית

This edition includes Hebrew, Latin and Cyrillic.
All editions share the Sora family name. Install one edition and one
desktop format at a time to avoid duplicate styles in font menus.

{instructions}

Enter Hebrew in reading order. Type the final forms ך ם ן ף ץ where
appropriate and put combining marks after their base letters. Try
שָׁלוֹם עוֹלָם or מֶלֶךְ. Set the paragraph direction to right-to-left.
On the web, try this example.

<p lang="he" dir="rtl">מחיר הספר הוא <bdi dir="ltr">125.00 ₪</bdi>.</p>

For columns of prices, enable tabular figures (tnum) to give ₪ the
same width as a digit. For dense niqqud on small screens, try Regular
or SemiBold at 20–24 px. For biblical editions, proof your marked text
in the target application with a specialist. See OFL.txt for the license.
"""

VARIABLE = """Install both TTFs in variable/ to choose weights from Thin (100) to
ExtraBold (800). For websites, use the two files in woff2/ with the CSS
weight range 100 800. Open Sora-Hebrew.html to try the fonts offline."""

STATIC = """Choose the upright and italic styles you need from ttf/ or otf/.
Each format includes eight weights. For websites, use the matching
files in woff2/."""


def hebrew_tester(fonts, license_file):
    html, _, _ = bundle(fonts, license_file)
    # Reuse the website's two right-to-left sets, including its newest points.
    page = (DOCS / "index.html").read_text(encoding="utf-8")
    grid = "\n".join(line for line in page.splitlines() if "<option" in line and 'data-lang="he"' in line)
    codes = set()
    for ranges in re.findall(r'data-ranges="([^"]+)"', grid):
        for span in ranges.split():
            ends = [int(value, 16) for value in span.split("-")]
            codes.update(range(ends[0], ends[-1] + 1))
    require(grid.count('data-dir="rtl"') == 2 and codes == HEBREW, "Incomplete Hebrew glyph browser")
    html = html.replace("          </select>", grid + "\n          </select>", 1)
    html = html.replace('<html lang="en">', '<html lang="en" data-sample="he">')
    html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Hebrew, Latin and Cyrillic")
    html = html.replace("Sora — Interactive type specimen", "Sora — Hebrew")
    # The repository link points to credits for the much larger multilingual build.
    license_url = quote(license_file.read_text(encoding="utf-8"))
    html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                        f'download="OFL.txt" href="data:text/plain;charset=utf-8,{license_url}"')
    # Keep the first sample in Hebrew so Reset also returns to it.
    html = html.replace("const samples = [", """const samples = [
  ["שָׁמַיִם", "he", "rtl"],
  ["שמיים מלאי כוכבים", "he", "rtl"],
  ["שָׁלוֹם עוֹלָם", "he", "rtl"],""")
    html = html.replace("01 / 07", "01 / 10").replace('value="Sora"', 'value="שָׁמַיִם" lang="he"')
    html = html.replace('let lang = "und";', r'let lang = /[\u0590-\u05ff]/.test(text.value) ? "he" : "und";')
    html = html.replace(r'"₺12,108.00\n₴44,996.73\n₸80,377.11"',
                        r'"12,108.00 ₪\n44,996.73 ₪\n80,377.11 ₪", "he"')
    require('data-sample="he"' in html and grid in html and '["שָׁמַיִם", "he", "rtl"]' in html
            and '? "he" : "und"' in html and "12,108.00 ₪" in html and 'download="OFL.txt"' in html,
            "Incomplete Hebrew specimen")
    return html.encode()


def package(fonts, dest):
    # The Hebrew drawings are original to Sora, like the core review fonts.
    license_file = ROOT / "documentation/googlefonts/OFL.txt"
    credits = license_file.read_text(encoding="utf-8").split("\n\n", 1)[0]
    common = {"OFL.txt": license_file, "AUTHORS.txt": ROOT / "AUTHORS.txt",
              "Sora-Hebrew.png": DOCS / "sora-hebrew.png"}
    variable = {**common, "README.txt": README.format(version=VERSION, instructions=VARIABLE).encode()}
    static = {**common, "README.txt": README.format(version=VERSION, instructions=STATIC).encode()}
    repertoire = None
    for rel, italic, weight in files():
        path = fonts / rel
        with TTFont(path, lazy=True) as font:
            cmap = font.getBestCmap().keys()
            if repertoire is None:
                repertoire = set(cmap)
                require((HEBREW | REQUIRED) <= repertoire, "Build Sora with --hebrew before packaging")
            require(cmap == repertoire, f"Mixed character coverage in {rel}")
            require(font["meta"].data["slng"] == "Latn, Cyrl, Hebr", f"Expected --hebrew build in {rel}")
            names = font["name"]
            require(names.getDebugName(0) == credits, f"Wrong credits in {rel}")
            require(names.getDebugName(5) == "Version " + VERSION, f"Wrong version in {rel}")
            require(names.getDebugName(6) == static_name(weight or 400, italic)
                    and ("fvar" in font) == (weight is None), f"Wrong style in {rel}")
            require(("CFF " in font) == (rel.suffix == ".otf")
                    and font.flavor == ("woff2" if rel.suffix == ".woff2" else None), f"Wrong format in {rel}")
        entries = variable if weight is None else static
        entries[rel.as_posix()] = path

    tester = "Sora-Hebrew.html"
    variable[tester] = hebrew_tester(fonts, license_file)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / tester).write_bytes(variable[tester])
    packages = {"Sora-Hebrew.zip": variable, "Sora-Hebrew-Static.zip": static}
    for name, entries in packages.items():
        path = dest / name
        archive(path, entries)
        with ZipFile(path) as z:
            require(z.namelist() == sorted(entries) and z.testzip() is None, f"Invalid archive {name}")
    with (dest / "Sora-Hebrew-SHA256SUMS").open("w", encoding="utf-8") as sums:
        for name in sorted([*packages, tester]):
            sums.write(f"{hashlib.sha256((dest / name).read_bytes()).hexdigest()}  {name}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / ".build/hebrew-release",
                        help="Directory produced by sources/build.sh --hebrew (all formats)")
    parser.add_argument("--output", type=Path, default=ROOT / "dist",
                        help="Destination for ZIPs, tester and checksums")
    args = parser.parse_args()
    package(args.fonts, args.output)
