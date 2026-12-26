"""Check clearance between positional jamo in modern and historical blocks."""

import argparse
from itertools import combinations, product
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from check_korean import LEADING, SYLLABLES, TRAILING, VOWELS, shape


def modern_pairs(path):
    """Identify the two or three component drawings in every syllable."""
    pairs = {}
    with TTFont(path, lazy=True) as ttf:
        letters = ttf.getBestCmap()
        for char in SYLLABLES:
            glyph = ttf["glyf"][letters[ord(char)]]
            ids = [ttf.getGlyphID(c.glyphName) for c in glyph.components]
            for pair in combinations(ids, 2):
                pairs.setdefault(pair, char)
    return pairs


def historical_pairs(font):
    """Exercise all positional pairs without enumerating 1.6 million blocks.

    Vowel and final substitution depend on vowel class and presence of a
    coda. A historical neighbour forces these forms for modern letters too.
    """
    pairs = {}
    groups = set()
    for vowel in VOWELS:
        finals = {}
        for tail in TRAILING:
            text = "ᅀ" + vowel + tail
            (_, _), (middle, _), (end, _) = shape(font, text)
            pairs[middle, end] = text
            finals[tail] = end
        for lead in LEADING.replace("\u115f", ""):
            text = lead + vowel + "ᇫ"
            (start, _), (middle, _), (end, _) = shape(font, text)
            pairs[start, middle] = text
            modern_lv = lead <= "ᄒ" and "ᅡ" <= vowel <= "ᅵ"
            group = start, end, modern_lv
            if group not in groups:
                groups.add(group)
                for tail, gid in finals.items():
                    if not (modern_lv and tail <= "ᇂ"):
                        pairs[start, gid] = lead + vowel + tail
            open_block = shape(font, text[:-1])
            if len(open_block) == 2:
                pairs[open_block[0][0], open_block[1][0]] = text[:-1]
    return pairs


def clearance(a, b):
    l, bottom, r, top = a
    left, low, right, high = b
    return max(left - r, l - right, low - top, bottom - high)


def check_pairs(font, pairs, weight):
    """Bounding boxes reject distant pairs before exact outline testing."""
    paths, boxes, contours, expanded = {}, {}, {}, {}
    for (a, b), text in pairs.items():
        for gid in (a, b):
            if gid in paths:
                continue
            path = pathops.Path()
            font.draw_glyph_with_pen(gid, path.getPen())
            if not font.get_glyph_h_advance(gid):
                path = path.transform(translateX=1000)
            path.simplify()
            paths[gid] = path
            boxes[gid] = path.bounds
            contours[gid] = [c.bounds for c in path.contours]
        if clearance(boxes[a], boxes[b]) >= 10:
            continue
        if all(clearance(x, y) >= 10 for x, y in product(contours[a], contours[b])):
            continue
        if a not in expanded:
            edge = pathops.Path()
            edge.addPath(paths[a])
            edge.stroke(20, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
            edge.convertConicsToQuads(.25)
            expanded[a] = edge
        for path in (paths[a], expanded[a]):
            collision = pathops.op(path, paths[b], pathops.PathOp.INTERSECTION)
            if collision.area > .01:
                raise ValueError(f"Jamo too close in {text!r} at {weight} (glyphs {a} and {b})")


def check_spacing(path):
    font = hb.Font(hb.Face(path.read_bytes()))
    modern = modern_pairs(path)
    historical = historical_pairs(font)
    for weight in (100, 400, 635, 800):
        font.set_variations({"wght": weight})
        for pairs in (modern, historical):
            check_pairs(font, pairs, weight)
    print(f"Passed {path.name} ({len(modern):,} modern and {len(historical):,} historical pairs, four weights)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, nargs="+")
    for path in parser.parse_args().fonts:
        check_spacing(path)
