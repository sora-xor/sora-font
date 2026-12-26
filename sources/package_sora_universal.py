"""Build the optional Sora desktop edition with two script companions.

Use the stock FontBakery Universal profile on each of the four directories.
The source family and the all-in-one distribution are left untouched.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import ots
import uharfbuzz as hb
from fontTools.ttLib import TTFont, newTable
from fontTools.unicodedata import ot_tags_from_script

from check import ROOT, files, require
from check_thai import check_file as check_thai
from extensions.mongolian import restore_languages
from metadata import rename_companion, static_name
from multilingual_web import GROUPS, SHARED, languages, partition
from package import archive
from package_multilingual import checksums


FAMILIES = {
    "Sora": ("latin-cyrillic", "armenian", "georgian", "hebrew", "arabic-thaana",
             "thai", "ethiopic", "khmer"),
    "Sora Highlands": ("latin-cyrillic", "tibetan", "mongolian"),
    "Sora Scripts": ("latin-cyrillic", "indic", "myanmar", "cuneiform"),
}

README = """Sora · Desktop edition with companion families

Choose one installation of Sora. Remove other versions of Sora before
installing this edition. The primary fonts share the original family name.

1. Install both fonts in variable/ for continuous weights from 100 to 800.
   For apps that use fixed weights, install otf/Sora/ instead.
2. Install both companion folders under otf/ for the other writing systems.
   All three families include Latin, Cyrillic and matching italic styles.
3. Select the family for your text. Desktop apps can choose an unrelated
   fallback when a character is absent from the selected family.

Sora
Thai, Latin, Cyrillic, Armenian, Georgian, Hebrew, Arabic, Thaana,
Ethiopic and Khmer. Use this family for Thai and English together.

Sora Highlands
Tibetan and Mongolian, including Dzongkha and Manchu support.

Sora Scripts
Devanagari, Bengali, Myanmar, cuneiform, proto-cuneiform, Ugaritic
and Old Persian.

Only the primary family has a continuous weight axis. The companions
have eight fixed weights with matching italics. If your app requires
one font with the entire repertoire, use the full multilingual release.
"""


def subset(original, family, weight, italic):
    parts = partition(original.unicodes)
    groups = FAMILIES[family]
    codes = (SHARED & set(original.unicodes)).union(*(parts[group] for group in groups))
    scripts = [script for group in groups for script in GROUPS[group][0].split()]
    tags = {"DFLT"} | {tag for script in scripts for tag in ot_tags_from_script(script)}
    request = hb.SubsetInput()
    request.unicode_set.update(sorted(codes))
    request.flags |= hb.SubsetFlags.NOTDEF_OUTLINE | hb.SubsetFlags.GLYPH_NAMES
    request.layout_script_tag_set.clear()
    request.layout_script_tag_set.update(sorted(int.from_bytes(t.encode(), "big") for t in tags))
    for values in (request.layout_feature_tag_set, request.name_id_set, request.name_lang_id_set):
        values.clear()
        values.invert()
    result = hb.SubsetPlan(original, request).execute()
    with TTFont(BytesIO(result.blob.data), recalcTimestamp=False, recalcBBoxes=bool(weight)) as font:
        restore_languages(font, languages(original, tags))
        if family != "Sora":
            rename_companion(font["name"], family)
            cff = font["CFF "].cff
            cff.fontNames[0] = static_name(weight, italic, family)
            cff[0].FamilyName = family
            cff[0].FullName = font["name"].getDebugName(4)
            scripts.sort()
        font["meta"] = newTable("meta")
        font["meta"].data = {"dlng": "Latn, Cyrl", "slng": ", ".join(scripts)}
        if "glyf" in font:
            font["maxp"].recalc(font)
            font["hhea"].recalc(font)
            # Keep the parent variable font's bounding box. Tightening it
            # changes antialiasing of small Thai marks in Chromium on macOS.
            with TTFont(BytesIO(original.blob.data), lazy=True) as parent:
                for field in ("xMin", "yMin", "xMax", "yMax"):
                    setattr(font["head"], field, getattr(parent["head"], field))
        else:
            font["hhea"].advanceWidthMax = max(w for w, _ in font["hmtx"].metrics.values())
        os2 = font["OS/2"]
        os2.recalcAvgCharWidth(font)
        os2.recalcUnicodeRanges(font)
        os2.recalcCodePageRanges(font)
        out = BytesIO()
        font.save(out)

    data = out.getvalue()
    dest = hb.Face(data)
    require(len(data) <= 1024**2, f"{family} exceeds the 1 MiB budget")
    require(set(dest.unicodes) == codes, f"Changed coverage in {family}")
    require(dest.axis_infos == original.axis_infos, f"Changed axes in {family}")
    require(languages(dest, tags) == languages(original, tags), f"Lost language records in {family}")
    return data, codes


def build_style(task):
    source, folder, rel, italic, weight = task
    original = hb.Face((source / rel).read_bytes())
    require(len(original.unicodes) == 4349, f"Expected the full multilingual edition in {rel}")
    coverage = set()
    paths = []
    for family in FAMILIES if weight else ("Sora",):
        path = rel
        if weight:
            path = Path("otf") / family.replace(" ", "") / (static_name(weight, italic, family) + ".otf")
        data, codes = subset(original, family, weight, italic)
        coverage.update(codes)
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        if family == "Sora":
            check_thai(target, reference_path=source / rel, extended=True)
        else:
            ots.sanitize(str(target), check=True, capture_output=True)
        paths.append(path)
        print(f"{path}  {len(data):,} bytes  {len(codes):,} characters", flush=True)
    if weight:
        require(coverage == set(original.unicodes), f"Incomplete combined repertoire for {rel}")
    return paths


def write_archive(path, entries):
    payload = {**entries, "SHA256SUMS": checksums(entries)}
    archive(path, payload)
    with ZipFile(path) as zipped:
        require(set(zipped.namelist()) == set(payload), "Unexpected archive contents")
        for name, data in payload.items():
            require(zipped.read(name) == data, f"Archive differs for {name}")


def package(folder, paths):
    require(len(set(paths)) == 50, "Expected two variable fonts and three sets of sixteen OpenType fonts")
    entries = {path.as_posix(): (folder / path).read_bytes() for path in paths}
    for name in ("OFL.txt", "AUTHORS.txt"):
        entries[name] = (ROOT / name).read_bytes()
    write_archive(folder / "Sora-Universal.zip", {**entries, "README.txt": README.encode()})

    primary = {name: data for name, data in entries.items()
               if not name.startswith("otf/") or name.startswith("otf/Sora/")}
    primary["README.txt"] = """Sora · Primary desktop fonts

Use Sora for Thai, Latin, Cyrillic, Armenian, Georgian, Hebrew, Arabic,
Thaana, Ethiopic and Khmer. The font includes all 87 Thai characters.

Remove other versions of Sora first. Install either the two variable TTFs
in variable/ or the sixteen fixed-weight OTFs in otf/Sora/.

Sora-Universal.zip adds two companion families for the other scripts.
For all 4,349 characters in one font use the full multilingual release.
""".encode()
    write_archive(folder / "Sora-Universal-Primary.zip", primary)


def build(source, folder, jobs):
    require({name for groups in FAMILIES.values() for name in groups} == set(GROUPS),
            "Update the desktop groups for the current multilingual release")
    require(not folder.resolve().is_relative_to(source.resolve()), "Use a separate output directory")
    tasks = [(source, folder, rel, italic, weight) for rel, italic, weight in files()
             if rel.parent.name in ("variable", "otf")]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        paths = [path for batch in pool.map(build_style, tasks) for path in batch]
    package(folder, paths)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / ".build" / "sora-universal")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    build(args.fonts, args.output, args.jobs)
