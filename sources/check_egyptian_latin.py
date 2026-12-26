"""Proof Egyptian transliteration letters and editorial punctuation in built fonts."""

import argparse
from pathlib import Path
from unicodedata import normalize

import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen

LETTERS = "ꜢꜣꜤꜥꞼꞽḎḏṮṯẖḤḥḪḫḲḳḌḍṢṣṬṭḶḷṚṛẒẓŠšǺǻ"
BRACKETS = "⸢⸣⟨⟩⟦⟧⟪⟫"


def _shape(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    if not buf.glyph_infos or any(not info.codepoint for info in buf.glyph_infos):
        raise ValueError(f"Missing glyph in {text!r}")
    return [(info.codepoint, pos.x_advance, pos.x_offset, pos.y_offset)
            for info, pos in zip(buf.glyph_infos, buf.glyph_positions)]


def check_transliteration(font):
    """Check the current master or instance of a HarfBuzz font."""
    seen = set()
    for char in LETTERS + BRACKETS:
        gid = font.get_nominal_glyph(ord(char))
        if not gid or gid in seen or font.get_glyph_h_advance(gid) <= 0:
            raise ValueError(f"Missing or shared glyph for {char!r}")
        seen.add(gid)
        area = AreaPen()
        font.draw_glyph_with_pen(gid, area)
        if not area.value:
            raise ValueError(f"Empty outline for {char!r}")
    for left, right in zip(BRACKETS[::2], BRACKETS[1::2]):
        if _shape(font, left)[0][1] != _shape(font, right)[0][1]:
            raise ValueError(f"Unbalanced editorial pair {left}{right}")
    for sample in ("ꜥnḫ ḥtp ꜣḫ ꞽ", "ꜤNḪ ḤTP ꜢḪ Ꞽ", LETTERS):
        if _shape(font, sample) != _shape(font, normalize("NFD", sample)):
            raise ValueError(f"Decomposing marks changed {sample!r}")
    # A capital H with a line below has no precomposed code point. Exercise
    # GPOS directly on this form and analogous combinations for other marks.
    for base, mark in zip("HCTI", "\u0331\u0323\u032e\u0313"):
        (_, width, _, _), (gid, advance, dx, dy) = _shape(font, base + mark)
        box = font.get_glyph_extents(gid)
        center = width + dx + box.x_bearing + box.width / 2
        if advance or abs(center - width / 2) > 115:
            raise ValueError(f"Misplaced mark in {base + mark!r}")
        top = box.y_bearing + dy
        if mark == "\u0313":
            if top + box.height <= 730:
                raise ValueError("Comma above overlaps base")
        elif top > -20 or top + box.height < -290:
            raise ValueError("Below mark violates baseline or descender")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", nargs="+", type=Path)
    for path in parser.parse_args().fonts:
        font = hb.Font(hb.Face(path.read_bytes()))
        for weight in (100, 400, 700, 800) if font.face.axis_infos else (None,):
            if weight:
                font.set_variations({"wght": weight})
            check_transliteration(font)
        print("Passed transliteration in", path.name)


if __name__ == "__main__":
    main()
