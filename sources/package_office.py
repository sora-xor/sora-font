"""Package static Sora families that pair lighter text with real Bold in Office."""

import argparse
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
from fontTools.ttLib import TTFont

from check import require
from metadata import VERSION, WEIGHTS, add_stat, static_name, style
from package import archive

ROOT = Path(__file__).resolve().parent.parent
BASES = (100, 200, 300, 500)


def office_face(folder, base, bold, italic):
    """Return a family-relative filename and the style-linked TrueType bytes."""
    source_weight = 700 if bold else base
    source = folder / "ttf" / (static_name(source_weight, italic) + ".ttf")
    weight = 700 if bold else 400
    family = f"Sora {WEIGHTS[base]} Office"
    role = style(weight, italic)
    ps = (family + "-" + role).replace(" ", "")

    with TTFont(source, recalcTimestamp=False) as font:
        names, os2 = font["name"], font["OS/2"]
        require("glyf" in font and "fvar" not in font and font.flavor is None
                and names.getDebugName(5) == "Version " + VERSION
                and names.getDebugName(6) == source.stem and os2.usWeightClass == source_weight,
                f"Unexpected source face in {source}")

        # Remove the typographic family override too, so both legacy and modern
        # font menus see exactly four styles in this independent family.
        labels = {1: family, 2: role, 3: f"{VERSION};{os2.achVendID};{ps}",
                  4: family + " " + role, 6: ps}
        names.names = [n for n in names.names if n.nameID not in labels and n.nameID not in (16, 17)]
        for key, value in labels.items():
            names.setName(value, key, 3, 1, 0x409)
        os2.usWeightClass = weight
        add_stat(font, italic, weight)
        data = BytesIO()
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


def package(fonts, dest):
    entries = {name: ROOT / name for name in ("OFL.txt", "AUTHORS.txt", "FONTLOG.txt",
                                               "sources/check_office_windows.ps1",
                                               "sources/check_office_pdf.py")}
    entries["Office.md"] = ROOT / "documentation/Office.md"
    launcher = (ROOT / "sources/Test-Sora-Office.cmd").read_text(encoding="ascii")
    entries["Test-Sora-Office.cmd"] = launcher.replace("\n", "\r\n").encode("ascii")
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest) as folder:
        stage = Path(folder)
        for base in BASES:
            for bold in (False, True):
                for italic in (False, True):
                    name, data = office_face(fonts, base, bold, italic)
                    path = stage / name
                    path.parent.mkdir(exist_ok=True)
                    path.write_bytes(data)
                    ots.sanitize(str(path), check=True, capture_output=True)
                    entries[name] = path

        # Finish validation and packaging before replacing any previous build.
        bundle = stage / f"Sora-{VERSION}-Office.zip"
        archive(bundle, entries)
        for path in stage.glob("*/*.ttf"):
            target = dest / "Office" / path.relative_to(stage)
            target.parent.mkdir(parents=True, exist_ok=True)
            path.replace(target)
        bundle.replace(dest / bundle.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    package(args.fonts, args.output)
