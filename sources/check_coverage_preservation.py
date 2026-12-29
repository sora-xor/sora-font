"""Verify the 2.201 mappings and nominal advances against the archived 2.200 release."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import uharfbuzz as hb

from build_coverage import KIT, ROOT
from check import files, load_font, require

BASE = ROOT / "output/Sora-2.200"
ADDED = set(map(ord, "ƟǏǐǑǒɵ"))
# Independent targets for the three masters. Both signs keep the right
# bearing and add 310, 322 and 366 units on the left. Compare the rounded
# final advances, since rounding a difference can introduce a unit of error.
SIGNS = {0xA838: (595, 650, 756), 0xA839: (638, 677, 752)}
WEIGHTS = range(100, 801)


def expected(sign, weight, variable):
    thin, regular, heavy = SIGNS[sign]
    # Variable fonts interpolate in normalized F2DOT14. The corresponding
    # static files are produced directly at their designspace coordinates.
    if variable is not None:
        position, = variable.get_var_coords_normalized()
    else:
        position = (weight - 400) / (300 if weight < 400 else 400)
    endpoint = thin if weight < 400 else heavy
    return int(regular + abs(position) * (endpoint - regular) + .5)


def compare(before, after, weight, label):
    old = set(before.face.unicodes)
    new = set(after.face.unicodes)
    require(len(old) == 5750 and new == old | ADDED and len(new) == 5756, f"{label}: unexpected repertoire")
    require(before.face.upem == after.face.upem == 1000, f"{label}: changed em")
    # Use each file's own Unicode mapping. New glyphs can shift IDs.
    pairs = [(cp, before.get_nominal_glyph(cp), after.get_nominal_glyph(cp)) for cp in sorted(old)]
    require(all(a and b for _, a, b in pairs), f"{label}: missing nominal glyph")
    original = before.get_glyph_h_advance
    revised = after.get_glyph_h_advance
    weights = [weight] if weight else WEIGHTS
    for w in weights:
        if not weight:
            before.set_variations({"wght": w})
            after.set_variations({"wght": w})
            require(before.get_var_coords_normalized() == after.get_var_coords_normalized(),
                    f"{label}: changed normalized weight at {w}")
        for cp, a, b in pairs:
            first, second = original(a), revised(b)
            if cp in SIGNS:
                target = expected(cp, w, None if weight else after)
                require(second == target and second > first,
                        f"{label}: U+{cp:04X} at {w} expected {target}, got {second}")
            elif first != second:
                raise ValueError(f"{label}: U+{cp:04X} at {w} changed from {first} to {second}")
    return dict(weights=len(weights), unchanged=(len(old) - len(SIGNS)) * len(weights),
                corrected=len(SIGNS) * len(weights))


def check(kit, variable_only):
    manifest = {name: value for value, name in
                (row.split("  ", 1) for row in (BASE / "SHA256SUMS").read_text().splitlines())}
    results = {}
    for file, _, weight in files(variable_only):
        relative = "fonts/" + file.as_posix()
        source = BASE / relative
        path = kit / relative
        require(sha256(source.read_bytes()).hexdigest() == manifest[relative],
                f"Changed 2.200 reference file {relative}")
        row = compare(load_font(source), load_font(path), weight, relative)
        results[relative] = dict(reference_sha256=manifest[relative], sha256=sha256(path.read_bytes()).hexdigest(),
                                 **row)
    totals = {key: sum(r[key] for r in results.values()) for key in ("unchanged", "corrected")}
    return dict(reference=BASE.name, release=kit.name, harfbuzz=hb.version_string(),
                scope="Nominal horizontal advances per mapped code point, before shaping.",
                variable_weights=[WEIGHTS.start, WEIGHTS.stop - 1], step=1, units_per_em=1000,
                previous_codepoints=5750, added=[f"U+{cp:04X}" for cp in sorted(ADDED)],
                corrected_masters=[100, 400, 800],
                corrected_advances={f"U+{cp:04X}": values for cp, values in SIGNS.items()},
                comparisons=sum(totals.values()), **totals, unexpected_changes=0, files=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=KIT)
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = check(args.kit, args.variable_only)
    if args.report is None and not args.variable_only and args.kit == KIT:
        args.report = ROOT / "output" / (KIT.name + "-QA") / "Preservation.json"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{report['comparisons']:,} nominal advances checked in {len(report['files'])} files. "
          f"{report['unchanged']:,} unchanged and {report['corrected']:,} corrected sign advances.")


if __name__ == "__main__":
    main()
