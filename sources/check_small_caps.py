"""Check the Latin small capitals in a release fonts folder or one binary."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from unicodedata import name, normalize

import pathops

from check import files, glyph_positions, load_font, require, shape
from metadata import WEIGHTS

MARKS = "Ẹ́ ẹ̀ ọ́ Ọ̀ ị́ Ị̀ Ụ̃ ụ̀ ɛ́ Ɔ̀ ɓ́ Ɓ́ Ɗ́ Ƙ́ ɲ́ Ə́ ə́ M̩ m̩ n̩ N̩ m̉ ṃ ǒ̩ Ǒ̩".split()
# smcp alone lets us check two small caps and both orders of a mixed pair.
PAIRS = "íì ǐĭ ĩï ơî ửî ếî ƙƴ fɓ fɗ ỉï Îǐ Tî Kæ Ƙî ǐÎ íÎ tƁ îƳ".split()


def contours(font, gid):
    # Compare the number of islands and counters independently. Ignore
    # sub-unit specks where a static export has rounded overlapping points.
    path = pathops.Path()
    font.draw_glyph_with_pen(gid, path.getPen())
    path.simplify()
    return sorted(p.clockwise for p in path.contours if p.area > 1)


def check_pair(font, text):
    x, ink = 0, []
    for info, pos in glyph_positions(font, text, smcp=True):
        path = pathops.Path()
        font.draw_glyph_with_pen(info.codepoint, path.getPen())
        path.simplify()
        ink.append(path.transform(translateX=x + pos.x_offset, translateY=pos.y_offset))
        x += pos.x_advance
    require(len(ink) == 2, f"Expected two letters for {text}")
    require(pathops.op(*ink, pathops.PathOp.INTERSECTION).area <= .1, f"Small cap collision in {text}")


def clearance(font, text):
    row = list(glyph_positions(font, text, smcp=True, c2sc=True))
    require(len(row) == 2, f"Expected a base and a combining mark for {text}")
    (base, pen), (mark, pos) = row
    a = font.get_glyph_extents(base.codepoint)
    b = font.get_glyph_extents(mark.codepoint)
    center = pen.x_advance + pos.x_offset + b.x_bearing + b.width / 2
    # A slanted accent can project beyond the narrow stem of I.
    require(mark.codepoint and not pos.x_advance and 0 < center < pen.x_advance,
            f"Misplaced mark in {text}")
    high = a.y_bearing + pen.y_offset
    top = b.y_bearing + pos.y_offset
    gap = high + a.height - top if text[-1] in "\u0323\u0329" else top + b.height - high
    require(gap >= 14, f"Insufficient clearance in {text} ({gap})")
    return gap


def check_weight(font, letters):
    caps = {ch: shape(font, ch, c2sc=True) for ch in letters if ch.isupper()}
    require(len({row[0][0] for row in caps.values()}) == 197, "Expected 197 distinct small caps")
    for ch, row in caps.items():
        gid, width = row[0]
        source = font.get_nominal_glyph(ord(ch))
        require(len(row) == 1 and gid and width > 0 and gid != source, f"Missing c2sc for {ch}")
        ink = contours(font, gid)
        require(ink and ink == contours(font, source), f"Changed counters or detached accents for {ch}")
    x = font.get_glyph_extents(font.get_nominal_glyph(ord("x")))
    h = font.get_glyph_extents(caps["H"][0][0])
    require(x.y_bearing < h.y_bearing < font.get_glyph_extents(font.get_nominal_glyph(ord("H"))).y_bearing,
            "Small cap height outside x-height to cap-height range")
    for ch in letters:
        upper = {"ß": "ẞ", "ȷ": "J"}.get(ch, ch.upper())
        expected = shape(font, upper, c2sc=True)
        plain = shape(font, ch)
        small = shape(font, ch, smcp=True)
        require(small == (expected if ch.islower() else plain), f"Incorrect smcp for {ch}")
        require(shape(font, ch, c2sc=True) == (plain if ch.islower() else expected), f"Incorrect c2sc for {ch}")
        for text in {ch, normalize("NFD", ch)}:
            require(shape(font, text, smcp=True, c2sc=True) == expected, f"Incorrect small caps for {text}")
    for lang in ("az", "tr"):
        require(shape(font, "i", language=lang, smcp=True) == caps["İ"] and
                shape(font, "ı", language=lang, smcp=True) == caps["I"], f"Dotted i error for {lang}")
    require(shape(font, "fi", smcp=True) == shape(font, "FI", c2sc=True), "Unexpected fi ligature")
    for text in PAIRS:
        check_pair(font, text)
    return min(clearance(font, text) for text in MARKS)


def inspect(path):
    font = load_font(path)
    letters = [chr(cp) for cp in font.face.unicodes if name(chr(cp), "").startswith("LATIN ") and chr(cp).isalpha()]
    require(len(letters) == 398 and set("ƟɵǐǏǒǑ") <= set(letters), f"Unexpected Latin repertoire in {path}")
    weights = sorted([*WEIGHTS, 150, 350, 437, 575, 625]) if font.face.has_var_data else [None]
    gaps = []
    for weight in weights:
        if weight:
            font.set_variations({"wght": weight})
        try:
            gaps.append(check_weight(font, letters))
        except ValueError as error:
            raise ValueError(f"{path.name} at {weight or 'static'}: {error}") from error
    return dict(sha256=sha256(path.read_bytes()).hexdigest(), weights=weights if weights[0] else "static",
                instances=len(weights), minimum_mark_gap=min(gaps))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("file", nargs="?", type=Path)
    source.add_argument("--fonts", type=Path, help="main, Cuneiform or on-demand web fonts folder")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.file:
        paths = [args.file]
    elif (args.fonts / "variable").is_dir():
        paths = [args.fonts / filename for filename, _, _ in files()]
    else:
        paths = [args.fonts / f"Sora-latin-cyrillic-{style}.woff2" for style in ("normal", "italic")]
    results = {p.name if args.file else str(p.relative_to(args.fonts)): inspect(p) for p in paths}
    count = sum(row["instances"] for row in results.values())
    report = dict(files=results, instances=count, letters_per_instance=398, small_caps_per_instance=197,
                  mark_samples=MARKS, pair_samples=PAIRS,
                  minimum_mark_gap=min(row["minimum_mark_gap"] for row in results.values()))
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Checked 398 Latin letters and 197 small caps across {count} instances in {len(paths)} files.")


if __name__ == "__main__":
    main()
