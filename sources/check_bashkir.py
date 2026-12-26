"""Verify Bashkir spacing and desktop/web parity in the shipping binaries."""

import argparse
from pathlib import Path
from unicodedata import category

import pathops
from fontTools.pens.recordingPen import RecordingPen

from check import (BASHKIR, ROOT, SIGNS, check_bashkir, check_currency, files,
                   glyph_positions, load_font, require, shape)
from metadata import variable_name

DASHES = ("–Ғ", "—Ғ")
PAIRS = DASHES + (";Ғ", ",Д", ";Д", ",З", ",Ҙ", ",У", "_Д", "_д", "_у")
MARKS = tuple(ch + "\u0326" for ch in "ҘҙҪҫңүдц") + ("б\u0301", "ф\u0301")
LETTERS = BASHKIR + BASHKIR.lower()
# Include older currency glyphs and the Sora sign in the parity check.
CURRENCIES = "$¢£¤¥៛€" + SIGNS + "\uE000"


def check_spacing(font):
    # Bounding boxes can overlap safely, for example next to a diagonal.
    # Intersect the ink after shaping, including GPOS offsets and kerning.
    for text in PAIRS + MARKS:
        check_pair(font, text)
    for text in DASHES:
        check_pair(font, text, case=True)


def check_pair(font, text, **features):
    glyphs = list(glyph_positions(font, text, language="ba", **features))
    require(len(glyphs) == 2 and all(g.codepoint for g, _ in glyphs), f"bad pair {text!r}")
    (_, first), (_, second) = glyphs
    if text in MARKS:
        require(second.x_advance == 0 and second.x_offset < 0, f"unattached mark {text!r}")
    dx = first.x_advance + second.x_offset - first.x_offset
    dy = second.y_offset - first.y_offset
    left, right = pathops.Path(), pathops.Path()
    for (info, _), path in zip(glyphs, (left, right)):
        font.draw_glyph_with_pen(info.codepoint, path.getPen())
    # Keep at least ten units between a dash and the crossbar of Ғ.
    if text in DASHES:
        dx -= 10
    placed = right.transform(1, 0, 0, 1, dx, dy)
    overlap = pathops.op(left, placed, pathops.PathOp.INTERSECTION)
    require(abs(overlap.area) < 0.01, f"insufficient clearance in {text!r} {features}")


def drawing(font, gid):
    pen = RecordingPen()
    font.draw_glyph_with_pen(gid, pen)
    return pen.value


def check_web_subset(path, codes, desktop):
    """Compare the letters and currency signs this CSS rule actually serves."""
    symbols = sorted(chr(cp) for cp in codes if category(chr(cp)) == "Sc" or cp == 0xE000)
    letters = [ch for ch in LETTERS if ord(ch) in codes]
    if not letters and not symbols:
        return
    web = load_font(path)
    if letters:
        require(len(letters) == len(LETTERS), f"Split Bashkir alphabet in {path.name}")
    # Subsetting renumbers glyphs. Compare the actual paths and advances.
    for weight in range(100, 801, 10):
        for font in (desktop, web):
            font.set_variations({"wght": weight})
        if letters:
            check_bashkir(web)
            check_spacing(web)
        for char in letters + symbols:
            for tabular in ((False, True) if char in symbols else (False,)):
                (gid, width), = shape(web, char, language="ba", tnum=tabular)
                (source, expected), = shape(desktop, char, language="ba", tnum=tabular)
                require(gid and source and width == expected and drawing(web, gid) == drawing(desktop, source),
                        f"{path.name} differs for {char} at {weight}, tnum={tabular}")


def check_instance(font, variable, desktop):
    check_bashkir(font)
    check_currency(font)
    check_spacing(font)
    for text, tabular in ((LETTERS, False), (CURRENCIES, False), (CURRENCIES, True)):
        run = shape(font, text, language="ba", tnum=tabular)
        reference = shape(variable, text, language="ba", tnum=tabular)
        if tabular:
            digit = shape(font, "0", tnum=True)[0][1]
            require(all(width == digit for _, width in run), "currency does not align with digits")
        require(all(gid for gid, _ in run) and len({gid for gid, _ in run}) == len(text),
                "missing or duplicate letter or sign")
        if desktop is not None:
            require(run == shape(desktop, text, language="ba", tnum=tabular),
                    "WOFF2 shaping differs from its desktop TTF")
        for char, (gid, width), (_, expected) in zip(text, run, reference, strict=True):
            # Static instances can round a fractional advance by one unit.
            require(abs(width - expected) <= 1, f"advance mismatch for {char}")
            if desktop is not None:
                require(drawing(font, gid) == drawing(desktop, gid), f"WOFF2 outline mismatch for {char}")


def check_family(root):
    variables = {italic: load_font(root / "variable" / (variable_name(italic) + ".ttf"))
                 for italic in (False, True)}
    paths = list(files())
    count = 0
    for rel, italic, weight in paths:
        font = load_font(root / rel)
        variable = variables[italic]
        desktop = None
        if rel.suffix == ".woff2":
            desktop = load_font(root / "ttf" / rel.with_suffix(".ttf").name) if weight else variable
        weights = [weight] if weight else range(100, 801, 10)
        for w in weights:
            variable.set_variations({"wght": w})
            if not weight:
                font.set_variations({"wght": w})
            try:
                check_instance(font, variable, desktop)
            except ValueError as error:
                raise ValueError(f"{rel} at {w}: {error}") from error
            count += 1
    print(f"Passed Bashkir and currency checks for {len(paths)} files at {count} instances, "
          f"including {count * (len(PAIRS) + len(MARKS) + len(DASHES)):,} spacing checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    check_family(parser.parse_args().fonts)
