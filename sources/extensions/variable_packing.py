"""Lossless final packing of the main Sora variable TrueTypes."""

from io import BytesIO
from struct import pack_into

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable

from extensions.dzongkha_packing import compact_gvar, positioning_graph, sections


def pack_reverse(data, links, *, order_root=None):
    """Emit whole extension bodies first, then the lookups that refer to them.

    Node numbers are topological, with children before parents. Positions are
    measured from the end of the output, so the most recently emitted copy
    has the smallest forward offset from any new reference to that node.
    """
    end = 0
    latest = {}
    chunks = []
    for group in reversed(sections(data, links)):
        root = max(group)
        force = set()
        while True:
            # Skip a child if an existing copy may still be reachable.
            needed = {root}
            stack = [root]
            while stack:
                for _, width, child in links[stack.pop()]:
                    if width == 4 or child in needed:
                        continue
                    if child in force or child not in latest or end - latest[child] > 65535:
                        needed.add(child)
                        stack.append(child)

            pos = {}
            size = end
            order = (order_root(needed, links) if order_root and root == len(data) - 1
                     else sorted(needed))
            for node in order:
                size += len(data[node])
                pos[node] = size

            # Adding nodes to this block can put earlier copies out of
            # reach. Emit new local copies of those children, then retry.
            missing = set()
            for node, position in pos.items():
                for _, width, child in links[node]:
                    if width == 2 and position - (pos[child] if child in pos else latest[child]) > 65535:
                        if child in pos:
                            raise ValueError("Layout section exceeds 16-bit offset range")
                        missing.add(child)
            if not missing:
                break
            force.update(missing)

        latest.update(pos)
        for node, position in pos.items():
            raw = bytearray(data[node])
            for field, width, child in links[node]:
                if child not in latest or position <= latest[child]:
                    raise ValueError("Expected forward layout offset")
                pack_into(">H" if width == 2 else ">I", raw, field, position - latest[child])
            chunks.append(raw)
        end = size
    return b"".join(reversed(chunks))


def repack(source, target):
    """Reduce GPOS offsets and gvar runs without changing points or IUP masks.

    The main build calls this on a staged file. A kit built from the finished
    release should get exactly the same bytes on a second pass.
    """
    original = source.read_bytes()
    with TTFont(BytesIO(original), lazy=True) as before:
        graph = positioning_graph(before)
        candidates = {"GPOS": pack_reverse(*graph), "gvar": compact_gvar(before, sparse=False)}
        # A fresh lazy reader copies all other tables directly. In particular,
        # do not let a decoded gvar get recompiled using the default encoder.
        with TTFont(BytesIO(original), lazy=True, recalcBBoxes=False, recalcTimestamp=False) as font:
            for tag, data in candidates.items():
                if len(data) < font.reader.tables[tag].length:
                    font[tag] = DefaultTable(tag)
                    font[tag].data = data
            stream = BytesIO()
            font.save(stream)
        packed = stream.getvalue()
        if len(packed) >= len(original):
            if source != target:
                target.write_bytes(original)
            return

        with TTFont(BytesIO(packed), lazy=True, checkChecksums=2) as after:
            if positioning_graph(after) != graph:
                raise ValueError(f"{source.name}: GPOS packing changed positioning")
            old, new = before["gvar"].variations, after["gvar"].variations
            for name in before.getGlyphOrder():
                if old[name] != new[name]:
                    raise ValueError(f"{source.name}: gvar packing changed {name}")
    target.write_bytes(packed)
