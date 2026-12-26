"""Draw supplementary Han characters missing from Source Han Sans."""

from hashlib import sha256
from itertools import accumulate
from math import hypot
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates, flagOverlapSimple

from .japanese import variations

CACHE = Path(__file__).resolve().parents[2] / ".build" / "sc"
RELEASE = ("https://github.com/Fitzgerald-Porthmouth-Koenigsegg/"
           "Plangothic_Project/releases/download/V2.9.5795/")
SOURCES = {
    "https://www.unicode.org/Public/18.0.0/ucd/Unihan.zip":
        "4c93ea9c1f636451729a840978f1667a53886af37ba854fdcce109721c63d43e",
    RELEASE + "PlangothicP1-Regular.ttf":
        "550b5d0775b15405946b18f4843df439a51e69508d7e6778d94c1f7a53dc5ad6",
    RELEASE + "PlangothicP2-Regular.ttf":
        "681933370adfe0fc7253f77735275a82fea09fe4f8adba907bdeb46c110daf8f",
}


def source_paths(sources=SOURCES, cache=CACHE):
    cache.mkdir(parents=True, exist_ok=True)
    paths = []
    for url, digest in sources.items():
        path = cache / url.rsplit("/", 1)[1]
        if path.exists():
            data = path.read_bytes()
        else:
            print(f"Fetching {path.name}", flush=True)
            with urlopen(url, timeout=120) as response:
                data = response.read()
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected source for {path.name}, check {url}")
        if not path.exists():
            path.write_bytes(data)
        paths.append(path)
    return tuple(paths)


def simplified_variants(path):
    """Read the target side of kSimplifiedVariant, including one-to-many mappings."""
    with ZipFile(path) as archive:
        records = archive.read("Unihan_Variants.txt").decode().splitlines()
    result = {int(value[2:], 16) for line in records if "\tkSimplifiedVariant\t" in line
              for value in line.split("\t")[2].split()}
    if len(result) != 6840:
        raise ValueError(f"Expected 6,840 simplified variant targets, found {len(result)}")
    return result


# Degenerate contours in Plangothic P1/P2 can be invisible at Regular,
# then grow into spurs when offset in Thin or ExtraBold. These ranges
# index the pinned source, before any changes to point indices.
_TC_TRIM = {
    # Remove backtracking paths at the left turn in 女.
    "𡜵": (49, 52, (13, 57)), "𡜶": (43, 46, (13, 57)),
    "𡞐": (8, 11, (11, 53)), "𫎂": (41, 44, (17, 26)),
    "𡘏": (33, 36, (96, 128)), "𪥴": (33, 37, (183, 96)),
    "𫱃": (41, 45, (183, 96)), "𦶲": (104, 107, (521, 292)),
    "𢑘": (69, 74, (424, 163)),
}


def clean_sc_contours(glyph, char):
    """Separate hairline joins before offsetting the mainland outlines."""
    if char not in "𫍙𩾁𰲖":
        return
    points = glyph.coordinates
    ends = glyph.endPtsOfContours
    rings = [list(range(start + 1, end + 1)) for start, end in zip([-1] + ends[:-1], ends)]
    if char == "𫍙":
        # The stem of 也 doubles back along an invisible diagonal.
        if points[33] != (405, 309):
            raise ValueError("Unexpected Plangothic outline for 𫍙")
        rings[2] = [*range(23, 32), *range(35, 80)]
    elif char == "𩾁":
        # Separate the dot from 求. Two retraced edges otherwise cross
        # the fish radical and the gap beside the vertical in Thin.
        if points[108] != (339, 262) or points[48] != points[102]:
            raise ValueError("Unexpected Plangothic outline for 𩾁")
        rings[7] = list(range(51, 100))
        rings.append([*range(45, 49), *range(103, 108), 110])
    else:
        # The two sloping strokes touch the lower boxes at single corners.
        if points[80] != (872, 115) or points[27] != (131, 115):
            raise ValueError("Unexpected Plangothic outline for 𰲖")
        points[88] = (881, 115)
        rings[2] = list(range(8, 16))
        rings[8] = [78, 79, *range(88, 94)]
        rings.extend([list(range(16, 28)), list(range(80, 89))])
    indices = [i for ring in rings for i in ring]
    glyph.coordinates = GlyphCoordinates(points[i] for i in indices)
    glyph.flags = bytearray(glyph.flags[i] for i in indices)
    glyph.numberOfContours = len(rings)
    glyph.endPtsOfContours = [n - 1 for n in accumulate(map(len, rings))]


# Tiny isolated, counter-wound scraps expand into dark dots in Thin.
# Record their first coordinates as a guard against source revisions.
_TC_SPECKS = {
    "𱧻": (2, (65, -9)), "𱧿": (8, (66, -17)),
    "𣼌": (4, (65, -21)), "𣾇": (4, (64, -9)),
    "𠺃": (2, (545, 238)), "𢳦": (0, (408, -80)),
}


def clean_tc_contours(glyph, char):
    """Repair individual supplementary drawings before deriving weights."""
    if (char not in _TC_TRIM and char not in _TC_SPECKS
            and char not in "𥼿𧺏𥍕𣒗𲳟𦗵𲛊𣑁𢒈𦝮𦃴𠶽𣕩𣨁𬒛𦀠"):
        return

    points = glyph.coordinates
    ends = glyph.endPtsOfContours
    rings = [list(range(start + 1, end + 1)) for start, end in zip([-1] + ends[:-1], ends)]

    def check(index, xy):
        if index >= len(points) or points[index] != xy:
            raise ValueError(f"Unexpected Plangothic outline for {char}")

    if char in _TC_TRIM:
        start, stop, expected = _TC_TRIM[char]
        check(start + 1, expected)
        rings = [[i for i in ring if not start <= i < stop] for ring in rings]
        if char == "𫱃":
            check(19, (411, 335))
            check(51, (411, 335))
            rings[1] = list(range(7, 19))
            rings.append([*range(19, 41), *range(45, 51)])
        elif char == "𦶲":
            # Widen the joins of the small box under the grass radical.
            # Its bottom bar barely overlaps the sides even at Regular.
            check(75, (402, 382))
            points[75], points[76] = (466, 382), (66, 382)
            rings[4] = [*range(64, 73), 75, 76]
        elif char == "𢑘":
            check(38, (711, 263))
            points[38], points[39] = (747, 263), (771, 243)
    elif char in _TC_SPECKS:
        index, expected = _TC_SPECKS[char]
        check(rings[index][0], expected)
        del rings[index]
        if char == "𱧿":
            # The lid and lower box meet on a four-unit edge.
            check(36, (871, 625))
            rings[5] = [26, 27, *range(36, 56)]
            rings.append(list(range(28, 36)))
    elif char == "𢒈":
        # Two strokes of 彡 touch the bars of 井 at single corners.
        check(15, (561, 599))
        check(39, (571, 313))
        rings[0] = [*range(15), *range(26, 30), *range(40, 56)]
        rings.extend([list(range(15, 25)), list(range(30, 39))])
    elif char == "𣑁":
        # As in 𲛊, remove the tiny counter at the turn and detach the dot.
        check(0, (451, 362))
        check(65, (450, 362))
        check(81, (669, 697))
        rings[4] = [*range(65, 75), *range(82, 99)]
        rings.append(list(range(75, 81)))
        del rings[0]
    elif char == "𦀠":
        check(102, (441, 405))
        check(140, (441, 404))
        rings[8] = list(range(108, 141))
        del rings[7]
    elif char in "𦝮𦃴":
        # Both use the same retraced corner in 民.
        ring = rings[7 if char == "𦝮" else 5]
        check(ring[33], (433, 304))
        check(rings[-1][0], (433, 304))
        del ring[33:37]
        rings.pop()
        if char == "𦃴":
            check(101, (59, 466))
            check(132, (66, 240))
            rings[12] = [101, *range(105, 133), *range(136, 143)]
            del rings[13], rings[11]
    elif char == "𠶽":
        # Keep a single corner at the upper turn in each 幺.
        check(37, (670, 570))
        check(84, (373, 558))
        rings[3] = list(range(39, 76))
        rings[4] = [*range(78, 85), *range(94, 120)]
    elif char == "𣕩":
        check(84, (419, 99))
        check(90, (86, 21))
        del rings[6:]
    elif char == "𣨁":
        # A one-unit overlap along the adjacent top bars.
        check(35, (422, 728))
        check(66, (423, 728))
        rings[0] = [*range(36), *range(67, 86)]
        rings.append(list(range(36, 67)))
    elif char == "𬒛":
        # Separate the cover 冖 from 巾 at the nearly touching corners.
        check(68, (429, 225))
        check(82, (865, 226))
        rings[5] = [*range(57, 69), 8, 9, 84, 85, *range(73, 82)]
        rings[6] = [69, 70, 71, 72, 82, 83, 10, 11]
        del rings[2]
    elif char == "𥼿":
        # Separate 臣 and the 女 of 安, omitting two hairline diagonals.
        check(66, (272, 241))
        rings[4] = [*range(19, 29), 63, 64]
        rings.append(list(range(31, 59)))
    elif char == "𧺏":
        # The cutout in 也 doubles back into the vertical. Replace the
        # two coincident curves with their common inner corner.
        check(108, (592, 496))
        rings[1] = [*range(47, 56), 108, *range(59, 76), *range(79, 105)]
        rings.pop()
    elif char == "𥍕":
        # The dot of 肖 touches the box at a single point. Wind it as ink.
        check(102, (553, 333))
        check(108, (553, 333))
        rings[10] = [100, 101, *range(108, 128)]
        rings.append(list(range(107, 101, -1)))
    elif char in "𣒗𲳟":
        # Omit pinholes and the retraced lower corner of 去.
        start = rings[3][0]
        check(start, (378, -37))
        rings[3] = rings[3][3:-3]
        del rings[1]
        if char == "𣒗":
            check(0, (228, 547))
            del rings[0]
    elif char == "𲛊":
        check(7, (451, 362))
        check(76, (450, 362))
        del rings[1]
        rings[-1] = [*range(77, 86), *range(93, 111)]
        rings.append(list(range(87, 93)))
    elif char == "𦗵":
        # At three nearly coincident joins, separate 耳, the two boxes,
        # and 木 so the thinner masters can retain open gaps.
        check(16, (655, 344))
        check(41, (429, 211))
        rings[3] = list(range(41, 61))
        rings.extend([list(range(13, 17)), list(range(17, 21)),
                      [*range(21, 41), 60, 61, 62, 63]])

    indices = [i for ring in rings for i in ring]
    glyph.coordinates = GlyphCoordinates(points[i] for i in indices)
    glyph.flags = bytearray(glyph.flags[i] for i in indices)
    glyph.numberOfContours = len(rings)
    glyph.endPtsOfContours = [n - 1 for n in accumulate(map(len, rings))]


def clean_contours(glyph, char):
    # These Plangothic 2.9.5795 strokes wind like counters. They get
    # thinner as weight increases unless reversed before offsetting.
    reverse = {
        "𬣣": 1, "𬣤": 1, "𬣥": 2, "𬣛": 2, "𬣠": 3, "𬣚": 2,
        "𩑹": 6, "𡘿": 2, "𥢝": 7, "𩈛": 7, "𥁥": 1, "𣢇": 0, "𧬮": 0,
    }.get(char)
    if reverse is not None:
        start = glyph.endPtsOfContours[reverse - 1] + 1 if reverse else 0
        stop = glyph.endPtsOfContours[reverse] + 1
        glyph.coordinates[start:stop] = glyph.coordinates[start:stop][::-1]
        glyph.flags[start:stop] = glyph.flags[start:stop][::-1]
    if char == "𧬮":
        # The two components meet at a duplicated on-curve point. Split
        # the shared path, then wind the left box around its counter.
        if glyph.coordinates[20] != glyph.coordinates[49] or glyph.endPtsOfContours[4] != 51:
            raise ValueError("Unexpected Plangothic contours for 𧬮")
        for data in (glyph.coordinates, glyph.flags):
            data[16:52] = (data[16:20] + data[49:52])[::-1] + data[20:49]
        glyph.endPtsOfContours.insert(4, 22)
        glyph.numberOfContours += 1
    # Five source glyphs have a stray two-point line with no ink.
    ends = glyph.endPtsOfContours
    for i in reversed(range(len(ends))):
        start = ends[i - 1] + 1 if i else 0
        size = ends[i] + 1 - start
        if size < 3:
            for _ in range(size):
                del glyph.coordinates[start], glyph.flags[start]
            ends[i:] = [end - size for end in ends[i + 1:]]
            glyph.numberOfContours -= 1


def offset_vectors(points, endpoints):
    """Offset TrueType control polygons without changing their point topology."""
    vectors = []
    area = length = start = 0
    for end in endpoints:
        ring = points[start:end + 1]
        normals = []
        ring_area = ring_length = 0
        for (x, y), (u, v) in zip(ring, ring[1:] + ring[:1]):
            size = hypot(u - x, v - y)
            # TrueType's filled side is on the right, including around counters.
            normals.append(((y - v) / size, (u - x) / size) if size else (0, 0))
            ring_area += y * u - x * v
            ring_length += size
        area += ring_area
        length += ring_length
        # Cap inward movement on narrow counters to avoid filling them
        # in bold. Use the same estimate for small isolated strokes in Thin.
        limit = .45 * abs(ring_area) / ring_length if ring_length else 0
        for (a, b), (c, d) in zip(normals[-1:] + normals[:-1], normals):
            # Intersect the two displaced edges. Limit the miter on acute hooks.
            scale = 1 / max(.65, 1 + a * c + b * d)
            vectors.append(((a + c) * scale, (b + d) * scale, limit, ring_area < 0))
        start = end + 1
    # Twice the ink area divided by perimeter approximates the average stem.
    # Dense characters have finer strokes and need less movement in both directions.
    return vectors, area / length, length


def masters(glyph, skew, *, limit_density=False):
    points = glyph.coordinates[:]
    vectors, stem, length = offset_vectors(points, glyph.endPtsOfContours)

    def master(radius):
        out = []
        for (x, y), (dx, dy, limit, counter) in zip(points, vectors, strict=True):
            distance = min(radius, limit) if counter else max(radius, -limit)
            v = (y + distance * dy - 380) * .93
            out.append((round(500 + (x + distance * dx - 500) * .98 + skew * v), round(365 + v)))
        return out

    glyph.coordinates = GlyphCoordinates(master(0))
    glyph.flags[0] |= flagOverlapSimple
    thin = master(-max(4, min(21, (stem - 25) / 2)))
    radius = max(11, min(24, (stem - 20) / 2))
    if limit_density:
        # Estimate the white space available per unit of contour length.
        # Keep narrow gaps between adjacent strokes open in dense forms
        # such as 𰪣 and 𪚥, where individual counters alone are a poor guide.
        box = (glyph.xMax - glyph.xMin) * (glyph.yMax - glyph.yMin)
        space = box / length - stem / 2
        radius = min(radius, max(4, .60 * (space - 15)))
    bold = master(radius)
    return variations(glyph, thin, bold)


def extend(font, cmap, paths, skew):
    unihan, *sources = paths
    # Keep the two supplementary forms mapped in Unicode 17 but no longer
    # listed as simplified variants in 18. The third, 鼗, is in the base.
    repertoire = simplified_variants(unihan) | {0x2B515, 0x2B37E}
    add_missing(font, cmap, sources, skew, repertoire, "sc")


def add_missing(font, cmap, sources, skew, repertoire, prefix):
    """Derive three compatible masters from Plangothic's one-weight outlines."""
    missing = repertoire - cmap.keys()
    glyf, hmtx, gvar = font["glyf"], font["hmtx"], font["gvar"].variations
    for path in sources:
        with TTFont(path, lazy=True) as source:
            mapping = source.getBestCmap()
            drawn = {}
            if source["head"].unitsPerEm != 1000:
                raise ValueError(f"Expected 1000 units per em in {path}")
            for cp in sorted(missing & mapping.keys()):
                # Compatibility ideographs can share one source glyph. Do
                # not apply the optical fit twice to a shared outline.
                if mapping[cp] in drawn:
                    cmap[cp] = drawn[mapping[cp]]
                    missing.remove(cp)
                    continue
                glyph = source["glyf"][mapping[cp]]
                if glyph.numberOfContours <= 0:
                    raise ValueError(f"Expected simple outline for U+{cp:X}")
                if prefix == "tc":
                    clean_tc_contours(glyph, chr(cp))
                elif prefix == "sc":
                    clean_sc_contours(glyph, chr(cp))
                clean_contours(glyph, chr(cp))
                name = f"{prefix}.u{cp:X}"
                gvar[name] = masters(glyph, skew, limit_density=True)
                glyph.recalcBounds(glyf)
                glyf[name] = glyph
                hmtx[name] = 1000, glyph.xMin
                cmap[cp] = drawn[mapping[cp]] = name
                missing.remove(cp)
    if missing:
        raise ValueError(f"Missing {len(missing)} {prefix} characters, first U+{min(missing):X}")
