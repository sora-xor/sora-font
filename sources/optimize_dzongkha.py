"""Make smaller extended variable TTFs by sharing exact outline runs."""

import argparse
from collections import Counter, defaultdict
from io import BytesIO
from pathlib import Path
from string import ascii_letters
from tempfile import TemporaryDirectory

import ots
from check import require
from extensions.dzongkha_packing import compact_gvar, pack_graph, positioning_graph
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import (
    OVERLAP_COMPOUND,
    USE_MY_METRICS,
    Glyph,
    GlyphComponent,
    GlyphCoordinates,
    flagOverlapSimple,
)
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.iup import iup_delta
from metadata import variable_name

ZERO = (0, 0)
REGIONS = ((-1, -1, 0), (0, 1, 1))


def index_contours(font):
    """Include both raw delta streams and their IUP masks in contour identity."""
    ids = {}
    runs = {}
    glyf = font["glyf"]
    gvar = font["gvar"].variations
    for name in font.getGlyphOrder():
        if not name.startswith(("uni0F", "u0F")):
            continue
        g = glyf[name]
        if g.numberOfContours < 1 or g.program.getBytecode():
            continue
        a, b = gvar[name]
        if [a.axes, b.axes] != [{"wght": region} for region in REGIONS]:
            raise ValueError(name)
        seq = []
        start = 0
        for end in g.endPtsOfContours:
            pts = slice(start, end + 1)
            # Overlap is a whole-glyph flag, applied once per output glyph.
            piece = (
                bytes(v & ~flagOverlapSimple for v in g.flags[pts]),
                tuple(g.coordinates[pts]),
                tuple(a.coordinates[pts]),
                tuple(b.coordinates[pts]),
            )
            seq.append(ids.setdefault(piece, len(ids)))
            start = end + 1
        runs[name] = tuple(seq)
    return list(ids), runs


def partition(pieces, runs):
    """Choose non-overlapping runs while charging the costs of one shared copy."""
    lengths = [len(p[0]) for p in pieces]
    candidates = Counter()
    for seq in runs.values():
        candidates.update(seq[i:j] for j in range(1, len(seq) + 1) for i in range(j))
    costs = {s: sum(7 * lengths[c] + 2 for c in s) for s in candidates}
    # Charge 7 bytes per variable point, 2 per endpoint, 8 per
    # component, and 62 per auxiliary glyph. These are cost estimates,
    # never tolerances. Reprice each run using its actual usage.
    for _ in range(12):
        shares = {}
        for glyph, seq in runs.items():
            choices = [(0, [])]
            for stop in range(1, len(seq) + 1):
                best = (float("inf"), [])
                for start, (price, prior) in enumerate(choices):
                    span = seq[start:stop]
                    total = price + 8 + (62 + costs[span]) / max(1, candidates[span])
                    if total < best[0]:
                        best = total, prior + [span]
                choices.append(best)
            if choices[-1][0] < costs[seq] - 4:
                shares[glyph] = choices[-1][1]
        current = Counter(span for spans in shares.values() for span in spans)
        if current == candidates:
            break
        candidates = current
    return shares


def variations(gvar, name, data):
    # Only discard tuples consisting entirely of zero or unreferenced points.
    gvar[name] = [
        TupleVariation({"wght": region}, stream)
        for region, stream in zip(REGIONS, data)
        if any(pt is not None and pt != ZERO for pt in stream)
    ]


def assign_metrics(font, parents):
    """Set USE_MY_METRICS on a child with the exact parent width function.

    Without this, FreeType can round composite advances differently by 1/64
    pixel. Keep the original parent phantoms for readers that use them.
    """
    glyf = font["glyf"]
    widths = font["hmtx"].metrics
    mapping = font["HVAR"].table.AdvWidthMap.mapping
    gvar = font["gvar"].variations
    users = defaultdict(Counter)
    metrics = {}
    for name in parents:
        key = (
            widths[name][0],
            mapping[name],
            tuple((v.axes["wght"], tuple(pt or ZERO for pt in v.coordinates[-4:])) for v in gvar[name]),
        )
        metrics[name] = key
        for component in glyf[name].components:
            users[component.glyphName][key] += 1

    assigned = {}
    for name in sorted(parents, key=lambda n: len(glyf[n].components)):
        key = metrics[name]
        options = [c for c in glyf[name].components if assigned.get(c.glyphName, key) == key]
        if not options:
            raise ValueError(f"No compatible metric component for {name}")

        def priority(c, key=key):
            part = c.glyphName
            return (part not in assigned, len(users[part]), -users[part][key])

        owner = min(options, key=priority)
        owner.flags |= USE_MY_METRICS
        part = owner.glyphName
        if part in assigned:
            continue
        assigned[part] = key
        width, mapping[part], deltas = key
        widths[part] = width, glyf[part].xMin
        phantom = dict(deltas)
        coords = {v.axes["wght"]: v.coordinates[:-4] for v in gvar[part]}
        size = len(glyf[part].coordinates)
        variations(
            gvar, part, [coords.get(r, [None] * size) + list(phantom.get(r, [ZERO] * 4)) for r in REGIONS]
        )
    return assigned


def order_parts(font, names, assigned):
    """Keep the original average width and bearing limits.

    Parts that never supply metrics have no standalone advance requirements.
    Give these a common width so hmtx and HVAR can share their final records.
    """
    metrics = font["hmtx"].metrics
    avg = font["OS/2"].xAvgCharWidth
    min_right = font["hhea"].minRightSideBearing
    unused = {n for n in names if n not in assigned}
    fixed = [w for n, (w, _) in metrics.items() if w and n not in unused]
    budget = avg * (len(fixed) + len(unused)) - sum(fixed)
    floor = {n: max(1, font["glyf"][n].xMax + min_right) for n in unused}
    require(unused, "No free components for matching the average advance")
    width = round(budget / len(unused))
    while True:
        exceptional = [v for v in floor.values() if v > width]
        common = len(unused) - len(exceptional)
        if not common:
            raise ValueError("No component widths compatible with the original line metrics")
        revised = round((budget - sum(exceptional)) / common)
        if width == revised:
            break
        width = revised
    for n in unused:
        metrics[n] = (max(width, floor[n]), metrics[n][1])
    return sorted(names, key=lambda n: (n in unused, floor.get(n, 0) <= width))


def share(font):
    pieces, runs = index_contours(font)
    factor = partition(pieces, runs)
    glyf = font["glyf"]
    gvar = font["gvar"].variations
    metrics = font["hmtx"].metrics
    hvar = font["HVAR"].table
    static = next(
        (i << 16) | j
        for i, block in enumerate(hvar.VarStore.VarData)
        for j, row in enumerate(block.Item)
        if not any(row)
    )
    original = list(font.getGlyphOrder())
    names = {}
    for name, spans in factor.items():
        parent = Glyph()
        parent.numberOfContours = -1
        parent.components = []
        for span in spans:
            if span not in names:
                row, col = divmod(len(names), len(ascii_letters))
                require(row < len(ascii_letters), "Too many generated components")
                child = "dz" + ascii_letters[row] + ascii_letters[col]
                if child in glyf:
                    raise ValueError(child)
                names[span] = child
                g = Glyph()
                g.program = Program()
                g.numberOfContours = len(span)
                g.flags = bytearray()
                g.coordinates = GlyphCoordinates()
                g.endPtsOfContours = []
                layers = [[], []]
                for k in span:
                    flags, coords, light, heavy = pieces[k]
                    g.flags.extend(flags)
                    g.coordinates.extend(coords)
                    g.endPtsOfContours.append(len(g.flags) - 1)
                    layers[0].extend(light)
                    layers[1].extend(heavy)
                g.flags[0] |= flagOverlapSimple
                g.recalcBounds(glyf)
                glyf[child] = g
                metrics[child] = (font["head"].unitsPerEm, g.xMin)
                hvar.AdvWidthMap.mapping[child] = static
                variations(gvar, child, [layer + [ZERO] * 4 for layer in layers])
            component = GlyphComponent()
            component.glyphName = names[span]
            component.flags = 0
            component.x = component.y = 0
            parent.components.append(component)
        parent.components[0].flags = OVERLAP_COMPOUND
        glyf[name] = parent
        variations(gvar, name, [[ZERO] * len(spans) + list(v.coordinates[-4:]) for v in gvar[name]])
    assigned = assign_metrics(font, factor)
    font.setGlyphOrder(original + order_parts(font, names.values(), assigned))


def streams(font, name):
    return {v.axes["wght"]: v.coordinates for v in font["gvar"].variations[name]}


def verify_parent(src, dst, name):
    """Match the original points in order, with both exact interpolation masks."""
    before, after = src["glyf"][name], dst["glyf"][name]
    a, ends_a, flags_a = before.getCoordinates(src["glyf"])
    b, ends_b, flags_b = after.getCoordinates(dst["glyf"])
    require(a == b and ends_a == ends_b, f"Changed outline in {name}")
    require([i & 1 for i in flags_a] == [i & 1 for i in flags_b], f"Changed point type in {name}")
    require(after.components[0].flags & OVERLAP_COMPOUND, f"Missing overlap flag in {name}")
    (owner,) = (c.glyphName for c in after.components if c.flags & USE_MY_METRICS)
    require(
        dst["hmtx"][owner] == (src["hmtx"][name][0], dst["glyf"][owner].xMin), f"Changed advance in {name}"
    )
    mapping = dst["HVAR"].table.AdvWidthMap.mapping
    require(mapping[owner] == mapping[name], f"Changed variable advance in {name}")
    for region, raw in streams(src, name).items():
        for glyph in (name, owner):
            expected = [d or ZERO for d in raw[-4:]]
            actual = streams(dst, glyph).get(region, [ZERO] * 4)
            require(expected == [d or ZERO for d in actual[-4:]], f"Changed phantom points in {name}")
            if glyph == name:
                require(not any(d and d != ZERO for d in actual[:-4]), f"Moving parts in {name}")
        start = 0
        for c in after.components:
            require(c.x == c.y == 0 and not hasattr(c, "transform"), f"Transformed part in {name}")
            part = c.glyphName
            size = len(dst["glyf"][part].coordinates)
            expect = raw[start : start + size]
            have = streams(dst, part).get(region, [ZERO] * (size + 4))[:-4]
            # A missing all-zero tuple is equivalent to an explicit zero tuple.
            if expect != have:
                require(not any(d and d != ZERO for d in expect + have), f"Changed deltas in {name}")
            start += size
    return len(a)


def verify(source, destination):
    """Verify the saved font, including the full decoded positioning graph."""
    with TTFont(source, lazy=True) as src, TTFont(destination, lazy=True, checkChecksums=2) as dst:
        names = src.getGlyphOrder()
        require(dst.getGlyphOrder()[: len(names)] == names, "Changed glyph names or IDs")
        require(set(src.keys()) == set(dst.keys()), "Table inventory changed")
        rewritten = {"head", "hhea", "maxp", "hmtx", "loca", "glyf", "post", "GPOS", "HVAR", "gvar"}
        for tag in set(src.reader.keys()) - rewritten:
            require(src.reader[tag] == dst.reader[tag], f"Changed {tag} table")
        for tag, start, end in (("head", 8, 12), ("hhea", 34, 36)):
            a, b = src.reader[tag], dst.reader[tag]
            require(a[:start] + a[end:] == b[:start] + b[end:], f"Changed {tag} metrics")
        require(positioning_graph(src) == positioning_graph(dst), "Changed GPOS rules")
        old_hvar, new_hvar = src["HVAR"].table, dst["HVAR"].table
        require(old_hvar.VarStore == new_hvar.VarStore, "Changed HVAR deltas")
        require(dst["OS/2"].recalcAvgCharWidth(dst) == src["OS/2"].xAvgCharWidth, "Changed mean width")
        changed = points = 0
        for name in names:
            require(src["hmtx"][name] == dst["hmtx"][name], f"Changed metrics in {name}")
            require(
                old_hvar.AdvWidthMap.mapping[name] == new_hvar.AdvWidthMap.mapping[name],
                f"Changed HVAR mapping for {name}",
            )
            a, b = src["glyf"][name], dst["glyf"][name]
            if not a.isComposite() and b.isComposite():
                points += verify_parent(src, dst, name)
                changed += 1
            else:
                require(a.compile(src["glyf"]) == b.compile(dst["glyf"]), f"Changed {name}")
                require(
                    src["gvar"].variations[name] == dst["gvar"].variations[name],
                    f"Changed weight data in {name}",
                )
        print(
            f"{source.name} preserved {len(names)} glyphs, checked {points:,} points in "
            f"{changed:,} converted glyphs and {len(dst.getGlyphOrder()) - len(names):,} new parts."
        )
    result = ots.sanitize(str(destination), capture_output=True)
    require(result.returncode == 0, result.stderr.decode(errors="replace"))


def verify_omissions(name, coords, old, new):
    """Ensure each newly implicit delta uses only a zero or an endpoint copy.

    Matching interpolated values at the peaks alone is insufficient. A new
    fractional interpolation can round differently between those peaks.
    """
    error = f"Unsafe variation omission in {name}"
    kept = [i for i, pt in enumerate(new) if pt is not None]
    if not kept:
        require(all(pt in (None, ZERO) for pt in old), error)
        return
    for left, right in zip(kept, kept[1:] + [kept[0]]):
        require(old[left] == new[left], error)
        gap = range(left + 1, right if right > left else right + len(old))
        missing = [i % len(old) for i in gap]
        if all(old[i] is None for i in missing):
            continue  # Previously inferred interval with both endpoints intact.
        for i in missing:
            require(old[i] is not None, error)
            for axis in (0, 1):
                lo, hi = sorted((left, right), key=lambda j: coords[j][axis])
                a, b = coords[lo][axis], coords[hi][axis]
                x = coords[i][axis]
                d, e = old[lo][axis], old[hi][axis]
                require(d == e or (a < b and (x <= a or x >= b)), error)
                require(old[i][axis] == (d if x <= a else e), error)


def verify_sparse(src, dst):
    """Check the saved second pass against the verified component build."""
    require(set(src.keys()) == set(dst.keys()), "Table inventory changed")
    for tag in set(src.reader.keys()) - {"gvar"}:
        a, b = src.reader[tag], dst.reader[tag]
        if tag == "head":  # Only checkSumAdjustment can change.
            a, b = a[:8] + a[12:], b[:8] + b[12:]
        require(a == b, f"Unexpected change in {tag} during variation packing")
    changed = tuples = points = 0
    for name in src.getGlyphOrder():
        before, after = src["gvar"].variations[name], dst["gvar"].variations[name]
        require(len(before) == len(after), f"Changed tuple count in {name}")
        changed += before != after
        for v, w in zip(before, after):
            old, new = v.coordinates, w.coordinates
            tuples += 1
            points += len(old)
            require(v.axes == w.axes and len(old) == len(new), f"Changed tuple in {name}")
            if old == new:
                continue
            g = src["glyf"][name]
            count = 0 if g.isComposite() else len(getattr(g, "coordinates", ()))
            require(
                all(a == b or (a == ZERO and b is None) for a, b in zip(old[count:], new[count:])),
                f"Changed component or phantom delta in {name}",
            )
            if count:
                xy = list(g.coordinates) + [ZERO] * 4
                ends = g.endPtsOfContours
                require(iup_delta(old, xy, ends) == iup_delta(new, xy, ends), f"Changed IUP in {name}")
                start = 0
                for last in ends:
                    span = slice(start, last + 1)
                    verify_omissions(name, xy[span], old[span], new[span])
                    start = last + 1
    print(f"Repacked {changed:,} glyphs, verified {points:,} delta pairs across {tuples:,} tuples.")


def compress_variations(path):
    """Keep the first pass intact for verification, including its original IUP masks."""
    original = path.read_bytes()
    with TTFont(BytesIO(original), lazy=True) as src:
        data = compact_gvar(src, sparse=True)
        # Save from a fresh lazy reader so the other tables are copied verbatim.
        with TTFont(BytesIO(original), lazy=True, recalcTimestamp=False, recalcBBoxes=False) as output:
            output["gvar"] = DefaultTable("gvar")
            output["gvar"].data = data
            with path.open("wb") as stream:
                output.save(stream)
        with TTFont(path, lazy=True, checkChecksums=2) as dst:
            verify_sparse(src, dst)
    require(path.stat().st_size <= len(original), "Variation compression increased file size")
    result = ots.sanitize(str(path), capture_output=True)
    require(result.returncode == 0, result.stderr.decode(errors="replace"))


def optimize(source, destination):
    with TTFont(source, lazy=True, recalcTimestamp=False) as font:
        require(font.flavor is None and font.sfntVersion == "\x00\x01\x00\x00", "Expected a native TTF")
        require(
            "uni0F400F90" in font.getGlyphOrder()
            and "uni0F40.dz" in font.getGlyphOrder()
            and not font["glyf"]["uni0F40.dz"].isComposite(),
            "Expected the full, original Dzongkha and Tibetan glyph inventory",
        )
        require(
            (font["hhea"].ascent, font["hhea"].descent) == (1160, -640), "Expected the focused Dzongkha build"
        )
        share(font)
        for tag, data in (("GPOS", pack_graph(*positioning_graph(font))), ("gvar", compact_gvar(font))):
            font[tag] = DefaultTable(tag)
            font[tag].data = data
        font.save(destination)
    verify(source, destination)
    compress_variations(destination)
    old, new = source.stat().st_size, destination.stat().st_size
    require(new < old, f"No size reduction in {source.name}")
    print(
        f"{old:,} to {new:,} bytes, saved {old - new:,}. {'Below' if new < 2**20 else 'At or above'} 1 MiB."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True, help="full --dzongkha build directory")
    parser.add_argument("--output", type=Path, required=True, help="new directory for the optimized pair")
    args = parser.parse_args()
    source, destination = args.fonts / "variable", args.output / "variable"
    if source.resolve() == destination.resolve():
        parser.error("choose an output directory separate from the original")
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination) as temp:
        files = [Path(temp) / (variable_name(italic) + ".ttf") for italic in (False, True)]
        for path in files:
            optimize(source / path.name, path)
        for path in files:
            path.replace(destination / path.name)


if __name__ == "__main__":
    main()
