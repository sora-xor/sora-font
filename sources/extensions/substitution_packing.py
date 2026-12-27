"""Save space in large GSUB tables without changing the lookup sequence."""

from collections import Counter
from heapq import heappop, heappush

from .dzongkha_packing import positioning_graph
from .variable_packing import pack_reverse


def _short_edges(data, links, root):
    result = set()
    todo = [root]
    while todo:
        node = todo.pop()
        if node not in result:
            result.add(node)
            todo.extend(target for _, width, target in links[node] if width == 2)
    return result


def _by_deadline(nodes, links):
    """Lay out the header, lookup list and bodies in order of earliest parent.

    Each 16-bit offset has 65535 bytes of reach from its own parent. Placing
    all the lookup descriptors before their subtables lets the large direct
    groups span more than 64 KiB without promoting every group to Extension.
    """
    incoming = Counter(child for i in nodes for _, _, child in links[i] if child in nodes)
    ready, result, first = [], [], {}
    for i in nodes:
        if i not in incoming:
            heappush(ready, (0, -i))
    while ready:
        _, key = heappop(ready)
        result.append(-key)
        for _, _, child in links[-key]:
            if child not in nodes:
                continue
            first.setdefault(child, len(result))
            incoming[child] -= 1
            if not incoming[child]:
                heappush(ready, (first[child], -child))
    if len(result) != len(nodes):
        raise ValueError("Cycle in GSUB")
    return reversed(result)


def compact_substitutions(font):
    """Remove only redundant ExtensionSubst wrappers around small lookups.

    Return the actual graph used to encode the table for round-trip checking.
    An extension wraps one complete lookup type. Its removal changes no
    lookup index, rule, match order, flag, feature, language or glyph ID.
    """
    data, links = original = positioning_graph(font, "GSUB")
    lookups = font["GSUB"].table.LookupList.Lookup
    header = _short_edges(data, links, len(data) - 1)
    lookup_list = next(i for off, _, i in links[-1] if off == 8)
    candidates = []
    for lookup, (_, _, node) in zip(lookups, links[lookup_list], strict=True):
        if lookup.LookupType != 7:
            continue
        wrappers = lookup.SubTable
        inner_type, = {s.ExtensionLookupType for s in wrappers}
        extra = set()
        for _, _, wrapper in links[node]:
            for _, width, body in links[wrapper]:
                if width == 4:
                    extra.update(_short_edges(data, links, body))
        size = sum(len(data[i]) for i in extra - header)
        candidates.append((lookup, wrappers, inner_type, size))

    # The packed size depends on which coverage tables can be shared.
    # Always validate actual offsets rather than relying on the estimate.
    for ratio in (40, 34, 28):
        for lookup, wrappers, inner_type, size in candidates:
            if size <= ratio * len(wrappers):
                lookup.LookupType = inner_type
                lookup.SubTable = [s.ExtSubTable for s in wrappers]
            else:
                lookup.LookupType, lookup.SubTable = 7, wrappers
        graph = positioning_graph(font, "GSUB")
        try:
            return graph, pack_reverse(*graph, order_root=_by_deadline)
        except ValueError as exc:
            if "exceeds 16-bit" not in str(exc):
                raise
    return original, pack_reverse(*original)
