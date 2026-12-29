"""Regression tests for Sora's full family, across desktop and web formats."""

import argparse
import json
import unicodedata
from hashlib import sha256
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from check import ROOT, files, load_font, require
from extensions.main_layout import has_language_sets
from metadata import WEIGHTS
from package_multilingual import REPERTOIRE, SCRIPTS

# The two indices identify unrelated pieces of ink in visual order.
# Do not flag the overlaps within a cursive join or a continuous headline.
CASES = (
    ("ga", "ḃl", 1, 2),
    ("en", "x́i", 1, 2),
    ("hi", "(जादू)", -2, -1),
    ("ne", "(काठमाडौँ)", -2, -1),
    ("ar", "(تُفَّاحٌ)", -3, -1),
    ("th", "ใช้สิทธิ์ปั๊มบัตร", 8, 11),
    ("th", "ชี้ปั๊บ", 2, 5),
    ("th", "(จิ๊)", 3, 4),
    ("km", "ហឺរីរ៉ូ", 3, 5),
    ("km", "(រ៉្វា)", 0, 3),
    ("am", "፳–፴", 1, 2),
    ("am", "፳—፴", 1, 2),
    ("am", "፳;፴", 1, 2),
    ("am", "፳,ጄ", 1, 2),
    ("bn", "(মেনু)", -2, -1),
)
SPLIT = (("en", "("), ("bn", "মেনু"), ("en", ")"))
NEW_GRID = (0x09F2, 0x09FB, 0xA838, *range(0x1090, 0x109A), *range(0xA9F0, 0xA9FA))


def shape(font, lang, text, **features):
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    b.language = lang
    if lang == "en":
        b.script = "Latn"
    hb.shape(font, b, features)
    require(all(i.codepoint for i in b.glyph_infos), f"Missing glyph in {text!r}")
    return list(zip(b.glyph_infos, b.glyph_positions))


def placed(font, runs, **features):
    x = 0
    outlines = []
    for lang, text in runs:
        for glyph, pos in shape(font, lang, text, **features):
            ink = pathops.Path()
            font.draw_glyph_with_pen(glyph.codepoint, ink.getPen())
            ink.simplify()
            outlines.append(ink.transform(translateX=x + pos.x_offset, translateY=pos.y_offset))
            x += pos.x_advance
    return outlines


def clearance(outlines, i, j, text):
    area = abs(pathops.op(outlines[i], outlines[j], pathops.PathOp.INTERSECTION).area)
    require(area < .01, f"Collision in {text!r} at {i}, {j} ({area:.3f} square units)")


def check_figures(font, repertoire):
    def widths(lang, text):
        return [p.x_advance for _, p in shape(font, lang, text, tnum=True)]
    cell, = widths("en", "0")
    require(cell == 676, f"Unexpected tabular cell width {cell}")
    for cp in repertoire:
        if unicodedata.category(chr(cp)) in ("Nd", "Sc"):
            require(widths("und", chr(cp)) == [cell], f"Non-tabular U+{cp:04X}")
    for lang, text in (("bn", "৲১২৩"), ("bn", "৻১২৩"), ("bn", "৳১২৩"), ("hi", "꠸१२३"),
                       ("hi", "₹१२३"), ("ba", "₽123"), ("shn", "႐႑႒႓႔႕႖႗႘႙"),
                       ("my", "꧰꧱꧲꧳꧴꧵꧶꧷꧸꧹")):
        require(widths(lang, text) == [cell] * len(text), f"Uneven grid for {text!r}")
    for start in (0x1090, 0xA9F0):
        digits = "".join(map(chr, range(start, start + 10)))
        paths = placed(font, [("my", digits)], tnum=True)
        for i in range(9):
            clearance(paths, i, i + 1, digits)
    for cp in NEW_GRID:
        regular, = shape(font, "und", chr(cp), tnum=False)
        tabular, = shape(font, "und", chr(cp), tnum=True)
        require(regular[0].codepoint != tabular[0].codepoint and
                font.get_glyph_extents(tabular[0].codepoint).width > 0,
                f"Missing tabular alternate for U+{cp:04X}")


def check_language_sets(font):
    """Check the fallback when the shaper gives the font default Latin."""
    def run(lang, text, **features):
        return [(g.codepoint, p.x_advance, p.x_offset, p.y_offset)
                for g, p in shape(font, lang, text, **features)]

    # Both strings include fi and cedillas. Each set must leave the other
    # language's distinguishing forms alone, even with ss01 enabled.
    for text in ("ŞşŢţ ȘșȚț Iıİi fi film affix", "S\u0327s\u0327T\u0327t\u0327 fi"):
        for tag, lang in (("ss02", "crh"), ("ss03", "mo")):
            for alternate in (False, True):
                expected = run(lang, text, ss01=alternate)
                require(expected != run("und", text, ss01=alternate),
                        f"Missing automatic forms for {lang}")
                for requested in ("und", "en", lang):
                    actual = run(requested, text, ss01=alternate, **{tag: True})
                    require(actual == expected,
                            f"Unexpected {tag} shaping for {requested} with ss01={alternate}")


def check_setting(font, repertoire):
    for lang, text, i, j in CASES:
        clearance(placed(font, [(lang, text)]), i, j, text)
    clearance(placed(font, SPLIT), -2, -1, SPLIT)
    check_figures(font, repertoire)
    for text in ("է՞", "ﬕ՞"):
        base, mark = placed(font, [("hy", text)])
        require(mark.bounds[0] < base.bounds[2], f"Raised sign outside {text!r}")
    for word, index in (("ᠨᡳᠶᡝᠩᠨᡳᠶᡝᡵᡳ", 4), ("ᠠᡶᠠᠩᡤᠠᠯᠠ", 3)):
        def cluster(lang):
            return [i.codepoint for i, _ in shape(font, lang, word) if i.cluster == index]
        require(cluster("mnc") and cluster("mnc") != cluster("mn"), f"Unlocalized cluster in {word}")

    # DirectWrite can select the default NA for Manchu. The combining
    # sign must clear either form even with optional kerning disabled.
    for lang in ("mn", "mnc"):
        for kerning in (True, False):
            pair = placed(font, [(lang, "ᠨᢩ")], kern=kerning)
            clearance(pair, 0, 1, f"ᠨᢩ {lang} kern={kerning}")

    def ids(text, **features):
        return [g.codepoint for g, _ in shape(font, "en", text, **features)]

    for tnum in (False, True):
        require(ids("2026 1/2", frac=True, tnum=tnum) ==
                ids("2026 ", tnum=tnum) + ids("1", numr=True) + ids("⁄") + ids("2", dnom=True),
                "Fraction feature changes unrelated year")


def check_one(path, weight, *, require_language_sets=False):
    font = load_font(path)
    repertoire = set(font.face.unicodes)
    with TTFont(path, lazy=True) as tt:
        require(tt["name"].getBestFamilyName() == "Sora", "Unexpected family")
        scripts = set(tt["meta"].data["slng"].split(", "))
        sets = has_language_sets(tt)
        require(sets or not require_language_sets, f"Missing ss02 and ss03 in {path.name}")
    require(SCRIPTS <= scripts, f"{path.name} is missing {sorted(SCRIPTS - scripts)}")
    require(REPERTOIRE <= repertoire, f"{path.name} lacks {sorted(REPERTOIRE - repertoire)[:8]}")
    weights = [weight] if weight else list(WEIGHTS) + [375, 625]
    for w in weights:
        if not weight:
            font.set_variations({"wght": w})
        try:
            check_setting(font, repertoire)
            if sets:
                check_language_sets(font)
        except Exception as exc:
            raise ValueError(f"{path.name} at {w} — {exc}") from exc
    return dict(sha256=sha256(path.read_bytes()).hexdigest(), weights=weights,
                codes=len(repertoire), scripts=sorted(scripts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--require-language-sets", action="store_true",
                        help="Require the named ss02 and ss03 controls on every face")
    args = parser.parse_args()
    results = {str(rel): check_one(args.fonts / rel, w, require_language_sets=args.require_language_sets)
               for rel, _, w in files()}
    if args.report:
        args.report.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Correctness checks passed on {len(results)} files, "
          f"{sum(len(x['weights']) for x in results.values())} settings.")
