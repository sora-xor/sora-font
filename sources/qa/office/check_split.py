"""Compare the complementary CFF desktop families and static CFF web kits.

Pass one or more ZIPs or extracted directories. Each format must cover the
whole reference repertoire at each weight and slant. The stock file_size
check runs on each actual font. To check existing Universal reports as well,
pass --reports DIR and --tested DIR with the exact desktop inputs used.
"""

import argparse
import hashlib
import json
import sys
from collections import Counter
from functools import partial
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import uharfbuzz as hb
from fontbakery.codetesting import CheckTester
from fontTools.ttLib import TTFont
from fontTools.unicodedata import ot_tags_from_script

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from check import ROOT, SIGNS, check_bashkir, check_currency, load_font, require
from check_bashkir import drawing
from check_multilingual_fontbakery import validate
from check_multilingual_spacing import EXTENDED, SAMPLES
from check_webfonts import normalize_head
from metadata import WEIGHTS, static_name, style
from multilingual_web import GROUPS, languages


FAMILIES = ("Sora Text", "Sora Inner Asia")
STYLES = [(w, i) for w in WEIGHTS for i in (False, True)]
LIMIT = 1024 ** 2


def inventory(packages, scratch):
    """Read only the actual fonts. Never extract archive paths verbatim."""
    files = {}

    def include(name, size, read):
        if Path(name).suffix.lower() not in {".otf", ".ttf", ".woff2", ".woff", ".ttc", ".otc"}:
            return
        require(name not in files, f"Duplicate filename {name}")
        require(size <= LIMIT, f"{name} exceeds 1 MiB ({size:,} bytes)")
        path = scratch / name
        path.write_bytes(read())
        files[name] = path

    for package in packages:
        if package.is_dir():
            for path in package.rglob("*"):
                if path.is_file():
                    include(path.name, path.stat().st_size, path.read_bytes)
        else:
            with ZipFile(package) as archive:
                manifest = []
                entries = archive.namelist()
                require(len(entries) == len(set(entries)), f"Duplicate members in {package.name}")
                has_manifest = "SHA256SUMS" in entries
                for entry in archive.infolist():
                    if entry.is_dir() or entry.filename == "SHA256SUMS":
                        continue
                    include(Path(entry.filename).name, entry.file_size, partial(archive.read, entry))
                    if has_manifest:
                        with archive.open(entry) as stream:
                            digest = hashlib.file_digest(stream, "sha256").hexdigest()
                        manifest.append(f"{digest}  {entry.filename}")
                if has_manifest:
                    expected = archive.read("SHA256SUMS").decode("utf-8").splitlines()
                    require(sorted(manifest) == sorted(expected), f"Manifest differs in {package.name}")
    require(files, "No CFF fonts found")
    return files


def editions(files):
    """Reject extra faces and partially missing families, even at just one weight."""
    found = {}
    expected = set()
    for extension, families in (("otf", FAMILIES), ("woff2", FAMILIES), ("woff2", ("Sora",))):
        names = {static_name(w, i, f) + "." + extension for w, i in STYLES for f in families}
        if files.keys() & names:
            require(names <= files.keys(), f"Missing files {sorted(names - files.keys())}")
            expected.update(names)
            found[(extension, families)] = names
    require(files.keys() == expected, f"Unexpected fonts {sorted(files.keys() - expected)}")
    return found


def verify_reports(files, reports, tested):
    """Use the project's pinned stock profile verifier, with zero warnings permitted."""
    results = {}
    for family in FAMILIES:
        stem = family.replace(" ", "")
        paths = [tested / stem / (static_name(w, i, family) + ".otf") for w, i in STYLES]
        for path in paths:
            require(path.name in files and files[path.name].read_bytes() == path.read_bytes(),
                    f"{path.name} differs from the tested desktop input")
        # For a parallel run the per-font and family invocations together
        # must contain exactly the same checks as a single Universal run.
        parts = [(stem, paths)]
        if any((reports / f"{p.name}.json").exists() for p in paths):
            parts.extend((p.name, [p]) for p in paths)
        sections, totals = [], Counter()
        for part, inputs in parts:
            report = json.loads((reports / f"{part}.json").read_text(encoding="utf-8"))
            manifest = reports / f"{part}.sha256"
            if len(parts) > 1 or manifest.exists():
                hashes = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in inputs]
                require(sorted(manifest.read_text(encoding="utf-8").splitlines()) == sorted(hashes),
                        f"Font inputs changed for {part}")
            statuses = Counter(c["result"] for s in report["sections"] for c in s["checks"])
            require(statuses == Counter(report["result"]), f"Incomplete report {part}")
            sections.extend(report["sections"])
            totals.update(statuses)
        counts = validate({"sections": sections, "result": totals}, paths)
        require(not counts["WARN"], f"Stock Universal warnings for {family}")
        results[family] = dict(counts)
    return results


def check_names(font, original, family, weight, italic):
    # Windows' legacy family/style pair must also distinguish the two editions.
    legacy = family if weight in (400, 700) else family + " " + WEIGHTS[weight]
    ps = static_name(weight, italic, family)
    prefix = original["name"].getDebugName(3).rsplit(";", 1)[0]
    expected = {1: legacy, 2: style(700 if weight == 700 else 400, italic),
                3: prefix + ";" + ps, 4: family + " " + style(weight, italic), 6: ps}
    for key in (5, 8, 9, 13, 14):
        expected[key] = original["name"].getDebugName(key)
    for key, value in expected.items():
        record = font["name"].getName(key, 3, 1, 0x409)
        require(record and record.toUnicode() == value, f"{ps} Windows name ID {key} should be {value!r}")
    require(font["name"].getBestFamilyName() == family
            and font["name"].getBestSubFamilyName() == style(weight, italic), f"{ps} typographic names")
    require(font["CFF "].cff.fontNames == [ps], f"{ps} CFF name")
    # The widest sign in the complete family may belong to another subset.
    maximum = max(w for w, _ in font["hmtx"].metrics.values())
    require(font["hhea"].advanceWidthMax == maximum, f"{ps} hhea.advanceWidthMax should be {maximum}")
    for tag, attrs in (("OS/2", ("usWeightClass", "fsSelection", "fsType", "achVendID",
                                "sTypoAscender", "sTypoDescender", "sTypoLineGap")),
                       ("head", ("macStyle", "unitsPerEm")), ("hhea", ("ascent", "descent", "lineGap"))):
        for attr in attrs:
            require(getattr(font[tag], attr) == getattr(original[tag], attr), f"{ps} changed {tag}.{attr}")


def check_coverage(font, source, candidate, reference, family):
    cmap = font.getBestCmap()
    require(set(candidate.face.unicodes) == cmap.keys()
            and cmap.items() <= source.getBestCmap().items(), "Changed character mappings")
    bmp = {cp: glyph for cp, glyph in cmap.items() if cp <= 0xFFFF}
    for encoding, expected in ((1, bmp), (10, cmap)):
        table = font["cmap"].getcmap(3, encoding)
        require(table and table.cmap == expected, f"Inconsistent Windows cmap 3/{encoding}")
    scripts = set(source["meta"].data["slng"].split(", "))
    require(len(scripts) == 19, "Incomplete reference script list")
    if family == "Sora Text":
        scripts -= {"Mong", "Tibt"}
    elif family == "Sora Inner Asia":
        scripts = {"Latn", "Cyrl", "Armn", "Mong", "Tibt"}
    require(set(font["meta"].data["slng"].split(", ")) == scripts, f"Wrong scripts for {family}")
    tags = {"DFLT"} | {tag for script in scripts for tag in ot_tags_from_script(script)}
    require(languages(candidate.face, tags) == languages(reference.face, tags),
            f"Lost language records in {family}")
    return set(cmap)


def compare_tables(font, source, name):
    """A losslessly encoded CFF webfont should have the same sfnt tables."""
    require(set(font.reader.keys()) == set(source.reader.keys()), f"{name} changed table set")
    for tag in source.reader.keys():
        a, b = font.reader[tag], source.reader[tag]
        if tag == "head":
            a, b = normalize_head(a), normalize_head(b)
        require(a == b, f"{name} changed {tag} data")


def reachable(font, order):
    # Query all code points and all features *together* on the complete
    # original. This catches lost cross-script dependencies at split points.
    request = hb.SubsetInput()
    request.unicode_set.update(font.face.unicodes)
    for tags in (request.layout_feature_tag_set, request.layout_script_tag_set):
        tags.clear()
        tags.invert()
    plan = hb.SubsetPlan(font.face, request)
    return {order[gid] for gid in plan.old_to_new_glyph_mapping.keys()}


def probes():
    for script, lang, _, *words in SAMPLES + EXTENDED:
        for word in words:
            yield script, lang, word, {}
    for _, words in GROUPS.values():
        for lang, word in words:
            yield None, lang, word, {}
    yield "Cyrl", "ba", "Башҡорт теле, йондоҙ, ҡыҫҡа", {}
    yield "Cyrl", "ba", "–Ғ —Ғ", {"case": True}
    for tabular in (False, True):
        yield "Latn", "en", "0123456789" + SIGNS, {"tnum": tabular}


def run(font, script, lang, text, features, direction):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = lang
    if script:
        buf.script = script
    if direction:
        buf.direction = direction
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    # Subsets renumber glyphs. Their names, paths and positions must still agree.
    return [(font.get_glyph_name(i.codepoint), i.cluster, p.x_advance, p.y_advance,
             p.x_offset, p.y_offset) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def compare_face(path, family, weight, italic, source, reference, seen):
    name = path.name
    web = path.suffix == ".woff2"
    candidate = load_font(path)  # Includes OTS. Shape the decompressed web copy.
    with TTFont(path, lazy=True) as font:
        require("CFF " in font and "fvar" not in font and font.flavor == ("woff2" if web else None),
                f"{name} is not a static CFF in the expected format")
        check_names(font, source, family, weight, italic)
        if family == "Sora":
            compare_tables(font, source, name)
        codes = check_coverage(font, source, candidate, reference, family)
        order = font.getGlyphOrder()
        require(len(set(order)) == len(order) == candidate.face.glyph_count, f"Bad glyph count in {name}")
        for gid, glyph in enumerate(order):
            require(glyph in source["hmtx"].metrics and font["hmtx"][glyph] == source["hmtx"][glyph],
                    f"{name} changed metrics for {glyph}")
            src = source.getGlyphID(glyph)
            require(candidate.get_glyph_name(gid) == glyph and drawing(reference, src) == drawing(candidate, gid),
                    f"{name} changed outline for {glyph}")
        check_bashkir(candidate)
        check_currency(candidate)
        count = 0
        for script, lang, text, features in probes():
            if not set(map(ord, text)) <= codes:
                continue
            for direction in (("ltr", "ttb") if lang in ("mn", "mnc") else (None,)):
                args = script, lang, text, features, direction
                expected = run(reference, *args)
                require(expected and all(g != ".notdef" for g, *_ in expected)
                        and run(candidate, *args) == expected,
                        f"{name} changed shaping for {lang} {text!r} {direction or 'auto'} {features}")
                count += 1
            seen.add((script, lang, text, tuple(features.items())))
    return codes, set(order), count


def verify(files, reference):
    summary = {}
    size_check = CheckTester("file_size")
    for ext, families in editions(files):
        label = f"{ext} {' + '.join(families)}"
        totals = Counter()
        repertoires = {}
        for weight, italic in STYLES:
            original = reference / "otf" / (static_name(weight, italic) + ".otf")
            baseline = hb.Font(hb.Face(original.read_bytes()))
            codes, glyphs, seen = set(), set(), set()
            with TTFont(original, lazy=True) as source:
                required = reachable(baseline, source.getGlyphOrder())
                for family in families:
                    path = files[static_name(weight, italic, family) + "." + ext]
                    result, = size_check([str(path)])
                    require(result.status.name == "PASS", f"{path.name} failed stock file_size")
                    current, names, runs = compare_face(path, family, weight, italic, source, baseline, seen)
                    require(current == repertoires.setdefault(family, current),
                            f"{path.name} character coverage differs across styles")
                    codes.update(current)
                    glyphs.update(names)
                    totals.update(files=1, outlines=len(names), mappings=len(current), runs=runs)
                require(len(codes) == 4349 and codes == source.getBestCmap().keys(),
                        f"{original.name} incomplete {label} character coverage")
                require(required <= glyphs, f"{original.name} lost usable glyphs {sorted(required - glyphs)[:8]}")
                for sc, lang, text, features in probes():
                    require((sc, lang, text, tuple(features.items())) in seen,
                            f"{original.name} split a {lang} run {text!r}")
                totals.update(styles=1, reachable=len(required), unretained=len(source.getGlyphOrder()) - len(glyphs))
            print(f"{label} {original.stem} matched {len(codes):,} characters and {len(glyphs):,} glyphs",
                  flush=True)
        summary[label] = {**totals, "characters_per_face": {k: len(v) for k, v in repertoires.items()}}
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packages", type=Path, nargs="+")
    parser.add_argument("--reference", type=Path, default=ROOT / "fonts")
    parser.add_argument("--reports", type=Path, help="Folder with SoraText.json and SoraInnerAsia.json")
    parser.add_argument("--tested", type=Path, help="OTF root containing the two tested family folders")
    parser.add_argument("--combined", action="store_true", help="Require both split desktop and full web faces")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    require(bool(args.reports) == bool(args.tested), "Specify --reports and --tested together")
    with TemporaryDirectory() as temp:
        files = inventory(args.packages, Path(temp))
        if args.combined:
            require({("otf", FAMILIES), ("woff2", ("Sora",))} <= editions(files).keys(),
                    "Expected both complementary desktop and complete web editions")
        results = {"fontbakery": version("fontbakery"), "universal": None}
        if args.reports:
            results["universal"] = verify_reports(files, args.reports, args.tested)
        results["comparisons"] = verify(files, args.reference)
        results["stock_file_size_passes"] = len(files)
        results["largest_bytes"] = max(path.stat().st_size for path in files.values())
        print(json.dumps(results, ensure_ascii=False, indent=2))
        if args.json:
            results["sha256"] = {n: hashlib.sha256(p.read_bytes()).hexdigest() for n, p in sorted(files.items())}
            sources = [args.reference / "otf" / (static_name(w, i) + ".otf") for w, i in STYLES]
            results["reference_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
            args.json.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
