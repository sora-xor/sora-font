"""Verify every shipped WOFF2 against its desktop TrueType source."""

import argparse
from pathlib import Path

from fontTools.ttLib import TTFont


def verify_pair(desktop, web):
    with TTFont(desktop, lazy=True) as ttf, TTFont(web, lazy=True) as woff:
        if ttf.flavor is not None or woff.flavor != "woff2":
            raise ValueError(f"Wrong file format for {desktop} or {web}")
        tags = set(ttf.reader.keys())
        if tags != set(woff.reader.keys()) or not {"head", "loca", "glyf", "cmap"} <= tags:
            raise ValueError(f"{web} has different or missing TrueType tables")
        # WOFF2 can repack outlines, changing their offsets and file checksum.
        # It sets head.flags bit 11 to record the lossless transformation.
        for tag in sorted(tags - {"glyf", "loca"}):
            a, b = ttf.reader[tag], woff.reader[tag]
            if tag == "head":
                a, b = normalize_head(a), normalize_head(b)
            if a != b:
                raise ValueError(f"{web} differs from {desktop.name} in {tag}")
        count = ttf["maxp"].numGlyphs
        if ttf.reader["glyf"] != woff.reader["glyf"] or ttf.reader["loca"] != woff.reader["loca"]:
            left, right = ttf["glyf"], woff["glyf"]
            for name in ttf.getGlyphOrder():
                # Compare canonical data, including component flags, overlap
                # bits, point coordinates and TrueType instructions.
                a = left[name].compile(left, recalcBBoxes=False)
                b = right[name].compile(right, recalcBBoxes=False)
                if a != b:
                    raise ValueError(f"{web} differs from {desktop.name} at glyph {name}")
        return count


def normalize_head(data):
    # Offset 8 is checkSumAdjustment. Offset 16 starts the big-endian flags.
    return data[:8] + data[12:16] + bytes([data[16] & ~0x08]) + data[17:]


def verify(fonts, variable_only=False, specimen=None):
    from check import files

    count = glyphs = 0
    for rel, _, weight in files(variable_only):
        if rel.suffix != ".woff2":
            continue
        desktop = fonts / ("variable" if weight is None else "ttf") / rel.with_suffix(".ttf").name
        web = fonts / rel
        glyphs += verify_pair(desktop, web)
        count += 1
        if specimen and weight is None and (specimen / rel.name).read_bytes() != web.read_bytes():
            raise ValueError(f"Stale specimen copy of {web}")
    print(f"Matched {count} WOFF2/TTF pairs and {glyphs:,} glyphs, including layout, hints and metadata.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--specimen", type=Path, help="Directory containing the two specimen WOFF2 files")
    args = parser.parse_args()
    verify(args.fonts, args.variable_only, args.specimen)
