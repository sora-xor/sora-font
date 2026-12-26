"""Build the two style-linked Sora TC families for Windows and Office."""

import argparse
from hashlib import file_digest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from fontTools.ttLib import TTFont
import uharfbuzz as hb

from check import check_shaping, require
from check_traditional_chinese import (
    COUNTS, EXT, HAN_RANGES, MAIN, check_layout, check_outlines, check_unihan, check_variants,
    check_vertical, sanitized_font, traditional_repertoire,
)
from extensions import tc_metadata
from extensions.tc_metadata import VERSION
from metadata import VENDOR_ID, add_stat, static_name, style, variable_name
from package import STAMP
from package_tc_web import subset_plan

ROOT = Path(__file__).resolve().parents[1]
COMPACT = "Sora TC Compact"
README = f"""Sora TC {VERSION}  ·  Windows  ·  繁體中文

請先解壓縮。在「設定」的「字型」頁面移除舊版 Sora TC 與 Sora TC Ext，
再安裝 Desktop 資料夾中的八個 TTF 檔。不要同時安裝同名字族的可變字型。
重新開啟應用程式，選用 Sora TC。罕用字如 𠀀 和 𪚥 可改用 Sora TC Ext。

Extract the ZIP before installing. Close apps that use the fonts. Remove
previous Sora TC and Sora TC Ext installations in Settings > Personalization
> Fonts. Choose either this edition or the variable edition on a given PC.
They use the same family names. Other Sora families can remain installed.

In Desktop select all eight TTF files, right-click and choose Install.
In Windows 11 this may be under Show more options. Reopen your applications.

Select Sora TC for English and Traditional Chinese. Use Bold and Italic
in the application to choose the matching faces, including Bold Italic.
These files contain the actual Regular (400) and Bold (700) drawings.

For rare characters, put Sora TC Ext next in the fallback list or select
those characters and apply Sora TC Ext manually. For example, use Sora TC
for 臺灣 and 香港 and Sora TC Ext for 𠀀 and 𪚥. Taiwan forms are the default.
Hong Kong or Macao language tags select regional forms where supported.

For continuous weights from 100 to 800 use the variable edition instead.
"""


def instance(source, family, weight, italic):
    """Pin every glyph, retaining unencoded regional and vertical alternates."""
    request = hb.SubsetInput()
    request.keep_everything()
    request.flags |= (hb.SubsetFlags.RETAIN_GIDS | hb.SubsetFlags.GLYPH_NAMES
                      | hb.SubsetFlags.SET_OVERLAPS_FLAG | hb.SubsetFlags.NOTDEF_OUTLINE
                      | hb.SubsetFlags.PASSTHROUGH_UNRECOGNIZED)
    require(request.pin_axis_location(source, "wght", weight), "Could not pin the weight axis")
    face = request.subset(source)
    require(face.glyph_count == source.glyph_count and not face.axis_infos,
            "Unexpected glyph count or unpinned axes")
    return style_face(face, family, weight, italic)


def style_face(face, family, weight, italic):
    label, ps = style(weight, italic), static_name(weight, italic, family)
    bold = weight == 700
    with TTFont(BytesIO(face.blob.data), lazy=True, recalcBBoxes=False, recalcTimestamp=False) as font:
        require(font["OS/2"].achVendID == VENDOR_ID, f"Rebuild {family} with the current vendor ID")
        names = font["name"]
        if "STAT" in font:
            del font["STAT"]
        names.names = [r for r in names.names if r.nameID not in (1, 2, 3, 4, 6, 16, 17, 25)]
        names.removeUnusedNames(font)
        for key, value in {1: family, 2: label, 3: f"{VERSION};{VENDOR_ID};{ps}",
                           4: family + " " + label, 6: ps}.items():
            names.setName(value, key, 3, 1, 0x409)
        add_stat(font, italic, weight)
        font["head"].macStyle = int(bold) | (int(italic) << 1)
        os2 = font["OS/2"]
        os2.usWeightClass = weight
        os2.fsSelection = 0x80 | int(italic) | (0x20 if bold else 0 if italic else 0x40)
        os2.recalcAvgCharWidth(font)
        if family == COMPACT:
            tc_metadata.finish(font, extension=False)
        output = BytesIO()
        font.save(output)
        return output.getvalue()


def verify(path, source, family, weight, italic, required):
    font = sanitized_font(path)
    face = font.face
    label, ps = style(weight, italic), static_name(weight, italic, family)
    require(not face.axis_infos and face.glyph_count == source.glyph_count
            and set(face.unicodes) == set(source.unicodes), f"Lost coverage in {path.name}")
    require(not set(face.table_tags).intersection(("fvar", "gvar", "avar", "HVAR", "VVAR", "MVAR")),
            "Variable tables in static face")
    with TTFont(BytesIO(face.blob.data), lazy=True) as tt:
        tc_metadata.check(tt, family == EXT)
        for key, wanted in {1: family, 2: label, 3: f"{VERSION};{VENDOR_ID};{ps}",
                            4: family + " " + label, 5: "Version " + VERSION, 6: ps}.items():
            entry = tt["name"].getName(key, 3, 1, 0x409)
            require(entry and entry.toUnicode() == wanted, f"Incorrect name {key} in {ps}")
        os2 = tt["OS/2"]
        flags = {"Regular": 0xC0, "Bold": 0xA0, "Italic": 0x81, "Bold Italic": 0xA1}
        require(os2.usWeightClass == weight and os2.fsSelection == flags[label]
                and tt["head"].macStyle == (weight == 700) + 2 * italic
                and tt["post"].italicAngle == (-9 if italic else 0), f"Broken Windows style links in {ps}")
        require(os2.fsType == 0 and os2.xAvgCharWidth == os2.recalcAvgCharWidth(tt)
                and (os2.usWinAscent, os2.usWinDescent) == (1250, 500), f"Incorrect metrics in {ps}")
    if family == COMPACT:
        require(required <= set(face.unicodes), "Missing legacy Chinese character")
        han = {cp for cp in face.unicodes if any(a <= cp <= b for a, b in HAN_RANGES)}
        require(len(han) == 17673 and path.stat().st_size < 9_000_000,
                "Incorrect compact repertoire or size")
    else:
        han = check_outlines(font, family, required)
    check_shaping(font, None)
    if family != EXT:
        check_layout(font)
        check_variants(font)
        check_vertical(font)
    ref = hb.Font(source)
    ref.set_variations({"wght": weight})
    # The instancer can round fractional phantom points by one font unit.
    for gid in range(face.glyph_count):
        box = font.get_glyph_extents(gid)
        expected = ref.get_glyph_extents(gid)
        require((box is None) == (expected is None), f"Lost outline in {ps} at {gid}")
        if box:
            require(box.y_bearing <= 1250 and box.y_bearing + box.height >= -500,
                    f"Clipped glyph in {ps} at {gid}")
            require(all(abs(a - b) <= 2 for a, b in zip(box, expected, strict=True)),
                    f"Incorrect weight or bounds in {ps} at {gid}: {box} vs {expected}")
        require(abs(font.get_glyph_h_advance(gid) - ref.get_glyph_h_advance(gid)) <= 1
                and font.get_glyph_v_advance(gid) == ref.get_glyph_v_advance(gid),
                f"Wrong advance in {ps} at {gid}")
    return han


def package(fonts, dest, unihan=None):
    dest.mkdir(exist_ok=True, parents=True)
    output = dest / f"SoraTC-{VERSION}-Windows.zip"
    required, families = traditional_repertoire(), {}
    with TemporaryDirectory(dir=dest) as folder:
        root = Path(folder)
        desktop = root / "Desktop"
        desktop.mkdir()
        (root / "README.txt").write_text(README, encoding="utf-8-sig")
        for family in COUNTS:
            for italic in (False, True):
                filename = variable_name(italic, traditional_chinese=True).replace(
                    "SoraTC", family.replace(" ", "")) + ".ttf"
                source = hb.Face((fonts / "variable" / filename).read_bytes())
                require(source.get_name(1) == family and source.get_name(2) == style(400, italic)
                        and source.get_name(5) == "Version " + VERSION, f"Unexpected input {filename}")
                if family == MAIN and not italic:
                    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
                    text = source.get_name(0) + "\n\n" + terms[terms.index("This Font Software is licensed"):]
                    (root / "OFL.txt").write_text(text, encoding="utf-8")
                for weight in (400, 700):
                    path = desktop / (static_name(weight, italic, family) + ".ttf")
                    path.write_bytes(instance(source, family, weight, italic))
                    han = verify(path, source, family, weight, italic, required)
                    require(families.setdefault(family, han) == han, "Different character inventories")
                    print(f"Verified {path.name}", flush=True)
        require(families[MAIN].isdisjoint(families[EXT]), "Overlapping Han characters")
        if unihan:
            check_unihan(unihan, families)
        archive_desktop(root, output, 8)


def archive_desktop(root, output, count):
    desktop = root / "Desktop"
    archive = root / output.name
    with ZipFile(archive, "w") as z:
        for path in sorted([root / "OFL.txt", root / "README.txt", *desktop.glob("*.ttf")]):
            info = ZipInfo(path.relative_to(root).as_posix(), STAMP)
            info.external_attr = 0o100644 << 16
            z.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=4)
    with ZipFile(archive) as z:
        require(len(z.namelist()) == count + 2 and z.testzip() is None, "Invalid Windows archive")
    archive.replace(output)
    with output.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    output.with_suffix(".zip.sha256").write_text(f"{digest}  {output.name}\n", encoding="ascii")
    print(f"Created {output}")


def compact(dest):
    """Offer a distinct small family while leaving the complete edition intact."""
    required = traditional_repertoire()
    info = f"""Sora TC Compact {VERSION}  ·  Windows

精簡版包含 17,673 個漢字。請安裝 Desktop 中的四個檔案，選用 Sora TC Compact。
若需要罕用字，請改用完整版 Sora TC 及 Sora TC Ext。

Extract this ZIP. Install the four files in Desktop and select Sora TC Compact.
This separate family covers 17,673 Han characters, including the Big5, CP950
and Big5-HKSCS inventories, plus Sora Latin and Zhuyin. Use the complete
Windows edition for rare characters and the full inventory of 65,905 Han.
"""
    with TemporaryDirectory(dir=dest) as folder, ZipFile(dest / f"SoraTC-{VERSION}-Windows.zip") as z:
        root = Path(folder)
        (root / "Desktop").mkdir()
        (root / "README.txt").write_text(info, encoding="utf-8-sig")
        (root / "OFL.txt").write_bytes(z.read("OFL.txt"))
        for italic in (False, True):
            for weight in (400, 700):
                filename = static_name(weight, italic, MAIN) + ".ttf"
                source = hb.Face(z.read("Desktop/" + filename))
                non_han = {cp for cp in source.unicodes if not any(a <= cp <= b for a, b in HAN_RANGES)}
                keep = non_han | required | set(map(ord, "兀嗀𨋢"))
                plan = subset_plan(source, keep | set(source.variation_selectors))
                subset = plan.execute()
                require(set(subset.unicodes) == keep, "Unexpected compact coverage")
                path = root / "Desktop" / (static_name(weight, italic, COMPACT) + ".ttf")
                path.write_bytes(style_face(subset, COMPACT, weight, italic))
                verify(path, subset, COMPACT, weight, italic, required)
                print(f"Verified {path.name} ({path.stat().st_size:,} bytes)", flush=True)
        archive_desktop(root, dest / f"SoraTC-{VERSION}-Compact.zip", 4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--unihan", type=Path)
    parser.add_argument("--compact", action="store_true", help="also produce a smaller legacy repertoire")
    args = parser.parse_args()
    package(args.fonts, args.output, args.unihan)
    if args.compact:
        compact(args.output)
