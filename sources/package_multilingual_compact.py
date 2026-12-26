"""Keep the same nine scripts in all 52 Sora desktop and web fonts."""

from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import ots
import uharfbuzz as hb
from fontTools.ttLib import TTFont, newTable
from fontTools.unicodedata import ot_tags_from_script

from check import ROOT, files, require
from check_armenian import REQUIRED, check_armenian, compare_armenian
from extensions.mongolian import restore_languages
from metadata import WEIGHTS, variable_name
from multilingual_web import GROUPS, SHARED, languages, partition, shape
from package import archive
from package_multilingual import check_face, checksums, face_rule

# Keep whole shaping groups together, including Urdu with Arabic and Divehi.
# One repertoire for the entire family avoids fallback on a style change.
GROUP_NAMES = ("latin-cyrillic", "armenian", "georgian", "hebrew", "arabic-thaana", "ethiopic", "khmer")
SCRIPTS = [tag for group in GROUP_NAMES for tag in GROUPS[group][0].split()]
LAYOUT = {"DFLT"} | {tag for sc in SCRIPTS for tag in ot_tags_from_script(sc)}
SAMPLES = [pair for group in GROUP_NAMES for pair in GROUPS[group][1]]
LIMIT = 1024 ** 2
PACKAGE = "Sora-Multilingual-Compact.zip"


def build_face(original, codes):
    request = hb.SubsetInput()
    request.unicode_set.update(sorted(codes))
    request.flags |= hb.SubsetFlags.NOTDEF_OUTLINE | hb.SubsetFlags.GLYPH_NAMES
    request.layout_script_tag_set.clear()
    request.layout_script_tag_set.update(sorted(int.from_bytes(tag.encode(), "big") for tag in LAYOUT))
    for tags in (request.layout_feature_tag_set, request.name_id_set, request.name_lang_id_set):
        tags.clear()
        tags.invert()
    plan = hb.SubsetPlan(original, request)
    result = plan.execute()
    with TTFont(BytesIO(result.blob.data), recalcTimestamp=False) as font:
        restore_languages(font, languages(original, LAYOUT))
        font["meta"] = newTable("meta")
        font["meta"].data = {"dlng": "Latn, Cyrl", "slng": ", ".join(SCRIPTS)}
        # The widest glyphs belong to the larger source family. Rebuild
        # the advance and sidebearing extrema from the remaining outlines.
        if "glyf" in font:
            font["hhea"].recalc(font)
        font["OS/2"].recalcAvgCharWidth(font)
        font["OS/2"].recalcUnicodeRanges(font)
        font["OS/2"].recalcCodePageRanges(font)
        stream = BytesIO()
        font.save(stream)
    return stream.getvalue(), plan.old_to_new_glyph_mapping


def verify(original, data, path, codes, mapping, weight):
    require(len(data) < LIMIT, f"{path.name} exceeds the single-file size budget")
    path.write_bytes(data)
    with TTFont(path, lazy=True) as font:
        require(font["name"].getBestFamilyName() == "Sora", f"Changed family name in {path.name}")
        require(font["meta"].data["slng"].split(", ") == SCRIPTS, f"Wrong script tags in {path.name}")
        widest = max(width for width, _ in font["hmtx"].metrics.values())
        require(font["hhea"].advanceWidthMax == widest, f"Stale maximum advance in {path.name}")
    clean = path.with_suffix(path.suffix + ".sfnt")
    ots.sanitize(str(path), str(clean), check=True, capture_output=True)
    face = hb.Face(clean.read_bytes())
    require(set(face.unicodes) == codes, f"Changed coverage in {path.name}")
    require(face.axis_infos == original.axis_infos, f"Changed axes in {path.name}")
    require(languages(face, LAYOUT) == languages(original, LAYOUT), f"Changed languages in {path.name}")
    src, dst = hb.Font(original), hb.Font(face)
    for cp in codes:
        require(mapping[src.get_nominal_glyph(cp)] == dst.get_nominal_glyph(cp),
                f"Wrong character mapping in {path.name} for U+{cp:04X}")
    for w in [weight] if weight else [*WEIGHTS, 375, 625]:
        for font in (src, dst):
            if not weight:
                font.set_variations({"wght": w})
        check_armenian(dst)
        compare_armenian(dst, src)
        for lang, text in SAMPLES:
            expected = [(mapping[gid], *pos) for gid, *pos in shape(src, lang, text, w)]
            require(expected and all(gid for gid, *_ in expected)
                    and expected == shape(dst, lang, text, w),
                    f"Changed shaping in {path.name} at {w} for {text!r}")


def subset_style(fonts, folder, rel, italic, weight, codes):
    source = (fonts / rel).read_bytes()
    original = hb.Face(source)
    with TTFont(BytesIO(source), lazy=True) as font:
        check_face(font, rel, italic, weight)
    data, mapping = build_face(original, codes)
    verify(original, data, folder / rel.name, codes, mapping, weight)
    entries = {"fonts/" + rel.as_posix(): data}
    if rel.suffix == ".ttf":
        with TTFont(BytesIO(data), recalcTimestamp=False) as font:
            font.flavor = "woff2"
            web = BytesIO()
            font.save(web)
        filename = rel.with_suffix(".woff2").name
        verify(original, web.getvalue(), folder / filename, codes, mapping, weight)
        entries["fonts/woff2/" + filename] = web.getvalue()
    return entries


def package(fonts, output, jobs=2):
    entries = {}
    css = {"sora.css": [], "sora-static.css": []}
    output.mkdir(parents=True, exist_ok=True)
    with TTFont(fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as font:
        all_codes = set(font.getBestCmap())
        groups = partition(all_codes)
        codes = set.union(*(groups[g] for g in GROUP_NAMES)) | (SHARED & all_codes)
        require(REQUIRED <= codes, "Incomplete Armenian repertoire")
        terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
        entries["OFL.txt"] = (font["name"].getDebugName(0) + "\n\n" +
                              terms[terms.index("This Font Software is licensed"):]).encode()
    with TemporaryDirectory(dir=output) as tmp:
        folder = Path(tmp)
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            tasks = []
            for rel, italic, weight in files():
                if rel.suffix == ".woff2":
                    name = "sora-static.css" if weight else "sora.css"
                    css[name].append(face_rule("fonts/" + rel.as_posix(), italic, weight))
                else:
                    tasks.append(pool.submit(subset_style, fonts, folder, rel, italic, weight, codes))
            for task in tasks:
                entries.update(task.result())
        require(all("fonts/" + rel.as_posix() in entries for rel, _, _ in files()), "Missing styles")
        for name, rules in css.items():
            entries[name] = "\n".join(rules).encode()
        for name in ("AUTHORS.txt", "CONTRIBUTORS.txt", "FONTLOG.txt"):
            entries[name] = (ROOT / name).read_bytes()
        entries["README.txt"] = f"""Sora · compact multilingual download

In applications choose Sora. This edition includes {len(codes):,} characters in nine
scripts. It covers Latin, Cyrillic, Armenian, Georgian, Hebrew, Arabic
(including Urdu), Thaana, Ethiopic and Khmer. Use the complete multilingual
family for the other scripts.

Install this edition on its own. It shares Sora's desktop names with the full
family. Choose both variable TTFs or one static format (TTF or OTF).
For the web keep fonts/woff2/ and OFL.txt with sora.css for variable weights
or sora-static.css for individual styles.

Հայերեն · Կապույտ երկինք · Երևան · Որտե՞ղ ես։ · 12 500 ֏
Mark Armenian text with lang="hy". Use tabular-nums for aligned prices.
""".encode()
        entries["SHA256SUMS"] = checksums(entries)
        path = folder / PACKAGE
        archive(path, entries)
        with ZipFile(path) as z:
            require(z.namelist() == sorted(entries) and all(z.read(k) == v for k, v in entries.items()),
                    "Archive did not round-trip")
        path.replace(output / PACKAGE)
    print(f"{len(codes)} characters, {len(SCRIPTS)} scripts, {output / PACKAGE}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    package(args.fonts, args.output, args.jobs)
