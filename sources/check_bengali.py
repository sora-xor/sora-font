"""Check Bengali coverage, shaping and interpolated outlines in Sora binaries."""

import argparse
from io import BytesIO
from pathlib import Path
from unicodedata import category, normalize

import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib import TTFont

from metadata import WEIGHTS

# The 96 assigned Bengali characters and the two shared danda signs.
REQUIRED = {cp for cp in range(0x0980, 0x0A00) if category(chr(cp)) != "Cn"} | {0x0964, 0x0965}
LAYOUT = {
    "GSUB": set("akhn blwf cjct half init nukt pstf rlig rphf tnum".split()),
    # The Indic web subset keeps mark-to-mark attachments under abvm/blwm.
    "GPOS": {"abvm", "blwm", "dist", "mark"},
}


def shape(font, text, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.direction, buf.script, buf.language = "ltr", "Beng", "bn"
    hb.shape(font, buf, features)
    run = [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
           for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    # The probes use hasanta only inside conjuncts where it must be consumed.
    invalid = {0, font.get_nominal_glyph(0x25CC), font.get_nominal_glyph(0x09CD)}
    if not run or any(gid in invalid for gid, *_ in run):
        raise ValueError(f"Missing glyph, dotted circle or unformed conjunct in {text!r}")
    return run


def check_marks(font):
    # Measure the positioned ink, allowing for the italic overhang. Some
    # lower vowel strokes join the base, while others sit entirely below it.
    for text in ("র্ক", "কঁ", "কু", "কূ", "কৃ"):
        run = shape(font, text)
        if len(run) != 2 or run[0][0] != font.get_nominal_glyph(ord("ক")) or run[1][1]:
            raise ValueError(f"Expected KA and one nonspacing mark in {text!r}: {run}")
        (base, width, x, y), (mark, _, dx, dy) = run
        body, ink = font.get_glyph_extents(base), font.get_glyph_extents(mark)
        if not ink or not ink.width or not ink.height or (dx, dy) == (0, 0):
            raise ValueError(f"Blank or unpositioned Bengali mark in {text!r}")
        center = width + dx + ink.x_bearing + ink.width / 2
        left, top = x + body.x_bearing, y + body.y_bearing
        high = dy + ink.y_bearing
        above = text in ("র্ক", "কঁ")
        placed = high + ink.height > top if above else high + ink.height < top + body.height
        if not left < center < left + body.width or not placed:
            raise ValueError(f"Misplaced Bengali mark in {text!r}: {run}")


def check_bengali(font):
    for table, required in LAYOUT.items():
        scripts = font.face.get_table_script_tags(table)
        for tag in ("beng", "bng2"):
            if tag not in scripts:
                raise ValueError(f"Missing {tag} script in {table}")
            idx = scripts.index(tag)
            missing = required.difference(font.face.get_language_feature_tags(table, idx))
            if missing:
                raise ValueError(f"Missing {tag} features in {table}: {sorted(missing)}")
            # Arabic shares init and rlig. Keep its language rules in script arab.
            languages = {lang.strip() for lang in font.face.get_script_language_tags(table, idx)}
            if languages & {"ARA", "URD"}:
                raise ValueError(f"Arabic or Urdu language rules attached to {tag} in {table}")
    for cp in sorted(REQUIRED):
        gid = font.get_nominal_glyph(cp)
        box = font.get_glyph_extents(gid) if gid else None
        if not box or not box.width or not box.height:
            raise ValueError(f"Missing or blank Bengali glyph U+{cp:04X}")
        if not category(chr(cp)).startswith("M") and font.get_glyph_h_advance(gid) <= 0:
            raise ValueError(f"Missing Bengali advance for U+{cp:04X}")

    for text in ("বাংলা", "চাঁদ", "সূর্য", "শক্তি", "প্রজ্ঞা", "ক্ষ্ম", "শ্রেণি", "ব্যঞ্জনবর্ণ।"):
        shape(font, text)
    for text in ("ক্ষ", "জ্ঞ", "ত্র", "ক্র", "ক্য", "ঙ্ক", "স্ত্র"):
        nominal = {font.get_nominal_glyph(ord(c)) for c in text}
        if not any(gid not in nominal for gid, *_ in shape(font, text, liga=False)):
            raise ValueError(f"Missing Bengali conjunct form in {text!r}")

    # I and E precede KA. O and AU add a second part on its right.
    ka = font.get_nominal_glyph(ord("ক"))
    for text, count in (("কি", 2), ("কে", 2), ("কো", 3), ("কৌ", 3)):
        run = shape(font, text)
        if len(run) != count or run[1][0] != ka or any(width <= 0 for _, width, *_ in run):
            raise ValueError(f"Wrong Bengali vowel order or advance in {text!r}: {run}")
    for text in ("কো", "কৌ", "ড়", "ঢ়", "য়"):
        if shape(font, text) != shape(font, normalize("NFD", text)):
            raise ValueError(f"Different shaping for decomposed {text!r}")
    check_marks(font)

    for tabular in (False, True):
        figures = shape(font, "০১২৩৪৫৬৭৮৯৳", tnum=tabular)
        if len(figures) != 11 or len({gid for gid, *_ in figures}) != 11:
            raise ValueError(f"Expected ten distinct Bengali figures and taka with tnum={tabular}")
        if tabular and {w for _, w, *_ in figures} != {676}:
            raise ValueError("Bengali tabular digits and taka must match Sora’s 676-unit Latin figures")


def check_bengali_variation(font):
    # Include substituted conjuncts and positioned marks, not only cmap entries.
    probe = hb.Font(font.face)
    for text in ("ক", "০", "ক্ষ", "র্ক", "কু"):
        for gid, *_ in shape(font, text):
            area = 0
            for weight in (100, 400, 800):
                probe.set_variations({"wght": weight})
                pen = AreaPen()
                probe.draw_glyph_with_pen(gid, pen)
                if abs(pen.value) <= area:
                    raise ValueError(f"Expected heavier Bengali ink in {text!r} at {weight}")
                area = abs(pen.value)


def check_file(path):
    if path.suffix == ".woff2":
        data = BytesIO()
        with TTFont(path, recalcTimestamp=False) as source:
            source.flavor = None
            source.save(data)
        font = hb.Font(hb.Face(data.getvalue()))
    else:
        font = hb.Font(hb.Face(path.read_bytes()))
    for weight in [*WEIGHTS, 375, 625] if font.face.axis_infos else [None]:
        if weight:
            font.set_variations({"wght": weight})
        try:
            check_bengali(font)
        except ValueError as exc:
            raise ValueError(f"{path} (wght={weight}): {exc}") from exc
    if font.face.axis_infos:
        check_bengali_variation(font)


if __name__ == "__main__":
    from check import ROOT, files

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts", help="font file or build directory")
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    paths = [args.fonts]
    if args.fonts.is_dir():
        paths = [args.fonts / rel for rel, _, _ in files(args.variable_only)]
    for path in paths:
        check_file(path)
    print(f"Passed Bengali coverage, shaping and weight checks for {len(paths)} files.")
