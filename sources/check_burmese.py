"""Check Burmese coverage and actual Myanmar shaping in Sora binaries."""

import argparse
from io import BytesIO
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from metadata import WEIGHTS

# Myanmar, Myanmar Extended-A and Myanmar Extended-B.
MYANMAR = set(range(0x1000, 0x10A0)) | set(range(0xAA60, 0xAA80)) | set(range(0xA9E0, 0xA9FF))
DIGITS = "၀၁၂၃၄၅၆၇၈၉"


def shape(font, text, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = "my"
    hb.shape(font, buf, features)
    run = [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
           for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    # A valid syllable must consume its virama and never need a dotted circle.
    invalid = {0, font.get_nominal_glyph(0x1039), font.get_nominal_glyph(0x25CC)}
    if not run or any(gid in invalid for gid, *_ in run) or sum(g[1] for g in run) <= 0:
        raise ValueError(f"Broken Burmese syllable or missing glyph in {text!r}: {run}")
    return run


def _ink(font, text, **features):
    """Return positioned filled outlines in visual order, omitting spacers."""
    x = 0
    outlines = []
    for gid, advance, dx, dy in shape(font, text, **features):
        path = pathops.Path()
        font.draw_glyph_with_pen(gid, path.getPen())
        if path:
            path.simplify()
            outlines.append(path.transform(translateX=x + dx, translateY=dy))
        x += advance
    return outlines


def _touching(first, second, margin=1):
    # A medial ra can surround another glyph. Test the ink inside the
    # bounding boxes, including a one-unit margin for tangent outlines.
    left, bottom, right, top = first.bounds
    x0, y0, x1, y1 = second.bounds
    if right + margin <= x0 or x1 + margin <= left or top + margin <= y0 or y1 + margin <= bottom:
        return False
    edge = pathops.Path(first)
    edge.stroke(2 * margin, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    edge.convertConicsToQuads(0.1)
    return any(abs(pathops.op(path, second, pathops.PathOp.INTERSECTION).area) > 0.01
               for path in (first, edge))


# Each case gives the visible glyph count and two indices. The same
# pairs are checked using independently positioned DirectWrite glyphs.
CLEARANCE_CASES = (
    # Tall AA with asat must clear the following syllable.
    ("ပေါ်ရှိ", 6, 2, 5),
    ("ခေါ်ခြင်း", 8, 2, 3),
    ("အပေါ်စီး", 7, 3, 5),
    ("အရေးပေါ်နံပါတ်", 13, 6, 8),
    ("ပေါ်၌", 4, 2, 3),
    ("ပေါ်၆", 4, 2, 3),
    ("ပေါ်နိုင်", 8, 2, 4),
    ("ပေါ်နှုံ", 7, 2, 6),
    # Kinzi and tall AA, then NNYA and dot below.
    ("အင်္ဂါ", 4, 2, 3),
    ("ထည့်ပါ", 6, 1, 2),
    ("ကြည့်ပါ", 7, 2, 3),
    # Medial ra with a kinzi-vowel ligature or anusvara.
    ("သင်္ဂြိုလ်", 7, 1, 3),
    ("ကြံ", 3, 0, 2),
    # DirectWrite can keep a spacer before RA or a placeholder after HA.
    # Check the lower sign against the base and the upper sign against
    # the frame, excluding the deliberate joins between RA and its base.
    ("ကြည့်ရှု", 7, 5, 6),
    ("ရှု", 2, 0, 1),
    ("ရှူ", 2, 0, 1),
    ("ရှူး", 3, 0, 1),
    ("ရွှဲ", 3, 0, 1),
    ("ရွှံ့", 4, 0, 1),
    ("ရွှင်", 4, 0, 1),
    ("မြှိုက်", 7, 0, 3),
    ("ငြှိမ်း", 7, 0, 3),
    ("ဘဲမြှီး", 7, 2, 5),
    # The dot following NA needs clearance on both sides, even when
    # a number or another lower sign comes immediately afterwards.
    ("စက္ကန့်", 6, 3, 4),
    ("စက္ကန့်၂", 7, 4, 6),
    ("အမိန့်ညွှန်ကြားချက်", 18, 4, 6),
    ("န့်ဍ", 4, 1, 3),
    ("န့်ရွှံ့", 7, 1, 4),
    ("န့်ဉုံ", 6, 1, 3),
    # The descending stroke of NYA must clear the lower vowel or
    # medial of the next syllable, even when optional kerning is off.
    ("ဉကု", 3, 0, 2),
    ("ဉစု", 3, 0, 2),
    ("ဉပု", 3, 0, 2),
    ("ဉစုံ", 4, 0, 3),
    ("ဉမှ", 3, 0, 2),
    ("ဉမျှ", 3, 0, 2),
    ("ဉမြန်", 5, 0, 1),
    # Check the same overhang and tall AA before punctuation.
    ("ဉ,", 2, 0, 1),
    ("ဉ;", 2, 0, 1),
    ("ဉ]", 2, 0, 1),
    ("ဉ)", 2, 0, 1),
    ("ပေါ်)", 4, 2, 3),
    ("ပေါ်%", 4, 2, 3),
    ("ခေါ်”", 4, 2, 3),
)


def check_clearance(font):
    failures = []
    for text, count, a, b in CLEARANCE_CASES:
        ink = _ink(font, text)
        if len(ink) != count:
            raise ValueError(f"Expected {count} visible glyphs in {text!r}, found {len(ink)}")
        if _touching(ink[a], ink[b]):
            failures.append(f"{text} (glyphs {a + 1} and {b + 1})")

    # The upper-tier adjustment must survive disabled kerning and must
    # leave ordinary combinations alone. Compare complete syllables so
    # reordering and marks inside each syllable are identical on both sides.
    def advance(text):
        return sum(item[1] for item in shape(font, text, kern=False))

    # Measure the in-run advance with a neutral neighbour. A standalone
    # word can reserve extra room for punctuation shaped by another run.
    space = advance(" ")
    left = advance("ပေါ် ") - space
    for right in ("ရှိ", "ခြင်း", "စီး", "၌", "နိုင်", "တွင်", "က"):
        extra = advance("ပေါ်" + right) - left - advance(right)
        needs_space = right not in ("တွင်", "က")
        if extra < 0 or (extra > 0) != needs_space:
            raise ValueError(f"Unexpected contextual spacing in ပေါ်{right} ({extra} units)")

    # These are script-level distance adjustments. Disabling Latin
    # kerning must not collapse the space or widen a bare consonant.
    nya = advance("ဉ ") - space
    for right in ("ကု", "စု", "စုံ", "ပု", "မှ", "မျှ", "မြန်", "က", "စ", "ပ", "မ"):
        extra = advance("ဉ" + right) - nya - advance(right)
        if extra < 0 or (extra > 0) != (len(right) > 1):
            raise ValueError(f"Unexpected contextual spacing in ဉ{right} ({extra} units)")
    for quote in "”’\"'":
        if advance("ပေါ်" + quote) <= left + advance(quote):
            raise ValueError(f"Missing clearance before {quote} with kerning off")

    # Repeat the whole word at the font's default baseline distance.
    line = font.get_font_extents("ltr")
    distance = line.ascender - line.descender + line.line_gap
    first = _ink(font, "ကြယ်ရောင်")
    second = [outline.transform(translateY=-distance) for outline in first]
    if any(_touching(a, b) for a in first for b in second):
        failures.append(f"ကြယ်ရောင် (lines {distance} units apart)")
    if failures:
        raise ValueError("Burmese ink touches or overlaps in " + ", ".join(failures))


def check_split_runs(font):
    """Reproduce the script boundary between a Word run and a closing sign."""
    for text in ("ပေါ်", "ဉ"):
        last = _ink(font, text)[-1]
        width = sum(record[1] for record in shape(font, text, kern=False))
        for sign in ")]},;”!%?/\"'’":
            right = _ink(font, sign)[0].transform(translateX=width)
            if _touching(last, right):
                raise ValueError(f"Split-run punctuation touches Burmese ink in {text + sign!r}")


def check_neighbours(font):
    """Check both ways an app can lay out the extended Office regression set."""
    from extensions.burmese_position import NEIGHBOURS

    checked = 0
    for text, name in (("ပေါ်", "my_tall_aa_asat"), ("ဉ", "mynya")):
        last = _ink(font, text)[-1]
        width = sum(g[1] for g in shape(font, text))
        if sum(g[1] for g in shape(font, text + "\u200b")) != width:
            raise ValueError(f"Lost end spacing before a trailing zero-width space in {text!r}")
        signs = "".join(NEIGHBOURS[name].values())
        for sign in signs:
            if not font.get_nominal_glyph(ord(sign)):
                continue
            for tabular in ((False, True) if sign.isdigit() else (False,)):
                joined = _ink(font, text + sign, tnum=tabular, kern=False)
                right = _ink(font, sign, tnum=tabular)[0].transform(translateX=width)
                if _touching(joined[-2], joined[-1], margin=24):
                    raise ValueError(f"Insufficient in-run clearance in {text + sign!r}, tnum={tabular}")
                if _touching(last, right, margin=24):
                    raise ValueError(f"Insufficient split clearance in {text + sign!r}, tnum={tabular}")
                checked += 1
    return checked


def check_burmese(font):
    """Test a HarfBuzz font at its current weight, including intermediate instances."""
    for cp in sorted(MYANMAR):
        gid = font.get_nominal_glyph(cp)
        box = font.get_glyph_extents(gid) if gid else None
        if not box or not box.width or not box.height:
            raise ValueError(f"Missing or blank Burmese glyph U+{cp:04X} {chr(cp)}")

    # WA and o share overshoots even between masters. The zero has
    # its own narrower drawing. Allow for quadratic conversion rounding.
    wa, latin, zero = (font.get_glyph_extents(font.get_nominal_glyph(ord(ch))) for ch in "ဝo၀")
    if abs(wa.y_bearing - latin.y_bearing) > 2 or abs(wa.height - latin.height) > 2:
        raise ValueError(f"WA and lowercase o have different heights: {wa}, {latin}")
    if zero.width >= wa.width:
        raise ValueError(f"Burmese zero should be narrower than WA: {zero}, {wa}")

    for table, required in (("GSUB", {"ccmp", "abvs", "blwf", "blws"}), ("GPOS", {"mark"})):
        scripts = font.face.get_table_script_tags(table)
        if "mym2" not in scripts:
            raise ValueError(f"Missing mym2 script in {table}")
        tags = font.face.get_language_feature_tags(table, scripts.index("mym2"))
        if missing := required.difference(tags):
            raise ValueError(f"Missing mym2 {table} features {missing}")

    ka = font.get_nominal_glyph(0x1000)
    # Unlike nonspacing accents, these signs occupy a cell before or
    # after the base. Check actual advances after GDEF processing.
    for cp in (0x1068, 0x1083, 0x1084, 0x109C):
        run = shape(font, "က" + chr(cp))
        if len(run) != 2 or any(g[1] <= 0 for g in run):
            raise ValueError(f"Lost spacing vowel advance for U+{cp:04X}: {run}")
    for text, index in (("ကေ", 1), ("ကြ", 1), ("ကျ", 0)):
        run = shape(font, text)
        if len(run) != 2 or run[index][0] != ka or run[1 - index][1] <= 0:
            raise ValueError(f"Wrong vowel or medial placement for {text!r}: {run}")

    # Kinzi and stacked KA must each resolve to a single attached form. Also
    # exercise dependent vowels, asat and the two nonspacing medials.
    base = font.get_glyph_extents(ka)
    attached = (("င်္က", True), ("က္က", False), ("ကိ", True), ("ကု", False),
                ("က်", True), ("ကွ", False), ("ကှ", False))
    positioned = False
    for text, above in attached:
        run = shape(font, text)
        if len(run) != 2 or run[0][0] != ka or run[1][1] != 0:
            raise ValueError(f"Expected base and one nonspacing mark for {text!r}: {run}")
        (_, advance, x, y), (mark, _, dx, dy) = run
        positioned |= (dx, dy) != (0, 0)
        box = font.get_glyph_extents(mark)
        if not box or not box.width or not box.height:
            raise ValueError(f"Blank attachment in {text!r}")
        center = advance + dx + box.x_bearing + box.width / 2
        top = dy + box.y_bearing
        if not x + base.x_bearing < center < x + base.x_bearing + base.width:
            raise ValueError(f"Detached mark in {text!r}: {run}")
        base_top = y + base.y_bearing
        gap = top + box.height - base_top if above else base_top + base.height - top
        if gap <= 0:
            raise ValueError(f"Mark overlaps its base in {text!r}: {run}")
    if not positioned:
        raise ValueError("No positioning applied to Burmese marks")

    digits = shape(font, DIGITS)
    if len(digits) != 10 or len({g[0] for g in digits}) != 10 or any(g[1] <= 0 for g in digits):
        raise ValueError(f"Invalid Burmese digits: {digits}")
    tabular = shape(font, DIGITS, tnum=True)
    if len(tabular) != 10 or {g[1] for g in tabular} != {676}:
        raise ValueError(f"Tabular Burmese digits do not match Latin figures: {tabular}")
    for text in ("မင်္ဂလာပါ။", "မြန်မာစာ", "ကမ္ဘာ", "ကျောင်း", "သင်္ကြန်", "ရွှေ", "နွေဦး၊", "ဝတ္ထု", "စက္ကန့်"):
        shape(font, text)
    check_clearance(font)


def check_file(path, *, split_runs=False, neighbours=False):
    with TTFont(path, recalcTimestamp=False) as source:
        # HarfBuzz expects an uncompressed sfnt, including for WOFF2 inputs.
        source.flavor = None
        data = BytesIO()
        source.save(data)
    font = hb.Font(hb.Face(data.getvalue()))
    for weight in [*WEIGHTS, 375, 625] if font.face.axis_infos else [None]:
        if weight:
            font.set_variations({"wght": weight})
        try:
            check_burmese(font)
            if split_runs:
                check_split_runs(font)
            if neighbours:
                check_neighbours(font)
        except ValueError as error:
            raise ValueError(f"{path} (wght={weight}): {error}") from error


def main():
    from check import ROOT, files

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts",
                        help="Sora font file or build directory")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--split-runs", action="store_true",
                        help="Also shape Burmese separately from closing punctuation as in Word")
    parser.add_argument("--neighbours", action="store_true",
                        help="Check the extended Office spacing, digit and zero-width space cases")
    args = parser.parse_args()
    paths = [args.fonts]
    if args.fonts.is_dir():
        paths = [args.fonts / path for path, _, _ in files(args.variable_only)]
    for path in paths:
        check_file(path, split_runs=args.split_runs, neighbours=args.neighbours)
    print(f"Passed Burmese coverage and shaping checks for {len(paths)} fonts.")


if __name__ == "__main__":
    main()
