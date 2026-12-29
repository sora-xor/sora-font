"""Audit original HVAR records and every appended glyph's fitted advance."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from build_coverage import KIT, ROOT, WORK
from check import load_font, require
from extensions.coverage_figures import CELL
from extensions.script_sources import SCRIPTS
from metadata import variable_name


WEIGHTS = [100, 150, 200, 250, 300, 350, 375, 400, 450, 500, 550, 575, 600, 625, 650, 700, 750, 800]
SWEEP = range(100, 801)
ONE = 1 << 14
SUPPORTS = ((-1, -1, 0), (0, 1, 1))


def coordinate(weight):
    """Normalize the 100/400/800 weight axis to 16.16, then F2DOT14."""
    span = 300 if weight < 400 else 400
    fixed = ((weight - 400) * 65536 + span // 2) // span
    return (fixed + 2) // 4


def deltas(hvar, name):
    """Read a stored advance in terms of the variation regions, independent of layout."""
    index = hvar.AdvWidthMap.mapping[name]
    record = hvar.VarStore.VarData[index >> 16]
    return {region: delta for region, delta in zip(record.VarRegionIndex, record.Item[index & 0xffff], strict=True)
            if delta}


def fitted_records(paths, added):
    """Derive the default width and two endpoint deltas without using the merged HVAR."""
    records = []
    with ExitStack() as stack:
        sources = {tag: stack.enter_context(TTFont(path, lazy=True)) for tag, path in paths.items()}
        for tag, src in sources.items():
            require("HVAR" not in src, f"{tag}: expected fitted source with phantom metrics")
        for name in added:
            if name.endswith(".tnum"):
                records.append((CELL, 0, 0))
                continue
            tag, number = name.split(".")
            src = sources[tag]
            glyph = src.getGlyphName(int(number))
            changes = [0, 0]
            for var in src["gvar"].variations[glyph]:
                require(set(var.axes) == {"wght"} and var.axes["wght"] in SUPPORTS,
                        f"{name}: unexpected fitted variation support")
                left, right = var.coordinates[-4:-2]
                changes[SUPPORTS.index(var.axes["wght"])] += (right or (0, 0))[0] - (left or (0, 0))[0]
            records.append((src["hmtx"][glyph][0], *changes))
    return records


def check_records(base, font, added, records, filename):
    """Check the origin and slopes, so even sub-unit differences fail."""
    before, after = base["HVAR"].table, font["HVAR"].table
    old = base.getGlyphOrder()
    require(font.getGlyphOrder() == old + added, f"{filename}: glyph order changed")
    require(len(after.AdvWidthMap.mapping) == len(old) + len(added), f"{filename}: incomplete HVAR")
    require(before.VarStore.VarRegionList == after.VarStore.VarRegionList, "Different HVAR regions")
    regions = after.VarStore.VarRegionList.Region
    supports = []
    for region in regions:
        axis, = region.VarRegionAxis
        supports.append((axis.StartCoord, axis.PeakCoord, axis.EndCoord))
    require(sorted(supports) == list(SUPPORTS), f"{filename}: unexpected advance regions")
    for name in old:
        require(base["hmtx"][name][0] == font["hmtx"][name][0] and deltas(before, name) == deltas(after, name),
                f"{filename}: changed original advance record for {name}")
    for name, record in zip(added, records, strict=True):
        stored = deltas(after, name)
        actual = (font["hmtx"][name][0], *(stored.get(supports.index(s), 0) for s in SUPPORTS))
        require(actual == record, f"{filename}: {name} HVAR and hmtx give {actual}, expected {record}")


def sweep(files, refs, start, added, records):
    """Require exact released widths and separately measure phantom-only engine rounding."""
    ttf, web = (load_font(path) for path in files)
    sources = []
    for name in added:
        if name.endswith(".tnum"):
            sources.append((None, CELL))
        else:
            tag, number = name.split(".")
            sources.append((refs[tag].get_glyph_h_advance, int(number)))
    differences = []
    for weight in SWEEP:
        pos = coordinate(weight)
        for face in (ttf, web, *refs.values()):
            face.set_variations({"wght": weight})
            require(face.get_var_coords_normalized() == [pos / ONE], f"Unexpected coordinate at {weight}")
        # The two linear regions meet at Regular. Keep the entire width in
        # integer numerator units until the final round to a design unit.
        for gid, (name, (default, thin, heavy), (source, index)) in enumerate(
                zip(added, records, sources, strict=True), start=start):
            numerator = default * ONE + (-pos * thin if pos < 0 else pos * heavy)
            expected = (numerator + ONE // 2) // ONE
            actual = ttf.get_glyph_h_advance(gid)
            decoded = web.get_glyph_h_advance(gid)
            if actual != expected or decoded != expected:
                raise ValueError(f"{files[0].name} {name} at {weight}: TTF {actual}, WOFF2 {decoded}, "
                                 f"expected {numerator}/{ONE} rounded to {expected}")
            phantom = source(index) if source else index
            if phantom != expected:
                # Preserve the original 18 direct checks as a strict regression gate.
                require(weight not in WEIGHTS, f"{name} at {weight}: fitted {phantom}, released {actual}")
                differences.append(dict(weight=weight, glyph=name, gid=gid, normalized_numerator=pos,
                                        advance_numerator=numerator, rounded=expected, fitted_phantom=phantom))
    return dict(first_weight=SWEEP.start, last_weight=SWEEP.stop - 1, weight_count=len(SWEEP),
                denominator=ONE, harfbuzz=hb.version_string(), fitted_phantom_differences=differences,
                formats={path.suffix[1:]: dict(sha256=sha256(path.read_bytes()).hexdigest(),
                                              added_hvar_records=len(added),
                                              exact_advance_checks=len(added) * len(SWEEP),
                                              mismatches=0) for path in files})


def inspect(fonts, work, italic):
    filename = variable_name(italic) + ".ttf"
    stage = work / "stage" / "variable" / filename
    path = fonts / "variable" / filename
    web = fonts / "woff2" / path.with_suffix(".woff2").name
    sources = {tag: work / "fit" / (tag + ("-Italic" if italic else "") + ".ttf") for tag in SCRIPTS}
    with TTFont(stage, lazy=True) as base, TTFont(path, lazy=True) as font, TTFont(web, lazy=True) as decoded:
        old = base.getGlyphOrder()
        added = font.getGlyphOrder()[len(old):]
        records = fitted_records(sources, added)
        check_records(base, font, added, records, filename)
        check_records(base, decoded, added, records, web.name)
    refs = {tag: hb.Font(hb.Face(p.read_bytes())) for tag, p in sources.items()}
    exhaustive = sweep((path, web), refs, len(old), added, records)
    return {"sha256": sha256(path.read_bytes()).hexdigest(), "original_advance_records": len(old),
            "added_glyphs": len(added), "fitted_width_comparisons": len(added) * len(WEIGHTS),
            "weights": WEIGHTS, "exhaustive": exhaustive}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--fonts", type=Path, default=KIT / "fonts")
    parser.add_argument("--report", type=Path, default=ROOT / "output" / (KIT.name + "-QA") / "Advances.json")
    args = parser.parse_args()
    report = {variable_name(slant) + ".ttf": inspect(args.fonts, args.work, slant) for slant in (False, True)}
    args.report.parent.mkdir(exist_ok=True, parents=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Matched {sum(row['fitted_width_comparisons'] for row in report.values()):,} fitted widths.")
    checks = [r["exhaustive"] for r in report.values()]
    total = sum(f["exact_advance_checks"] for c in checks for f in c["formats"].values())
    diagnostics = sum(len(c["fitted_phantom_differences"]) for c in checks)
    print(f"Matched {total:,} exact TTF and WOFF2 widths at {len(SWEEP)} weights. "
          f"Recorded {diagnostics} phantom-only differences.")


if __name__ == "__main__":
    main()
