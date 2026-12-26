"""Repack the two native variable fonts without changing the Tibetan drawings."""

import argparse
from array import array
from collections import Counter, defaultdict
from copy import copy
from functools import cache
from pathlib import Path
from struct import pack_into, unpack_from
from tempfile import TemporaryDirectory

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates, flagOnCurve, flagOverlapSimple
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from fontTools.ttLib.tables.otBase import OTTableWriter
from fontTools.ttLib.tables.TupleVariation import TupleVariation, compileTupleVariationStore

from check import ROOT, check_font, require
from check_tibetan import SEAT_SAMPLES, check_file, deep_samples, shape, source_stacks
from compact_tibetan import compact_stacks, manifest
from metadata import WEIGHTS, variable_name
from extensions.dzongkha_packing import compact_gvar
from optimize_dzongkha import compress_variations, share, verify as verify_components
from positioning_tibetan import compact_positioning


def positioning_graph(font):
    """Get the same deduplicated records and offset fields sent to the HarfBuzz repacker."""
    writer = OTTableWriter(tableTag="GPOS")
    font["GPOS"].table.compile(writer, font)
    writer._doneWriting({}, shareExtension=True)
    tables, links = [], []
    writer._gatherGraphForHarfbuzz(tables, links, {}, 0, [])
    # The writer numbers records from 1, children before parents.
    require(not any(virtual for _, virtual in links), "Unexpected virtual GPOS dependencies")
    records = [b""] + [table.getDataForHarfbuzz() for table in tables]
    edges = [[]] + [fields for fields, _ in links]
    lookup_list = next(i for i, t in enumerate(tables, 1) if t.name == "LookupList")
    lookups = [target for _, _, target in edges[lookup_list]]
    return records, edges, lookups


def pack_positions(records, edges, lookups):
    # Place related mark lookups together so they can share anchor and
    # variation records. Only extension offsets have a 32-bit reach.
    groups = ((16,), (27, 28, 32, 33), (29, 34), (25, 30), (0,))
    bodies = {}
    for group, ids in enumerate(groups):
        for i in ids:
            for _, _, extension in edges[lookups[i]]:
                (_, size, body), = edges[extension]
                require(size == 4, "Tibetan positioning lookups changed")
                bodies[body] = group

    root = len(records) - 1
    last = [0] * len(records)
    for i in range(root, 0, -1):
        for _, size, child in edges[i]:
            require(child < i, "Unordered GPOS dependency")
            last[child] = max(last[child], bodies[child] if size == 4 else last[i])

    # Prefer the last group needing a record. If an earlier group cannot
    # reach it with a 16-bit offset, give that group its own copy and retry.
    copies = defaultdict(set)
    while True:
        active = [set() for _ in groups]
        active[0].add(root)
        links, first = {}, {}
        for i in range(root, 0, -1):
            for group in range(last[i] + 1):
                if i not in active[group]:
                    continue
                targets = links[group, i] = []
                for field, size, child in edges[i]:
                    dest = bodies[child] if size == 4 else min(
                        [last[child]] + [g for g in copies[child] if g >= group])
                    key = dest, child
                    active[dest].add(child)
                    targets.append((field, size, key))
                    if size == 2 and group < dest:
                        first[key] = min(first.get(key, dest), group)

        result = bytearray()
        offsets = {}
        for group, nodes in enumerate(active):
            priority = {}
            for i in sorted(nodes):
                priority[i] = min([first.get((group, i), group)] + [
                    priority[j] for _, _, (g, j) in links[group, i] if g == group])
            for i in sorted(nodes, key=lambda k: (priority[k], -k)):
                offsets[group, i] = len(result)
                result.extend(records[i])

        retry = False
        for key, targets in links.items():
            for field, size, dest in targets:
                distance = offsets[dest] - offsets[key]
                require(distance > 0, "Backward GPOS offset")
                if size == 2 and distance > 65535:
                    require(key[0] < dest[0], "GPOS group exceeds the offset range")
                    copies[dest[1]].add(key[0])
                    retry = True
                else:
                    pack_into(">H" if size == 2 else ">I", result, offsets[key] + field, distance)
        if not retry:
            return bytes(result)


def pack_variations(data):
    """Remove only per-glyph alignment bytes when gvar uses byte offsets."""
    version, axes, _, _, count, flags, base = unpack_from(">IHHIHHI", data)
    if version != 0x10000 or flags != 1:
        return data
    offsets = unpack_from(f">{count + 1}I", data, 20)
    result = bytearray(data[:base])
    for i, (start, end) in enumerate(zip(offsets, offsets[1:])):
        pack_into(">I", result, 20 + 4 * i, len(result) - base)
        if start == end:
            continue
        record = data[base + start:base + end]
        tuples, payload = unpack_from(">HH", record)
        size, header = payload, 4
        for _ in range(tuples & 0xFFF):
            length, tag = unpack_from(">HH", record, header)
            size += length
            header += TupleVariation.getTupleSize_(tag, axes)
        if tuples & 0x8000:
            _, after = TupleVariation.decompilePoints_(65535, record, payload, "gvar")
            size += after - payload
        require(header == payload and size <= len(record) and record[size:] in (b"", b"\0"),
                "Unexpected data following variation tuples")
        result.extend(record[:size])
    pack_into(">I", result, 20 + 4 * count, len(result) - base)
    return bytes(result)


def contour_orders(glyph):
    """Minimize the bytes used to jump between intact TrueType contours."""
    ends = glyph.endPtsOfContours
    n = len(ends)
    starts = [0] + [i + 1 for i in ends[:-1]]
    points = glyph.coordinates

    def jump(a, b):
        # A zero delta costs nothing. Short deltas store the sign in the flag.
        return sum((x != y) + (abs(x - y) > 255) for x, y in zip(a, b))

    # Index n represents the origin, before the first contour.
    costs = [[jump(src, points[j]) for j in starts]
             for src in [points[k] for k in ends] + [(0, 0)]]

    def greedy(order, discount=False):
        rest = [i for i in range(n) if i not in order]
        while rest:
            row = costs[order[-1] if order else n]
            j = min(rest, key=lambda i: row[i] - (costs[i][i] if discount else 0))
            rest.remove(j)
            order.append(j)
        return tuple(order)

    if n <= 9:
        @cache
        def path(last, remaining):
            if not remaining:
                return 0, ()
            options = []
            bits = remaining
            while bits:
                bit = bits & -bits
                bits -= bit
                i = bit.bit_length() - 1
                cost, tail = path(i, remaining ^ bit)
                options.append((costs[last][i] + cost, (i,) + tail))
            return min(options)

        yield path(n, (1 << n) - 1)[1]
        path.cache_clear()
    else:
        # Bound the search for complex stacks by trying each starting contour.
        def length(order):
            return sum(costs[i][j] for i, j in zip((n,) + order, order))

        yield min((greedy([i]) for i in range(n)), key=length)
    # Other orders can yield shorter flag and variation runs. Try discounting
    # each contour's implicit closing edge before comparing the encoded sizes.
    yield greedy([], discount=True)


def order_contours(font):
    """Move whole unhinted contours and their variation data together."""
    glyf = font["glyf"]
    variations = font["gvar"].variations
    axes = [axis.axisTag for axis in font["fvar"].axes]
    changed = set()

    def size(glyph, tuples):
        _, header, data = compileTupleVariationStore(
            tuples, len(glyph.flags) + 4, axes, {}, optimizeSize=True)
        return len(glyph.compile(glyf, recalcBBoxes=False)) + len(header) + len(data)

    for name in font.getGlyphOrder():
        if not name.startswith("uni0F"):
            continue
        glyph = glyf[name]
        if glyph.numberOfContours < 2 or glyph.program.getBytecode():
            continue
        if any(flag & ~(flagOnCurve | flagOverlapSimple) for flag in glyph.flags):
            continue
        if any(flag & flagOverlapSimple for flag in glyph.flags[1:]):
            continue
        tuples = variations[name]
        best = size(glyph, tuples)
        ends = glyph.endPtsOfContours
        seen = {tuple(range(len(ends)))}
        for order in contour_orders(glyph):
            if order in seen:
                continue
            seen.add(order)
            candidate = copy(glyph)
            candidate.endPtsOfContours = []
            indices = []
            for i in order:
                indices.extend(range(ends[i - 1] + 1 if i else 0, ends[i] + 1))
                candidate.endPtsOfContours.append(len(indices) - 1)
            candidate.coordinates = GlyphCoordinates(glyph.coordinates[i] for i in indices)
            candidate.flags = array("B", (glyph.flags[i] & flagOnCurve for i in indices))
            candidate.flags[0] |= glyph.flags[0] & flagOverlapSimple
            # Phantom points encode metrics and must remain at the end.
            moved = [TupleVariation(v.axes, [v.coordinates[i] for i in indices] + v.coordinates[-4:])
                     for v in tuples]
            encoded = size(candidate, moved)
            if encoded < best:
                best = encoded
                glyf[name], variations[name] = candidate, moved
                changed.add(name)
    return changed


def drawing(glyph, tuples):
    """Compare complete contours, including multiplicity and interpolated points."""
    rings = Counter()
    start = 0
    for end in glyph.endPtsOfContours:
        section = slice(start, end + 1)
        rings[(tuple(glyph.coordinates[section]),
               bytes(flag & ~flagOverlapSimple for flag in glyph.flags[section]),
               tuple(tuple(v.coordinates[section]) for v in tuples))] += 1
        start = end + 1
    return (glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax, glyph.program.getBytecode(),
            glyph.flags[0] & flagOverlapSimple, rings,
            [(v.axes, v.coordinates[-4:]) for v in tuples])


def verify_drawings(original, saved, changed):
    before, after = original["gvar"].variations, saved["gvar"].variations
    old_data, new_data = original.reader["glyf"], saved.reader["glyf"]
    old_offsets, new_offsets = original["loca"].locations, saved["loca"].locations
    for i, name in enumerate(saved.getGlyphOrder()):
        if name in changed:
            require(drawing(original["glyf"][name], before[name]) ==
                    drawing(saved["glyf"][name], after[name]), f"Changed contour or delta in {name}")
        else:
            require(old_data[old_offsets[i]:old_offsets[i+1]] == new_data[new_offsets[i]:new_offsets[i+1]]
                    and before[name] == after[name], f"Changed drawing in {name}")


def component_proof(source, target, italic):
    """Share equal, unmoved contour runs. Some renderers round child points."""
    with TemporaryDirectory(dir=target.parent) as work:
        reference = Path(work) / target.name
        with TTFont(source, lazy=True, recalcTimestamp=False, recalcBBoxes=False) as font:
            compact_stacks(font)
            compact_positioning(font)
            positions = positioning_graph(font)
            packed = pack_positions(*positions)
            font["GPOS"] = DefaultTable("GPOS")
            font["GPOS"].data = packed
            font.save(reference)
        with TTFont(reference, lazy=True, recalcTimestamp=False) as font:
            require(positions == positioning_graph(font), "Changed positioning records")
            share(font)
            for tag, data in (("GPOS", packed), ("gvar", compact_gvar(font))):
                font[tag] = DefaultTable(tag)
                font[tag].data = data
            font.save(target)
        verify_components(reference, target)
    with TTFont(source, lazy=True) as font:
        check_font(target, italic, None, set(font.getBestCmap()))
    finish(source, target)


def repack(source, target, italic):
    with TTFont(source, lazy=True, recalcTimestamp=False, recalcBBoxes=False) as font:
        compact_stacks(font)
        compact_positioning(font)
        positions = positioning_graph(font)
        changed = order_contours(font)
        for tag, data in (("GPOS", pack_positions(*positions)),
                          ("gvar", pack_variations(font["gvar"].compile(font)))):
            font[tag] = DefaultTable(tag)
            font[tag].data = data
        font.save(target)

        with TTFont(target, lazy=True) as saved:
            require(saved.flavor is None and saved.sfntVersion == "\x00\x01\x00\x00",
                    "Expected a standalone TrueType font")
            require(set(font.keys()) == set(saved.keys()), "Changed table inventory")
            for tag in font.reader.keys():
                a, b = font.reader[tag], saved.reader[tag]
                if tag == "head":
                    a, b = a[:8] + a[12:], b[:8] + b[12:]
                if tag not in ("GPOS", "GSUB", "glyf", "loca", "gvar"):
                    require(a == b, f"Changed {tag}")
            require(positions == positioning_graph(saved), "Changed positioning records")
            with TTFont(source, lazy=True) as original:
                verify_drawings(original, saved, changed)
            check_font(target, italic, None, set(font.getBestCmap()))
    finish(source, target)


def finish(source, target):
    # Compare shared and separate point lists for both weight directions.
    # This pass verifies each omitted delta against the first pass and
    # rejects any new fractional interpolation or change to another table.
    compress_variations(target)
    original, packed = [hb.Font(hb.Face(p.read_bytes())) for p in (source, target)]
    tests = source_stacks() + deep_samples() + list(SEAT_SAMPLES)
    for weight in [*WEIGHTS, 375, 625]:
        for face in (original, packed):
            face.set_variations({"wght": weight})
        for lang in ("bo", "dz"):
            for text in tests:
                require(shape(original, text, language=lang) == shape(packed, text, language=lang),
                        f"Changed {lang} layout in {text!r} at {weight}")
    check_file(target, deep=True)
    require(target.stat().st_size < source.stat().st_size, "TrueType size regression")
    print(f"{target.name}  {source.stat().st_size:,} → {target.stat().st_size:,} bytes", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--component-proof", action="store_true",
                        help="Compare shared strokes. Core Text rounds the interpolated components.")
    args = parser.parse_args()
    build = component_proof if args.component_proof else repack
    if args.output is None:
        name = "Sora-Tibetan-Component-Proof" if args.component_proof else "Sora-Tibetan-TTF"
        args.output = ROOT / "dist" / name
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output) as tmp:
        folder = Path(tmp)
        for italic in (False, True):
            name = variable_name(italic) + ".ttf"
            build(args.fonts / "variable" / name, folder / name, italic)
        (folder / "OFL.txt").write_bytes((ROOT / "OFL.txt").read_bytes())
        (folder / "SHA256SUMS").write_text(manifest(folder), encoding="utf-8")
        for item in folder.iterdir():
            item.replace(args.output / item.name)


if __name__ == "__main__":
    main()
