"""Shorten adjacent TrueType pushes in static Sora glyphs. Keep font programs intact."""

from collections import deque
from copy import copy
from struct import pack, unpack_from

# JMPR, JROT, JROF, FDEF, IDEF, ENDF. Leave a whole program alone if any occur.
_SKIP = frozenset((0x1C, 0x78, 0x79, 0x2C, 0x89, 0x2D))


def _encode(values, width):
    n = len(values)
    if n <= 8:
        header = bytes([(0xB0 if width == 1 else 0xB8) + n - 1])
    else:
        header = bytes([0x40 if width == 1 else 0x41, n])
    return header + (bytes(values) if width == 1 else pack(f">{n}h", *values))


def _shortest(values):
    if min(values) >= 0 and max(values) < 256:
        # One header per full group of 255 bytes, then the smallest possible tail.
        return b"".join(_encode(values[i : i + 255], 1) for i in range(0, len(values), 255))

    # A push starting at i and ending at j costs header + width * (j - i).
    # Maintain sliding minima of cost[i] - width * i in the four legal windows.
    # It is safe to include short pushes in the longer windows as well: the
    # short form wins by one byte whenever both can encode the same range.
    windows = [(width, limit, header, deque()) for width in (1, 2) for limit, header in ((8, 1), (255, 2))]
    path = [None]
    cost = 0
    for j, value in enumerate(values, 1):
        best = None
        for width, limit, header, queue in windows:
            if width == 1 and not 0 <= value <= 255:
                queue.clear()
                continue
            while queue and queue[0][1] < j - limit:
                queue.popleft()
            key = cost - width * (j - 1)
            while queue and queue[-1][0] > key:
                queue.pop()
            queue.append((key, j - 1))
            base, i = queue[0]
            candidate = (base + header + width * j, i, width)
            if best is None or candidate < best:
                best = candidate
        cost, i, width = best
        path.append((i, width))
    pieces = []
    j = len(values)
    while j:
        i, width = path[j]
        pieces.append(_encode(values[i:j], width))
        j = i
    return b"".join(reversed(pieces))


def repack(data):
    result = bytearray()
    pos = 0
    while pos < len(data):
        op = data[pos]
        if op in _SKIP:
            return data
        start = pos
        values = []
        while pos < len(data):
            op = data[pos]
            if op in (0x40, 0x41):
                if pos + 1 >= len(data):
                    return data
                n, width = data[pos + 1], op - 0x3F
                pos += 2
            elif 0xB0 <= op <= 0xBF:
                n, width = (op & 7) + 1, 1 + (op >= 0xB8)
                pos += 1
            else:
                break
            if not n or pos + width * n > len(data):
                return data
            if width == 1:
                values.extend(data[pos : pos + n])
            else:
                values.extend(unpack_from(f">{n}h", data, pos))
            pos += width * n
        if not values:
            result.append(op)
            pos += 1
            continue
        shorter = _shortest(values)
        result.extend(shorter if len(shorter) < pos - start else data[start:pos])
    return bytes(result)


def optimize(font):
    """Repack constants in static glyph programs without changing their values."""
    if "glyf" not in font or "fvar" in font or "gvar" in font:
        return 0
    table = font["glyf"]
    updates = {}
    savings = 0
    for name, glyph in table.glyphs.items():
        if hasattr(glyph, "data"):
            glyph = copy(glyph)
            glyph.expand(table)
        program = getattr(glyph, "program", None)
        if not program:
            continue
        original = program.getBytecode()
        shorter = repack(original)
        if len(shorter) < len(original):
            savings += len(original) - len(shorter)
            updates[name] = shorter
    for name, shorter in updates.items():
        table[name].program.fromBytecode(shorter)
    return savings
