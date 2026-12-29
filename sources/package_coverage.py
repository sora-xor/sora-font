"""Package the expanded Sora desktop, variable, regional and on-demand editions."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from build_coverage import KIT, ROOT
from check import files, require
from check_multilingual_delivery import check_web
from metadata import EXPANDED_VERSION
from multilingual_web import web_files
from package import archive
from proof_coverage import faces, write_proof

NAME = "Sora-" + EXPANDED_VERSION
CREDITS = ("OFL.txt", "AUTHORS.txt", "CONTRIBUTORS.txt", "FONTLOG.txt")
INSTALL = f"""Sora {EXPANDED_VERSION}

Install both TTFs from fonts/variable for upright and italic text at any
weight from 100 to 800. Remove older installations of Sora before changing
editions. A static edition and a variable edition can share the same names.

On the web, link sora.css and set font-family to "Sora", sans-serif.
Use font-variant-caps: small-caps for lowercase letters or all-small-caps
for both cases. Keep the relative file paths intact. Use lang on each
language run and dir="rtl" on right-to-left passages. Keep the license
with the fonts.
"""
FULL = f"""Sora {EXPANDED_VERSION}

Open index.html in a browser to edit the samples and compare weights offline.

For the main family, install Sora[wght].ttf and Sora-Italic[wght].ttf
from fonts/variable. This pair covers 5,756 Unicode characters. Pick just
one desktop format. Apps that need named weights can use the 16 files in
fonts/ttf or the 16 in fonts/otf instead. Remove older copies of Sora first.

Sora JP and Sora KR are separate Japanese and Korean families. Each has
two variable fonts. Install either pair alongside the main family if needed.
Cuneiform/ contains a smaller alternative to main Sora with the same menu
names. The main family already includes the full sign index.

For the web, link sora.css to use complete variable files, or Web/sora.css
to load just the scripts a page uses. The latter covers the main family.
Use Sora, SoraJP or SoraKR as the CSS family with the full stylesheet.
Web/Specimen.html demonstrates the on-demand edition. Keep each stylesheet
beside its fonts folder. Keep the license with any copies.

Enable Small caps in the specimen to compare the Latin small capitals.
In applications use smcp for lowercase or add c2sc for capitals. On the
web use font-variant-caps: small-caps or all-small-caps.

The full and compact Latin fonts include Ǐ ǐ Ǒ ǒ Ɵ ɵ. The main family also
supports the Burmese dot directly before ꠸ and ꠹ without extra spacing.
Version 2.202 cleans up the outlines of ten scripts in the static fonts.
Outlined text in Gujarati, Odia, Telugu and the others no longer shows
hidden strokes. Widths and shaping match 2.201. Replace all installed
styles together. SHA256SUMS identifies the exact font files.
"""
COMPACT = INSTALL + """
This smaller edition includes the Cuneiform sign index and Latin support.
It has the same menu names as full Sora. Use one edition at a time.
The fonts/ttf and fonts/otf folders are alternatives for static installs.
"""


def digest(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.read_bytes()).hexdigest()


def manifest(entries):
    return "".join(f"{digest(data)}  {name}\n" for name, data in sorted(entries.items())).encode()


def write_files(folder, entries):
    for name, data in entries.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, bytes):
            path.write_bytes(data)
        elif path.resolve() != data.resolve():
            shutil.copy2(data, path)


def bundle(destination, entries, folder=None):
    contents = {**entries, "SHA256SUMS": manifest(entries)}
    if folder:
        write_files(folder, contents)
    archive(destination, contents)
    with ZipFile(destination) as z:
        require(sorted(z.namelist()) == sorted(contents), f"Unexpected members in {destination}")
        for line in z.read("SHA256SUMS").decode().splitlines():
            expected, filename = line.split("  ", 1)
            require(digest(z.read(filename)) == expected, f"Bad checksum for {filename}")
    return contents


def font_files(directory, variable_only=False, regional=False):
    expected = {rel for rel, _, _ in files(variable_only)}
    if regional:
        for locale in ("JP", "KR"):
            for style in ("", "-Italic"):
                for sub, ext in (("variable", "ttf"), ("woff2", "woff2")):
                    expected.add(Path(sub) / f"Sora{locale}{style}[wght].{ext}")
    for rel in sorted(expected):
        path = directory / "fonts" / rel
        with TTFont(path, lazy=True) as font:
            require(font["name"].getDebugName(5) == "Version " + EXPANDED_VERSION, f"Stale {path}")
        yield "fonts/" + rel.as_posix(), path


def web_contents(kit, common, reuse):
    with TemporaryDirectory() as tmp:
        write_proof(Path(tmp), web=True)
        common = {**common, "Specimen.html": (Path(tmp) / "Specimen.html").read_bytes()}
    if reuse:
        entries = {p.relative_to(reuse).as_posix(): p for p in reuse.glob("fonts/*.woff2")}
        for name in ("sora.css", "sora-marks.css", "README.txt"):
            entries[name] = (reuse / name).read_bytes()
        entries.update(common)
    else:
        entries = web_files(kit / "fonts", common)
    entries["sora-bilingual.css"] = ROOT / "docs" / "sora-bilingual.css"
    entries["README.txt"] = entries["README.txt"].replace(b"Multilingual Variable ZIP", f"{NAME}-Variable ZIP".encode())
    return entries


def package(kit, reuse_web=None, copy_to=None, variable_only=False):
    dest = kit.parent
    common = {name: ROOT / name for name in CREDITS}
    web = web_contents(kit, common, reuse_web)
    web_zip = dest / f"{NAME}-Web.zip"
    web_fileset = bundle(web_zip, web, kit / "Web")
    delivery = check_web(web_zip, kit / "fonts")
    (dest / f"{NAME}-Web.json").write_text(json.dumps(delivery, indent=2) + "\n")
    css = (faces(("",)) + "\n").encode()
    variable = {**common, **dict(font_files(kit, True)), "sora.css": css,
                "README.txt": INSTALL.encode(), "Specimen.html": web["Specimen.html"]}
    variable_zip = dest / f"{NAME}-Variable.zip"
    bundle(variable_zip, variable)
    archives = [variable_zip, web_zip]
    if not variable_only:
        write_proof(kit)
        compact = {**common, **dict(font_files(kit / "Cuneiform")), "sora.css": css,
                   "README.txt": COMPACT.encode()}
        compact_zip = dest / f"{NAME}-Cuneiform.zip"
        compact_files = bundle(compact_zip, compact, kit / "Cuneiform")
        full = {**common, **dict(font_files(kit, regional=True)), "index.html": kit / "index.html",
                "sora.css": (faces() + "\n").encode(), "README.txt": FULL.encode()}
        full.update({"Web/" + name: value for name, value in web_fileset.items()})
        full.update({"Cuneiform/" + name: value for name, value in compact_files.items()})
        complete_zip = dest / f"{NAME}.zip"
        contents = bundle(complete_zip, full, kit)
        archives.extend([compact_zip, complete_zip])
        if copy_to:
            write_files(copy_to, contents)
    (dest / f"{NAME}-SHA256SUMS").write_bytes(manifest({z.name: z for z in archives}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=KIT)
    parser.add_argument("--reuse-web", type=Path, help="reuse and reverify existing web fonts and CSS")
    parser.add_argument("--copy-to", type=Path, help="also copy the verified full edition to this directory")
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    package(args.kit, args.reuse_web, args.copy_to, args.variable_only)
