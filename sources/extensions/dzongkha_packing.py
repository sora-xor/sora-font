"""Lossless OpenType layout and gvar encoding for Sora."""

from collections import deque
from itertools import product
from math import prod
from struct import pack, pack_into, unpack_from

from fontTools.ttLib.tables.otBase import OTTableWriter
from fontTools.ttLib.tables.TupleVariation import TupleVariation


def positioning_graph(font, tag="GPOS"):
    """Collect the same graph of subtables that FontTools passes to HarfBuzz."""
    writer = OTTableWriter(tableTag=tag)
    font[tag].table.compile(writer, font)
    # Private FontTools repacker interface. Keep version-dependent code here.
    writer._doneWriting({}, shareExtension=True)
    tables, objects = [], []
    writer._gatherGraphForHarfbuzz(tables, objects, {}, 0, [])

    # HarfBuzz numbers nodes from 1, children first. Offset fields are zero.
    data = [b""] + [table.getDataForHarfbuzz() for table in tables]
    links = [[]]
    for node, (edges, virtual) in enumerate(objects, 1):
        if virtual or any(width not in (2, 4) or not 0 < child < node for _, width, child in edges):
            raise ValueError(f"Unexpected {tag} offset graph")
        links.append(edges)
    return data, links


def sections(data, links):
    """Order extension bodies by how many bytes they share with earlier ones."""

    def descendants(root):
        # Only extension offsets may point freely outside this 64 KiB range.
        result = {root}
        pending = [root]
        while pending:
            for _, width, child in links[pending.pop()]:
                if width == 2 and child not in result:
                    result.add(child)
                    pending.append(child)
        return result

    def size(nodes):
        return sum(len(data[node]) for node in nodes)

    roots = {child for edges in links for _, width, child in edges if width == 4}
    remaining = {root: descendants(root) for root in sorted(roots)}
    sizes = {root: size(nodes) for root, nodes in remaining.items()}
    groups = [descendants(len(data) - 1)]
    seen = groups[0].copy()
    while remaining:
        root = max(remaining, key=lambda r: size(remaining[r] & seen) / sizes[r])
        groups.append(remaining.pop(root))
        seen.update(groups[-1])
    return groups


def pack_graph(data, links):
    """Place each shared node once where possible, copying only on overflow."""
    groups = sections(data, links)
    # A common child must follow all its parents. Initially put every node
    # in its last section. A copy closer to a parent may be necessary.
    last = {node: index for index, group in enumerate(groups) for node in group}
    copies = {}
    root = len(data) - 1
    while True:
        active = [set() for _ in groups]
        active[0].add(root)
        edges = {}
        deadline = {}
        for parent in range(root, 0, -1):
            for group in range(last[parent] + 1):
                if parent not in active[group]:
                    continue
                children = []
                edges[group, parent] = children
                for field, width, child in links[parent]:
                    target = last[child]
                    if width == 2 and child in copies:
                        target = min((g for g in copies[child] if g >= group), default=target)
                    active[target].add(child)
                    children.append((field, width, (target, child)))
                    if width == 2 and group < target:
                        deadline[target, child] = min(group, deadline.get((target, child), target))

        order = []
        offsets = {}
        length = 0
        for group, nodes in enumerate(active):
            # Write objects referenced by earlier sections first, together
            # with their local ancestors, so every offset points forward.
            priority = {}
            for node in sorted(nodes):
                required = deadline.get((group, node), group)
                for _, _, (target, child) in edges[group, node]:
                    if target == group:
                        required = min(required, priority[child])
                priority[node] = required
            for node in sorted(nodes, key=lambda n: (priority[n], -n)):
                order.append((group, node))
                offsets[group, node] = length
                length += len(data[node])

        retry = False
        for parent, children in edges.items():
            for _, width, child in children:
                distance = offsets[child] - offsets[parent]
                if distance <= 0:
                    raise ValueError("GPOS offset must point forward")
                if width == 2 and distance > 65535:
                    if parent[0] == child[0]:
                        raise ValueError("GPOS section exceeds 16-bit offset range")
                    copies.setdefault(child[1], set()).add(parent[0])
                    retry = True
        if not retry:
            break

    output = bytearray(b"".join(data[node] for _, node in order))
    for parent, children in edges.items():
        for field, width, child in children:
            relative = offsets[child] - offsets[parent]
            pack_into(">H" if width == 2 else ">I", output, offsets[parent] + field, relative)
    return bytes(output)


def pack_deltas(ds):
    """Shortest concatenation of zero/byte/signed word runs, 1..64 deltas each."""
    n = len(ds)
    # For a run of type w starting at k and ending before i the byte cost is
    # cost[k] + 1 + (i-k)*w. Maintain rolling minima of cost[k] - k*w.
    zero, byte, word = deque(), deque(), deque()
    cost = 0
    trace = []
    for k, d in enumerate(ds):
        if k >= 64:
            for q in (zero, byte, word):
                if q and q[0][1] == k - 64:
                    q.popleft()
        if d:
            zero.clear()
        else:
            while zero and zero[-1][0] >= cost:
                zero.pop()
            zero.append((cost, k))
        c = cost - k
        if -128 <= d <= 127:
            while byte and byte[-1][0] >= c:
                byte.pop()
            byte.append((c, k))
        else:
            byte.clear()
        c -= k
        while word and word[-1][0] >= c:
            word.pop()
        word.append((c, k))
        i = k + 1
        best, start, width = word[0][0] + 2 * i, word[0][1], 2
        if byte and byte[0][0] + i <= best:
            best, start, width = byte[0][0] + i, byte[0][1], 1
        if zero and zero[0][0] <= best:
            best, start, width = zero[0][0], zero[0][1], 0
        cost = best + 1
        trace.append((start, width))
    out = bytearray(cost)
    pos, i = cost, n
    while i:
        start, width = trace[i - 1]
        length = i - start
        pos -= 1 + length * width
        out[pos] = (0x80, 0, 0x40)[width] | (length - 1)
        if width:
            pack_into(">" + str(length) + ("b" if width == 1 else "h"), out, pos + 1, *ds[start:i])
        i = start
    assert pos == 0
    return bytes(out)


def encoding(deltas):
    indices = [i for i, d in enumerate(deltas) if d is not None]
    assert indices
    mask = bytes(TupleVariation.compilePoints(indices if len(indices) < len(deltas) else []))
    x, y = zip(*(deltas[i] for i in indices))
    return mask, pack_deltas(x) + pack_deltas(y)


def payload(variants, flags):
    """For at most two tuples, a shared point list never costs more than private lists."""
    first = variants[0][0]
    body = [first]
    headers = []
    for (mask, deltas), index in zip(variants, flags):
        if mask != first:
            index |= 0x2000
            deltas = mask + deltas
        headers.append(pack(">HH", len(deltas), index))
        body.append(deltas)
    return pack(">HH", 0x8000 | len(flags), 4 + 4 * len(flags)) + b"".join(headers + body)


def safe_gap(points, channels, i, j):
    """Is i->j along a doubled contour exact in every tuple?"""
    if j == i + 1:
        return True
    for ds in channels:
        # If the gap already contains a sparse run its bounds must survive.
        if ds[i + 1] is None:
            if any(ds[k] is not None for k in range(i + 2, j)):
                return False
            continue
        for k in range(i + 1, j):
            if ds[k] is None:
                return False
            for axis in (0, 1):
                a, b, d = ds[i][axis], ds[j][axis], ds[k][axis]
                if a == b:
                    if d != a:
                        return False
                    continue
                x, y, z = points[i][axis], points[j][axis], points[k][axis]
                if x == y:
                    return False
                if x > y:
                    x, y, a, b = y, x, b, a
                if z <= x:
                    if d != a:
                        return False
                elif z >= y:
                    if d != b:
                        return False
                else:
                    return False
    return True


def keep_minimal(masks, new):
    """If one valid mask is a subset of another, every retained delta stream
    can be encoded no less efficiently by the subset. Keep the smaller set."""
    if any(old & new == old for old in masks):
        return
    masks[:] = [old for old in masks if old & new != new]
    masks.append(new)


def contour_choices(coords, deltas):
    """Enumerate minimal bit masks of reference points for a closed contour.

    Edges represent safe gaps between two retained points. Walk once
    around the contour, starting at a mandatory vertex if one exists.
    """
    n = len(coords)
    if all(d in (None, (0, 0)) for ds in deltas for d in ds):
        return [0]
    if all(all(d == ds[0] for d in ds) for ds in deltas):
        if any(ds[0] is None for ds in deltas):
            return []
        return [1]
    candidates = [i for i in range(n) if all(ds[i] is not None for ds in deltas)]
    if not candidates:
        return []
    points = coords + coords
    channels = [ds + ds for ds in deltas]
    adj = [[] for _ in range(n)]
    # If an axis shows more than two distinct deltas, no single
    # constant/clamped segment can describe it.
    skipped = 0
    choices = candidates + [i + n for i in candidates]
    for idx, i in enumerate(candidates):
        for j in choices[idx + 1 : idx + len(candidates) + 1]:
            if safe_gap(points, channels, i, j):
                adj[i].append(j - i)
                skipped |= ((1 << (j - i - 1)) - 1) << (i + 1)
            if j > i + 1:
                # A pre-existing inferred interval must keep its original
                # bounds. A third distinct value cannot be copied from two
                # endpoints, even if the span is extended further.
                spans = [ds[i : j + 1] for ds in channels]
                if any(
                    None in span or len({d[0] for d in span}) > 2 or len({d[1] for d in span}) > 2
                    for span in spans
                ):
                    break
    skipped |= skipped >> n
    forced = [i for i in candidates if not skipped & (1 << i)]
    if forced:
        candidates = forced[:1]
    possible = []
    for start in candidates:
        states = [[] for i in range(n + 1)]
        states[0] = [0]
        for k in range(n):
            if not states[k]:
                continue
            i = (start + k) % n
            if not forced and i < start:
                continue
            bit = 1 << i
            for jump in adj[i]:
                if k + jump <= n:
                    dest = states[k + jump]
                    for m in states[k]:
                        keep_minimal(dest, m | bit)
        for m in states[n]:
            keep_minimal(possible, m)
    return possible


def best_sparse(coords, ends, deltas, ceiling):
    """Find an exact list cheaper than ceiling for one peak or both peaks.

    Point numbers have an overhead of their own. Only use a shorter list
    when the *encoded* list plus all its delta runs actually saves bytes.
    """
    n = len(deltas[0])
    start = 0
    parts = []
    for last in ends:
        end = last + 1
        opts = contour_choices(coords[start:end], [ds[start:end] for ds in deltas])
        if not opts:
            return None
        if len(opts) > 1 and n <= 256:
            # For byte-sized point deltas equal-length point lists always
            # cost the same. A sign/nonzero pattern completely determines
            # RLE cost, regardless of the actual retained delta values.
            unique = {}
            for mask in opts:
                indices = [j for j in range(start, end) if mask & (1 << (j - start))]
                widths = tuple(
                    0 if v == 0 else 1 if -128 <= v <= 127 else 2
                    for ds in deltas
                    for j in indices
                    for v in ds[j]
                )
                unique.setdefault(widths, mask)
            opts = list(unique.values())
        parts.append([m << start for m in opts])
        start = end
    # Component offsets and four phantom points are never interpolated.
    # A missing entry here must be a zero in every affected tuple.
    tail = 0
    for j in range(start, n):
        if any(ds[j] not in (None, (0, 0)) for ds in deltas):
            if any(ds[j] is None for ds in deltas):
                return None
            tail |= 1 << j
    count = prod(len(p) for p in parts)
    if count > 32:
        min_k = tail.bit_count() + sum(min(x.bit_count() for x in part) for part in parts)

        def score(mask):
            return mask.bit_count() + sum(
                (x != 0) + (y != 0) for j in range(n) if mask & (1 << j) for ds in deltas for x, y in [ds[j]]
            )

        lower = (
            1
            + (min_k >= 128)
            + (min_k + 127) // 128
            + 2 * len(deltas) * ((min_k + 63) // 64)
            + score(tail)
            + sum(min(map(score, part)) for part in parts)
        )
        if lower >= ceiling:
            return None
    best = None
    for selected in product(*parts):
        mask = tail | sum(selected)
        k = mask.bit_count()
        if not k or k == n:
            continue
        # Lower bound on point-number data, nonzero deltas and controls.
        lower = 1 + (k >= 128) + (k + 127) // 128 + k + 2 * len(deltas) * ((k + 63) // 64)
        if lower >= ceiling:
            continue
        points = []
        while mask:
            bit = mask & -mask
            points.append(bit.bit_length() - 1)
            mask -= bit
        lower += sum((x != 0) + (y != 0) for ds in deltas for x, y in (ds[i] for i in points))
        if lower >= ceiling:
            continue
        packed = bytes(TupleVariation.compilePoints(points))
        proposal = []
        for ds in deltas:
            x, y = zip(*(ds[i] for i in points))
            proposal.append((packed, pack_deltas(x) + pack_deltas(y)))
        cost = len(packed) + sum(len(v) for _, v in proposal)
        if cost < ceiling:
            ceiling = cost
            best = proposal
    return best


def sparse_payload(glyph, variants, flags, original):
    """Compare separate point lists with a single list shared by both peaks."""
    coords = tuple(getattr(glyph, "coordinates", ()))
    ends = tuple(getattr(glyph, "endPtsOfContours", ()))
    deltas = [tuple(v.coordinates) for v in variants]
    choices = [encoding(ds) for ds in deltas]
    for i, ds in enumerate(deltas):
        proposal = best_sparse(coords, ends, [ds], sum(map(len, choices[i])))
        if proposal:
            choices[i] = proposal[0]
    best = min(original, payload(choices, flags), key=len)
    if len(deltas) == 2:
        # The glyph header and the two tuple headers occupy 12 bytes.
        shared = best_sparse(coords, ends, deltas, len(best) - 12)
        if shared:
            best = min(best, payload(shared, flags), key=len)
    return best


def compact_gvar(font, *, sparse=False):
    """Pack runs, optionally dropping only exactly recoverable point deltas."""
    raw = font.getTableData("gvar")
    version, reserved, axes, peaks, peakstart, count, fmt, base = unpack_from(">HHHHIHHI", raw)
    if (version, reserved, axes, peaks, fmt) != (1, 0, 1, 2, 1):
        raise ValueError("Expected a Sora gvar with two shared peaks and long offsets")
    if peakstart != 20 + 4 * (count + 1) or base != peakstart + 4:
        raise ValueError("Unsupported gvar table offsets")
    offsets = unpack_from(">" + str(count + 1) + "I", raw, 20)
    data = bytearray(raw[:base])
    table = font["gvar"]
    names = font.getGlyphOrder()
    assert len(names) == count
    for gid, name in enumerate(names):
        pack_into(">I", data, 20 + gid * 4, len(data) - base)
        old = raw[base + offsets[gid] : base + offsets[gid + 1]]
        if not old:
            continue
        variants = [v for v in table.variations[name] if v.getUsedPoints() is not None]
        tuples, header = unpack_from(">HH", old)
        n = len(variants)
        if n not in (1, 2) or tuples & 0xFFF != n or header != 4 + 4 * n:
            raise ValueError(f"Unsupported gvar header in {name}")
        flags = [unpack_from(">H", old, 6 + 4 * i)[0] & ~0x2000 for i in range(n)]
        if any(f not in (0, 1) for f in flags):
            raise ValueError(f"Unexpected peak tuple index in {name}")
        if sparse:
            data.extend(sparse_payload(font["glyf"][name], variants, flags, old))
        else:
            encoded = payload([encoding(v.coordinates) for v in variants], flags)
            data.extend(min(encoded, old, key=len))
    pack_into(">I", data, 20 + count * 4, len(data) - base)
    return bytes(data)
