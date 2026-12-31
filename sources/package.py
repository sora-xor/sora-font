"""Package Sora Multilingual by default, or a separately built Sora core family."""

import argparse
import hashlib
import io
import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import ots
from fontTools.ttLib import TTFont

from check import files, require
from check_burmese import MYANMAR
from specimen import bundle
from metadata import CORE_VERSION, VENDOR_ID, WEIGHTS, add_stat, multilingual_version, static_name, style, variable_name

ROOT = Path(__file__).resolve().parent.parent
STAMP = time.gmtime(int(os.environ.get("SOURCE_DATE_EPOCH", "1798243200")))[:6]
BASENAME = "Sora-" + CORE_VERSION


def archive(path, entries):
    with ZipFile(path, "w") as z:
        for target, data in sorted(entries.items()):
            info = ZipInfo(target, STAMP)
            info.external_attr = 0o100644 << 16
            z.writestr(info, data if isinstance(data, bytes) else data.read_bytes(),
                       compress_type=ZIP_DEFLATED, compresslevel=9)
    print(f"Created {path}")


def office_face(folder, base, bold, italic, version=CORE_VERSION):
    """Return a family-relative filename and the style-linked TrueType bytes."""
    source_weight = 700 if bold else base
    source = folder / "ttf" / (static_name(source_weight, italic) + ".ttf")
    weight = 700 if bold else 400
    family = f"Sora {WEIGHTS[base]} Office"
    role = style(weight, italic)
    ps = (family + "-" + role).replace(" ", "")

    with TTFont(source, recalcTimestamp=False) as font:
        names, os2 = font["name"], font["OS/2"]
        require(os2.achVendID == VENDOR_ID, f"Rebuild {source} with the current vendor ID")
        require("glyf" in font and "fvar" not in font and font.flavor is None
                and names.getDebugName(5) == "Version " + version
                and names.getDebugName(6) == source.stem and os2.usWeightClass == source_weight,
                f"Unexpected source face in {source}")

        # Remove the typographic family override too, so both legacy and modern
        # font menus see exactly four styles in this independent family.
        labels = {1: family, 2: role, 3: f"{version};{os2.achVendID};{ps}",
                  4: family + " " + role, 6: ps}
        names.names = [n for n in names.names if n.nameID not in labels and n.nameID not in (16, 17)]
        for key, value in labels.items():
            names.setName(value, key, 3, 1, 0x409)
        os2.usWeightClass = weight
        add_stat(font, italic, weight)
        data = io.BytesIO()
        font.save(data)

        # Reload the result to check how the saved family and style will be seen.
        with TTFont(data) as saved:
            require(all(saved["name"].getDebugName(k) == v for k, v in labels.items()),
                    f"Wrong Office names in {ps}")
            selection = (0x20 if bold else 0 if italic else 0x40) | int(italic)
            require(saved["head"].macStyle == bold + 2 * italic
                    and saved["OS/2"].fsSelection & 0x61 == selection
                    and saved["OS/2"].usWeightClass == weight, f"Wrong Office style in {ps}")
            wght, ital = saved["STAT"].table.AxisValueArray.AxisValue
            require(wght.Value == weight and (bold or wght.LinkedValue == 700)
                    and ital.Value == italic and (italic or ital.LinkedValue == 1),
                    f"Wrong STAT links in {ps}")
            # The head checksum changes on save. Preserve every drawing, hint,
            # spacing and layout table byte for byte.
            tables = set(font.reader.keys()) - {"head", "name", "OS/2", "STAT"}
            require(all(saved.reader[tag] == font.reader[tag] for tag in tables),
                    f"Font data changed while relinking {ps}")
        return family + "/" + ps + ".ttf", data.getvalue()


def package_office(fonts, dest, *, multilingual=False):
    """Build the core and multilingual kits in separate paths under dist."""
    basename = "Sora-Multilingual" if multilingual else BASENAME
    directory = "Multilingual-Office" if multilingual else "Office"
    version = CORE_VERSION
    if multilingual:
        with TTFont(fonts / "ttf/Sora-Regular.ttf", lazy=True) as regular:
            version = multilingual_version(regular)
    license_file = ROOT / ("OFL.txt" if multilingual else "documentation/googlefonts/OFL.txt")
    entries = {"OFL.txt": license_file, "AUTHORS.txt": ROOT / "AUTHORS.txt",
               "FONTLOG.txt": ROOT / "FONTLOG.txt"}
    for script in ("check_office_windows.ps1", "check_office_pdf.py"):
        entries[f"sources/{script}"] = ROOT / "sources" / script
    entries["Office.md"] = ROOT / "documentation/Office.md"
    launcher = (ROOT / "sources/Test-Sora-Office.cmd").read_text(encoding="ascii")
    entries["Test-Sora-Office.cmd"] = launcher.replace("\n", "\r\n").encode("ascii")
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest) as folder:
        stage = Path(folder)
        for base in (100, 200, 300, 500):
            for bold in (False, True):
                for italic in (False, True):
                    name, data = office_face(fonts, base, bold, italic, version)
                    path = stage / name
                    path.parent.mkdir(exist_ok=True)
                    path.write_bytes(data)
                    ots.sanitize(str(path), check=True, capture_output=True)
                    entries[name] = path

        # Finish validation and packaging before replacing any previous build.
        bundle = stage / f"{basename}-Office.zip"
        archive(bundle, entries)
        for path in stage.glob("*/*.ttf"):
            target = dest / directory / path.relative_to(stage)
            target.parent.mkdir(parents=True, exist_ok=True)
            path.replace(target)
        bundle.replace(dest / bundle.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--masters", type=Path, help="include exported designspaces for core review")
    args = parser.parse_args()
    dist = args.output
    dist.mkdir(exist_ok=True, parents=True)
    variable = TTFont(args.fonts / "variable" / "Sora[wght].ttf")
    if not MYANMAR.isdisjoint(variable.getBestCmap()):
        # The multilingual packager imports archive() from this module.
        # Keep its extra dependencies out of the core-only workflow.
        from package_multilingual import REPERTOIRE, package
        if not REPERTOIRE.issubset(variable.getBestCmap()):
            parser.error("Incomplete multilingual family. For --burmese use sources/package_burmese.py")
        if args.masters:
            parser.error("--masters is for the separate --core build")
        variable.close()
        from build_sora_desktop import build as build_desktop
        package(args.fonts, dist)
        return build_desktop(args.fonts, dist, jobs=2)
    # These extensions also fit in the BMP and need their own credits.
    if {0x0995, 0x0E01, 0x1780}.intersection(variable.getBestCmap()) or any(code >= 0x10000 for code in variable.getBestCmap()):
        parser.error("For the Latin/Cyrillic release build with --core --output .build/core and pass --fonts .build/core")
    license_file = ROOT / "documentation/googlefonts/OFL.txt"
    common = {"OFL.txt": license_file, "AUTHORS.txt": ROOT / "AUTHORS.txt", "FONTLOG.txt": ROOT / "FONTLOG.txt"}
    main_files = {**common, "README.md": ROOT / "documentation/Release.md"}
    main_files["documentation/Office.md"] = ROOT / "documentation/Office.md"
    # An explicit file list keeps beta and other development builds out.
    for rel, _, _ in files():
        with TTFont(args.fonts / rel, lazy=True) as font:
            name = font["name"].getDebugName
            require(font["OS/2"].achVendID == VENDOR_ID and name(3) == f"{CORE_VERSION};{VENDOR_ID};{name(6)}",
                    f"Rebuild {rel} with the current version and vendor ID")
            cmap = font.getBestCmap()
            require(cmap.keys() == variable.getBestCmap().keys(), f"Mixed release coverage in {rel}")
            widths = {font["hmtx"][cmap[ord(symbol)]][0] for symbol in "+=−×÷<>≤≥±¬"}
            require(len(widths) == 1, f"Mismatched operator widths in {rel}")
        main_files["fonts/" + rel.as_posix()] = args.fonts / rel
    html, proof, assets = bundle(args.fonts, license_file)
    main_files.update(assets)
    (dist / "Sora-Specimen.html").write_text(html, encoding="utf-8")
    fonts = {}
    for italic in (False, True):
        name = variable_name(italic)
        fonts[name + ".ttf"] = args.fonts / "variable" / (name + ".ttf")
    archive(dist / f"{BASENAME}.zip", main_files)

    package_office(args.fonts, dist)

    # Google Fonts accepts an article or a short description, not both.
    docs = ROOT / "documentation/googlefonts"
    family = dist / "googlefonts/ofl/sora"
    for old in ("DESCRIPTION.en_us.html", "REVIEW.md"):
        stale = family / old
        if stale.is_file():
            # Retain files from the previous staging layout outside ofl/.
            stale.replace(dist / "googlefonts" / old)
    submission = {**fonts, "OFL.txt": license_file, "METADATA.pb": docs / "METADATA.pb",
                  "article/ARTICLE.en_us.html": docs / "article/ARTICLE.en_us.html",
                  "article/sora.png": docs / "article/sora.png"}
    for name, src in submission.items():
        path = family / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(src.read_bytes())
    review = {"ofl/sora/" + key: file for key, file in submission.items()}
    review["REVIEW.md"] = docs / "REVIEW.md"
    # Local follow-up materials stay outside the Google Fonts family folder.
    review["Proof.html"] = proof.encode()
    for folder in ("registration", "subsets"):
        for src in sorted((docs / folder).rglob("*")):
            if not src.is_file() or src.name.startswith(".") or "__pycache__" in src.parts:
                continue
            relative = src.relative_to(docs)
            review[relative.as_posix()] = src
            dest = dist / "googlefonts" / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(src.read_bytes())
    (dist / "googlefonts/REVIEW.md").write_bytes(review["REVIEW.md"].read_bytes())
    (dist / "googlefonts/Proof.html").write_bytes(review["Proof.html"])
    if args.masters:
        for name in ("Sora", "Sora-Italic"):
            design = args.masters / name / (name + ".designspace")
            require(design.is_file(), f"Missing {design}")
            for src in sorted(design.parent.rglob("*")):
                if src.is_file() and not src.name.startswith("."):
                    review["sources/" + src.relative_to(args.masters).as_posix()] = src
    archive(dist / f"{BASENAME}-GoogleFonts.zip", review)
    with (dist / "SHA256SUMS").open("w", encoding="utf-8") as out:
        for path in sorted(dist.glob(f"{BASENAME}*.zip")):
            out.write(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n")


if __name__ == "__main__":
    main()
