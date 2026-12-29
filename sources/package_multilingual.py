"""Package the default multilingual Sora build after running sources/check.py."""

import argparse
import hashlib
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import (AMHARIC, ARMENIAN, BENGALI, CUNEIFORM_CODES, DEVANAGARI, GEORGIAN,
                   HEBREW, REQUIRED, ROOT, THAI, files, require)
from check_arabic import REQUIRED as ARABIC
from check_burmese import MYANMAR
from check_cyrillic import REQUIRED as CYRILLIC, check_file as check_cyrillic
from check_dzongkha import DZONGKHA
from check_khmer import REQUIRED as KHMER, proof_file as proof_khmer
from check_manchu import LETTERS as MANCHU
from check_mongolian import MONGOLIAN
from check_multilingual_spacing import check_file as proof_spacing
from check_thaana import LETTERS as THAANA_LETTERS, MARKS as THAANA_MARKS
from check_tibetan import REQUIRED as TIBETAN
from check_urdu import REQUIRED as URDU
from extensions.main_layout import has_language_sets
from metadata import MULTILINGUAL_VERSION, MULTILINGUAL_VERSIONS, VENDOR_ID, multilingual_version, static_name, style
from multilingual_web import web_files
from package import archive

SCRIPTS = set("Latn Cyrl Armn Geor Hebr Arab Thaa Ethi Beng Deva Mymr Khmr Thai Mong Tibt Xsux Pcun Ugar Xpeo".split())
REPERTOIRE = (REQUIRED | CUNEIFORM_CODES | HEBREW | ARABIC | MYANMAR | KHMER | MONGOLIAN
              | ARMENIAN | GEORGIAN | AMHARIC | BENGALI | DEVANAGARI | THAI
              | TIBETAN | set(THAANA_LETTERS) | set(THAANA_MARKS) | set(map(ord, URDU))
              | CYRILLIC | set(map(ord, DZONGKHA + MANCHU))
              | {0x0300, 0x0301, 0x0302, 0x0306, 0x0308, 0x0326})

README = """Sora {version} · Multilingual family

Extract the ZIP and open Specimen.html to preview both styles offline.

Desktop
Install both TTFs in fonts/variable/ for upright and italic styles from
Thin (100) through ExtraBold (800). Regular is 400 and Bold is 700.
{desktop}Use one Sora edition and one desktop format at a time to avoid duplicates.

Web
Copy sora.css, OFL.txt and the two variable files in fonts/woff2/ to your
site. Keep the folder structure intact. Include the stylesheet in the
page head and apply the family in your own CSS.

    <link rel="stylesheet" href="sora.css">
    <style>body {{ font-family: "Sora", sans-serif; }}</style>
{web}
Typesetting
Sora covers Latin, Cyrillic, Armenian, Georgian, Hebrew, Arabic, Thaana,
Ethiopic, Bengali, Devanagari, Myanmar, Khmer, Thai, Mongolian, Tibetan
and cuneiform, including Ugaritic and Old Persian.
Sora JP, KR, SC, TC, TC Ext and Egyptian are available separately.

To add a Cyrillic stress mark, type the combining acute accent (U+0301)
after the vowel. Try Ки́їв, Украї́на or молоко́ in both styles.
Use the text language to select localized forms, including Urdu (ur),
Dzongkha (dz) and Manchu (mnc). For right-to-left text set the direction,
for example <p lang="ur" dir="rtl">نیلا آسمان</p>.
For traditional Mongolian and Manchu, use vertical-lr writing mode.
Enable tabular figures (tnum) to align digits and currency symbols.
Bengali word and punctuation spacing is automatic. Use normal letter
spacing so the headline stays joined, for example <p lang="bn">তুমি কি আসবে?</p>.

Sora balances Bengali and English at the same font weight, including
in desktop apps. Use 400 for both scripts in regular text. Remove any
earlier weight override for Bengali. For language-specific punctuation
on the web, you can also load sora-bilingual.css after sora.css.

    <p class="sora-bilingual" lang="en">Read <span lang="bn">বাংলা </span>today.</p>

{language_forms}See OFL.txt for credits and the SIL Open Font License 1.1. To verify
the extracted files on macOS, run shasum -a 256 -c SHA256SUMS from
the directory containing this README. On Linux use sha256sum -c SHA256SUMS.
"""

LANGUAGE_FORMS = """Language forms on Windows
If Windows uses the default Latin forms for Crimean Tatar (crh) or
legacy Moldavian (mo), select the affected text and choose the matching
OpenType stylistic set in your program's typography controls.

  Set 2 (ss02) · Crimean Tatar dotted i
  Keeps the dot on i in words such as film and affix. Ş and ş keep
  their cedillas.

  Set 3 (ss03) · Romanian comma below
  Displays legacy ŞşŢţ as ȘșȚț. Modern Romanian ȘșȚț already work
  without this setting.

Both sets are optional. They leave the underlying text unchanged.
Programs without stylistic set controls rely on automatic language
selection, which some Windows text engines omit for these two tags.

"""


UPDATE = """
Changes in Sora Multilingual 2.102

The Myanmar spacing update applies to digits, punctuation and symbols.
Words such as ပေါ် and ခေါ် can take more room at the end of a text run.
Check narrow labels and line endings. The Mongolian correction for ᠨᢩ
is included. For language-specific shaping on the web, use lang="ur"
for Urdu and lang="my" for Burmese. Include punctuation in the same span.

Close applications and remove earlier Sora builds before installing.
Use the static TrueType edition for Microsoft Office. In Word and
PowerPoint use the separate Sora Urdu Office companion for Urdu runs.
Keep Arabic and Persian in Sora. Check the exported document as well.
"""


UPDATES = {
    "2.102": UPDATE,
    "2.104": """
Changes in Sora Multilingual 2.104

The dot below န in words such as စက္ကန့်၂ now clears the letter in
Windows Word. The combination takes 104 more font units. Check line
endings and narrow labels, especially near digits and punctuation.
This edition includes the 2.102 Myanmar spacing and Mongolian fixes.
For Burmese on the web use lang="my" on the whole phrase, including
punctuation. For Urdu use lang="ur".

Optional stylistic sets preserve the dot on i for Crimean Tatar
(ss02) and display legacy ŞşŢţ with Romanian commas below (ss03).

Close applications and remove earlier Sora builds before installing.
For Microsoft Word and PowerPoint use the static TrueTypes. Apply the
separate Sora Urdu Office companion to Urdu text. Keep Arabic and
Persian in Sora. Check line breaks and exported documents.
""",
}


def readme(include_static, version=MULTILINGUAL_VERSION, *, language_sets=False):
    desktop = """For apps with static menus, choose the styles you need from fonts/ttf/
or fonts/otf/. Each format includes eight weights and matching italics.
"""
    web = """
To use static styles instead, load sora-static.css in place of sora.css
and deploy its matching WOFF2 files. Remove unused @font-face rules
if you only need a few weights.
"""
    return README.format(version=version, desktop=desktop if include_static else "",
                         language_forms=LANGUAGE_FORMS if language_sets else "",
                         web=web if include_static else "").encode()


def face_rule(path, italic, weight):
    return f"""@font-face {{
  font-family: "Sora";
  src: url("{quote(path)}") format("woff2");
  font-style: {"italic" if italic else "normal"};
  font-weight: {weight or "100 800"};
  font-display: swap;
}}
"""


def check_face(font, rel, italic, weight, version=None):
    if version is None:
        version = multilingual_version(font)
    names = font["name"]
    os2 = font["OS/2"]
    w = weight or 400
    require(names.getDebugName(5) == "Version " + version
            and names.getDebugName(3) == f"{version};{VENDOR_ID};{names.getDebugName(6)}"
            and f"{font['head'].fontRevision:.3f}" == version, f"Wrong version in {rel}")
    if "CFF " in font:
        require(font["CFF "].cff.topDictIndex[0].version == version, f"Wrong CFF version in {rel}")
    require(names.getBestFamilyName() == "Sora" and names.getBestSubFamilyName() == style(w, italic)
            and names.getDebugName(6) == static_name(w, italic), f"Wrong family or style in {rel}")
    require(os2.usWeightClass == w and bool(os2.fsSelection & 1) == italic
            and font["head"].macStyle == (2 * italic + (w == 700)), f"Wrong style flags in {rel}")
    stored = os2.xAvgCharWidth
    expected = os2.recalcAvgCharWidth(font)
    require(stored == expected, f"Stale OS/2.xAvgCharWidth in {rel}: stored {stored}, expected {expected}")
    require(("fvar" in font) == (weight is None) and ("CFF " in font) == (rel.suffix == ".otf")
            and font.flavor == ("woff2" if rel.suffix == ".woff2" else None), f"Wrong format in {rel}")
    if weight is None:
        axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes]
        require(axes == [("wght", 100, 400, 800)], f"Wrong variable weight range in {rel}")
    scripts = set(font["meta"].data["slng"].split(", "))
    require(SCRIPTS <= scripts, f"Missing script tags in {rel}: {sorted(SCRIPTS - scripts)}")
    missing = REPERTOIRE - font.getBestCmap().keys()
    require(not missing, f"Missing {len(missing)} characters in {rel}: {sorted(missing)[:8]}")


def checksums(entries):
    return "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                   for name, data in sorted(entries.items())).encode()


def package(fonts, dest, version=None, fontlog=None):
    # Only include the primary family. The same directories can contain
    # companion fonts and archived beta releases.
    variable, static = {}, {}
    variable_css, static_css = [], []
    repertoire = None
    for rel, italic, weight in files():
        path = "fonts/" + rel.as_posix()
        if rel.suffix != ".woff2":
            check_cyrillic(fonts / rel, weight)
        proof_khmer(fonts / rel, weight, quick=True)
        proof_spacing(fonts / rel, weight, quick=True)
        data = (fonts / rel).read_bytes()
        with TTFont(BytesIO(data), lazy=True) as font:
            if version is None:
                version = multilingual_version(font)
            check_face(font, rel, italic, weight, version)
            face_scripts = set(font["meta"].data["slng"].split(", "))
            face_sets = has_language_sets(font)
            if repertoire is None:
                language_sets = face_sets
                scripts = face_scripts
                repertoire = set(font.getBestCmap())
                credits = font["name"].getDebugName(0) or ""
                sources = ("bengali", "cuneiform", "devanagari", "ethiopic", "khmer", "mongolian",
                           "myanmar", "old-persian", "thai", "tibetan", "ugaritic")
                require("sora-xor/sora-font" in credits and all("notofonts/" + s in credits for s in sources),
                        f"Missing multilingual credits in {rel}")
            require(face_sets == language_sets, f"Inconsistent ss02 and ss03 in {rel}")
            require(face_scripts == scripts, f"Mixed script metadata in {rel}")
            require(font.getBestCmap().keys() == repertoire, f"Mixed character coverage in {rel}")
            require(font["name"].getDebugName(0) == credits, f"Mixed credits in {rel}")
            entries = variable if weight is None else static
            entries[path] = data
            if rel.suffix == ".woff2":
                # An older webfont may have the same cmap but different accent positioning.
                folder = "variable" if weight is None else "ttf"
                with TTFont(BytesIO(entries[f"fonts/{folder}/{rel.stem}.ttf"]), lazy=True) as ttf:
                    for tag in ("GDEF", "GSUB", "GPOS"):
                        require(font.getTableData(tag) == ttf.getTableData(tag), f"Stale {tag} in {rel}")
                css = variable_css if weight is None else static_css
                css.append(face_rule(path, italic, weight))

    # The repository-wide license also lists sources used only by companion families.
    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    variable["OFL.txt"] = (credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]).encode()
    for name in ("AUTHORS.txt", "CONTRIBUTORS.txt", "FONTLOG.txt"):
        variable[name] = (ROOT / name).read_bytes()
    if fontlog is not None:
        variable["FONTLOG.txt"] = fontlog.read_bytes()
    variable["sora.css"] = "\n".join(variable_css).encode()
    variable["Specimen.html"] = (ROOT / "sources/multilingual-specimen.html").read_bytes()
    variable["README.txt"] = readme(False, version, language_sets=language_sets)
    static["sora-static.css"] = "\n".join(static_css).encode()
    static["README.txt"] = readme(True, version, language_sets=language_sets)
    packages = {"Sora-Multilingual.zip": {**variable, **static},
                "Sora-Multilingual-Variable.zip": variable,
                "Sora-Multilingual-Web.zip": web_files(fonts, variable)}

    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest) as folder:
        stage = Path(folder)
        supplemental = []
        if version in UPDATES:
            # Keep the three-package manifest compatible with Windows verification.
            name = "Sora-Multilingual-CFF.zip"
            cff = {path: data for path, data in static.items() if path.endswith(".otf")}
            require(len(cff) == 16, "Incomplete CFF family")
            for document in ("OFL.txt", "AUTHORS.txt", "CONTRIBUTORS.txt", "FONTLOG.txt"):
                cff[document] = variable[document]
            cff["README.txt"] = (
                f"Sora {version} · Multilingual · OpenType CFF\n\n"
                "The 16 files in fonts/otf match the full edition. They cover 4,349\n"
                "characters across 19 scripts in eight weights with matching italics.\n"
                "Install only this format or the TrueType edition at a time.\n" + UPDATES[version]
            ).encode()
            cff["SHA256SUMS"] = checksums(cff)
            archive(stage / name, cff)
            with ZipFile(stage / name) as z:
                require(z.namelist() == sorted(cff) and all(z.read(k) == v for k, v in cff.items()),
                        f"Invalid archive {name}")
            sums = "Sora-Multilingual-CFF-SHA256SUMS"
            (stage / sums).write_bytes(checksums({name: (stage / name).read_bytes()}))
            supplemental = [name, sums]
        for name, entries in packages.items():
            if version in UPDATES:
                entries["README.txt"] += UPDATES[version].encode()
            entries["sora-bilingual.css"] = (ROOT / "docs/sora-bilingual.css").read_bytes()
            entries["SHA256SUMS"] = checksums(entries)
            archive(stage / name, entries)
            with ZipFile(stage / name) as z:
                require(z.namelist() == sorted(entries) and all(z.read(k) == v for k, v in entries.items()),
                        f"Invalid archive {name}")
        manifest = "Sora-Multilingual-SHA256SUMS"
        (stage / manifest).write_bytes(checksums({name: (stage / name).read_bytes() for name in packages}))
        for name in [*packages, manifest, *supplemental]:
            (stage / name).replace(dest / name)
    print(f"Packaged Sora {version} ({len(repertoire)} code points per font) in {dest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", choices=MULTILINGUAL_VERSIONS, help="Require this revision on every file")
    parser.add_argument("--fontlog", type=Path, help="Frozen changelog for a reproducible repack")
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts",
                        help="Directory produced by the default sources/build.sh build")
    parser.add_argument("--output", type=Path, default=ROOT / "dist",
                        help="Destination for the release archives and their SHA-256 manifest")
    args = parser.parse_args()
    package(args.fonts, args.output, args.version, args.fontlog)
