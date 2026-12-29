"""Verify Mongolian Cyrillic and traditional Mongolian in compiled Sora fonts."""

import argparse
import json
from itertools import pairwise, product
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from check_manchu import check_dictionary_finals, check_palace
from mongolian_reading import CYRILLIC_TEXT, TRADITIONAL


CYRILLIC = "АБВГДЕЁЖЗИЙКЛМНОӨПРСТУҮФХЦЧШЩЪЫЬЭЮЯ"
MONGOLIAN = (set(range(0x1800, 0x181A)) | set(range(0x1820, 0x1879))
             | set(range(0x1880, 0x18AB)) | set(range(0x11660, 0x1166D)))
CONTROLS = set(range(0x180B, 0x1810)) | {0x200C, 0x200D, 0x202F}
MARKS = {0x1885, 0x1886, 0x18A9}
LETTERS = "".join(map(chr, range(0x1820, 0x1843)))
CJK_PUNCTUATION = "、。〈〉《》「」『』！（），：；？［］"
CJK = {0x3000, 0xFE35, 0xFE36, *map(ord, CJK_PUNCTUATION)}


def shape(font, text, *, language="mn", **features):
    # Layout engines shape the sideways Mongolian run before rotating it into
    # a vertical column. Keep HarfBuzz's logical left-to-right glyph order.
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = language
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    run = [(i.codepoint, p) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    if not run or any(not gid or p.x_advance < 0 for gid, p in run):
        raise ValueError(f"Missing glyph or invalid advance in {text!r}")
    return run


def outline(font, gid):
    path = pathops.Path()
    font.draw_glyph_with_pen(gid, path.getPen())
    return path


def check_joins(font, text, seen=None, *, skip_invalid=False, language="mn"):
    # Changing the weight can open gaps even when the right contextual forms
    # are selected. Valid selectors leave zero-width placeholders.
    run = [(gid, pos) for gid, pos in shape(font, text, language=language) if pos.x_advance]
    if skip_invalid and any(font.glyph_to_string(gid).startswith("fvs") for gid, _ in run):
        return  # An unsupported selector intentionally leaves a visible diagnostic.
    # Measure the actual joining axis at this optical size.
    bar = font.get_glyph_extents(font.get_nominal_glyph(0x180A))
    center = bar.y_bearing + bar.height / 2
    for index, ((a, p), (b, q)) in enumerate(pairwise(run)):
        dx = p.x_advance + q.x_offset - p.x_offset
        dy = q.y_offset - p.y_offset
        if seen is not None:
            key = (a, b, dx, dy)
            if key in seen:
                continue
            seen.add(key)
        before = outline(font, a)
        after = outline(font, b).transform(1, 0, 0, 1, dx, dy)
        overlap = pathops.op(before, after, pathops.PathOp.INTERSECTION)
        if not overlap.area or not overlap.bounds[1] < center < overlap.bounds[3]:
            raise ValueError(f"Broken join after glyph {index + 1} in {text!r}")
        if len(list(overlap.contours)) != 1:
            raise ValueError(f"Extra contact after glyph {index + 1} in {text!r}")
        # A heavy bow can swallow the LHA hook without creating a second
        # contour. Its contact should stay below the hook's tip.
        if overlap.bounds[3] > center + 145 and ".LHr." in font.glyph_to_string(b):
            raise ValueError(f"Obscured LHA hook in {text!r}")


def contextual_samples(font):
    """Find a short example for each join reached by triples and selectors."""
    def samples():
        for letters in product(LETTERS, repeat=3):
            word = "".join(letters)
            yield word
            yield "ᠠ" + word + "ᠠ"
        selectors = "\u180b\u180c\u180d\u180f"
        for a, b, selector in product(LETTERS, LETTERS, selectors):
            for start, end in product(("", "ᠠ"), repeat=2):
                yield start + a + selector + b + end
                yield start + a + b + selector + end
                for other in selectors:
                    yield start + a + selector + b + other + end

    # Invalid sequences intentionally retain a diagnostic between letters.
    diagnostics = {font.get_glyph_from_name(f"fvs{i}") for i in range(1, 5)}
    pairs = {}
    for text in samples():
        ids = [gid for gid, pos in shape(font, text) if pos.x_advance]
        if diagnostics.isdisjoint(ids):
            for pair in pairwise(ids):
                pairs.setdefault(pair, text)
    print(f"Found {len(pairs):,} distinct contextual joins")
    return tuple(dict.fromkeys(pairs.values()))


def check_punctuation(font):
    space = font.get_nominal_glyph(0x3000)
    if not space or font.get_glyph_h_advance(space) != 1000 or outline(font, space).area:
        raise ValueError("Expected a blank, full-em ideographic space")

    # Check pre-oriented parentheses in the traditional news spelling.
    # The font supplies upright arcs in isolation and turns them only
    # once when the entire Mongolian run is rotated.
    for char, fullwidth in zip("︵︶", "（）", strict=True):
        gid = font.get_nominal_glyph(ord(char))
        if not gid or font.get_glyph_h_advance(gid) != 1000 or not outline(font, gid).area:
            raise ValueError(f"Missing presentation form {char}")
        # A browser may shape the closing parenthesis in the same run as
        # an acronym, even inside an otherwise Mongolian paragraph.
        for prefix in ("ᠠ", "ODIHR", "МУИС"):
            for vertical in (False, True):
                actual = shape(font, prefix + char, vert=vertical)[-1][0]
                expected = shape(font, prefix + fullwidth, vert=vertical)[-1][0]
                if actual != expected:
                    raise ValueError(f"Unexpected rotation of {char} after {prefix}")
    shape(font, "ᠨ ∙ ᠤᠴᠠᠷᠠᠯ")

    # Leading A sets the script to Mongolian for the Common punctuation.
    sample = "ᠠ" + CJK_PUNCTUATION
    horizontal = shape(font, sample)[1:]
    vertical = shape(font, sample, vert=True)[1:]
    if len({gid for gid, _ in horizontal + vertical}) != 2 * len(CJK_PUNCTUATION):
        raise ValueError("Expected separate horizontal and vertical CJK punctuation")
    for char, (gid, pos), (alternate, rotated) in zip(CJK_PUNCTUATION, horizontal, vertical, strict=True):
        if gid != font.get_nominal_glyph(ord(char)) or pos.x_advance <= 0 or rotated.x_advance != 1000:
            raise ValueError(f"Incorrect punctuation or spacing for {char}")
        if ord(char) >= 0xFF00 and pos.x_advance != 1000:
            raise ValueError(f"Expected full-em width for {char}")
        for drawing in (gid, alternate):
            ink = outline(font, drawing)
            ink.simplify()
            expected = 2 if char in "。《》『』！：；？" else 1
            if not ink.area or len(list(ink.contours)) != expected:
                raise ValueError(f"Check contours of {font.glyph_to_string(drawing)}")
    for left, right in ("〈〉", "《》", "「」", "『』", "（）", "［］"):
        if len({font.get_glyph_h_advance(font.get_nominal_glyph(ord(c))) for c in (left, right)}) != 1:
            raise ValueError(f"Unequal bracket widths for {left}{right}")


def check_mongolian(font):
    check_punctuation(font)
    letters = CYRILLIC + CYRILLIC.lower()
    for cp in sorted(MONGOLIAN | CONTROLS | set(map(ord, letters + "₮"))):
        gid = font.get_nominal_glyph(cp)
        if not gid:
            raise ValueError(f"Missing U+{cp:04X}")
        if cp in CONTROLS:
            continue
        box = font.get_glyph_extents(gid)
        if not box or not box.width or not box.height:
            raise ValueError(f"Blank U+{cp:04X}")
        advance = font.get_glyph_h_advance(gid)
        if advance < 0 or (advance == 0) != (cp in MARKS):
            raise ValueError(f"Unexpected advance {advance} for U+{cp:04X}")

    def ids(text):
        # Skip zero-width selector placeholders, retaining spacing glyphs.
        return [gid for gid, pos in shape(font, text) if pos.x_advance]

    if len(set(ids(letters))) != len(letters):
        raise ValueError("Expected distinct Mongolian Cyrillic letters")
    shape(font, "Өглөөний мэнд, Улаанбаатар!")
    figures = shape(font, "0123456789₮", tnum=True)
    if len(figures) != 11 or {p.x_advance for _, p in figures} != {676} or figures[-1][0] == ids("₮")[0]:
        raise ValueError("Missing or incorrectly spaced tabular tugrik")
    if len(set(ids("᠐᠑᠒᠓᠔᠕᠖᠗᠘᠙"))) != 10:
        raise ValueError("Expected ten distinct Mongolian digits")
    if {p.x_advance for _, p in shape(font, "᠐᠑᠒᠓᠔᠕᠖᠗᠘᠙", tnum=True)} != {676}:
        raise ValueError("Unequal tabular Mongolian digits")

    isolated = ids("ᠠ")
    joined = ids("ᠠᠠᠠ")
    if len(joined) != 3 or len(set(isolated + joined)) != 4:
        raise ValueError("Expected four contextual forms of Mongolian A")
    if joined != ids("ᠠ\u200d") + ids("\u200dᠠ\u200d") + ids("\u200dᠠ"):
        raise ValueError("Incorrect forms with zero-width joiner")
    if ids("ᠠ\u200cᠠ") != isolated * 2:
        raise ValueError("Mongolian non-joiner failed")
    for word in ("ᠮᠣᠩᠭᠣᠯ", "ᠪᠢᠴᠢᠭ", "ᠬᠡᠯᠡ", "ᠠ᠊ᠠ", "ᠠᠪᠤ", "ᠵᠠᠷᠯᠢᠭ", "ᠴᠡᠷᠢᠭ", "ᠠᡁᠠ", "ᠠᡂᠠ", "ᠠᠹᠢ"):
        check_joins(font, word)
    for before, after in product("ᠩᠪᠫᠬᠭᠹᠺᠻ", ("ᠰ\u180b", "ᠨ\u180d")):
        check_joins(font, before + after)
        check_joins(font, "ᠠ" + before + after)

    # Unicode Standard §13.5, Mongolian. Final GA depends on vowel harmony.
    if ids("ᠵᠠᠷᠯᠢᠭ")[-1] == ids("ᠴᠡᠷᠢᠭ")[-1]:
        raise ValueError("Missing vowel harmony for final Mongolian GA")
    if len(ids("ᠠᠪᠤ")) != 2:
        raise ValueError("Missing BA + U ligature in ᠠᠪᠤ")
    for base, variant in (("ᠠᠠᠠ", "ᠠ\u180bᠠᠠ"), ("ᠠ", "ᠠ\u180c"), ("ᠦ", "ᠦ\u180d"), ("ᠬ", "ᠬ\u180f")):
        default, alternate = ids(base), ids(variant)
        if len(alternate) != len(default) or alternate[0] == default[0]:
            raise ValueError(f"Missing Mongolian variation in {variant!r}")
    # An unrecognized selector must prevent the BA + A ligature. This
    # catches IgnoreMarks skipping the selector before its contextual lookup.
    if len(ids("ᠪᠠ")) != 1 or len(ids("ᠪ\u180dᠠ")) != 3:
        raise ValueError("Invalid FVS3 swallowed by BA + A ligature")
    if ids("ᠬᠠᠨ\u180eᠠ")[-1] in (isolated[0], ids("ᠬᠠᠨᠠ")[-1]):
        raise ValueError("Missing separated final A after vowel separator")
    suffix = ids("ᠮᠣᠩᠭᠣᠯ\u180eᠤᠨ")
    if suffix != ids("ᠮᠣᠩᠭᠣᠯ\u202fᠤᠨ") or suffix[-2:] == ids("ᠤᠨ"):
        raise ValueError("Incorrect suffix after MVS or narrow no-break space")
    for cp in MARKS:
        (_, base), (_, mark) = shape(font, "ᠠ" + chr(cp))
        if mark.x_advance or not -base.x_advance <= mark.x_offset < 0:
            raise ValueError(f"Misplaced Mongolian mark U+{cp:04X}")


def check_mongolian_variation(font):
    # Check contextual drawings too, since their glyphs differ from the cmap.
    areas = {}
    for weight in (100, 400, 625, 800):
        font.set_variations({"wght": weight})
        for sample in ("Sora", "ӨөҮү", "₮", "ᠮᠣᠩᠭᠣᠯ", "ᠪᠢᠴᠢᠭ", "᠑᠒᠓", *CJK_PUNCTUATION):
            area = sum(abs(outline(font, gid).area) for gid, _ in shape(font, sample))
            if area <= areas.get(sample, 0):
                raise ValueError(f"Expected heavier {sample} at weight {weight}")
            areas[sample] = area


def check_reference(font, directory, extended=False):
    """Check the upstream Mongolian test cases, ignoring the original metrics."""
    aliases = {"space.mong": "space", "space.suffix": "uni00A0",
               "nirugu": "uni180A", "nbspace": "uni00A0", "nnbsp": "uni202F",
               "u201C": "quotedblleft", "u201D": "quotedblright", "u2014": "emdash"}

    def canonical(names):
        # The mixed Latin samples use separate f and i in the reference.
        return [part for name in names for part in (
            ("f", "i") if name == "fi" else (aliases.get(name, name),)
        )]

    count = 0
    suites = ["core-hud", "core-hag", "eac-hud"]
    if extended:
        suites.append("mongolian")
    for suite in suites:
        cases = json.loads((directory / (suite + ".json")).read_text(encoding="utf-8"))
        for case in cases["tests"]:
            names = canonical(item.partition("=")[0] for item in case["expectation"].split("|"))
            actual = canonical(font.glyph_to_string(gid) for gid, _ in shape(font, case["input"]))
            if actual != names:
                raise ValueError(f"{suite} {case['input']!r} expected {names}, got {actual}")
            count += 1
    print(f"Matched {count} reference glyph sequences")


def check_details(font):
    # Use final glyphs so that the check also works on flattened instances.
    for name, expected in (
        ("u1874.Gx.fina", 3), ("u189A.Hy.init", 4), ("u188E.Ds.init", 1),
        ("u1820_u1843.ALv.medi", 1), ("u185F.Ai.medi", 1),
        ("u182A_u182E.BM.init", 2), ("u2049", 4), ("u1816", 1), ("u1816.tnum", 1),
    ):
        gid = font.get_glyph_from_name(name)
        if not gid:
            raise ValueError(f"Missing contextual drawing {name}")
        ink = outline(font, gid)
        ink.simplify()
        contours = list(ink.contours)
        if len(contours) != expected or any(abs(c.area) < 100 for c in contours):
            raise ValueError(f"Check dots, counters and joins in {name} ({len(contours)} contours)")


def check_word_details(font):
    # After merging the spine, count separate ink shapes and counters.
    # These sequences exercise a rounded exit, stacked LA and dotted GA.
    for word, shapes, counters in (
        ("ᠻᠥᠻᠥ\u180bᠻᠥ", 1, 3), ("ᠯᠢᠯᠯᠯᠦᠯ", 1, 1), ("ᠯᠢᠯᠯᠯᠯᠦᠯ", 1, 1), ("᠊ᠮ᠊ᠯ᠊", 1, 0),
        ("ᠭ\u180fᠶᠤ", 3, 1), ("ᠤᠭ\u180fᠶᠤ", 3, 2), ("ᠤᠭ\u180fᠭ\u180fᠶᠤ", 5, 2),
        ("ᠪᡀᠠ", 1, 1), ("ᠭ\u180fᠨ\u180dᠠ", 5, 0), ("ᠮᠯᠠ", 1, 0), ("ᠽᠷᠠ", 1, 0),
        ("ᠮᠮᠮᠯᠯᠮᠠ", 1, 0), ("ᠤᠩᠨ\u180dᠭ\u180fᠨ\u180dᠤ", 7, 2),
    ):
        ink = pathops.Path()
        x = 0
        for gid, pos in shape(font, word):
            ink.addPath(outline(font, gid).transform(1, 0, 0, 1, x + pos.x_offset, pos.y_offset))
            x += pos.x_advance
        contours = list(pathops.simplify(ink, clockwise=True).contours)
        if sum(c.clockwise for c in contours) != shapes or len(contours) != shapes + counters:
            raise ValueError(f"Check joined strokes, dots and counters in {word!r}")

    # Repeated consonants and pairs with two selectors can lose a dot
    # or acquire a second, unintended contact away from the spine.
    seen = set()
    for left, right in product(
            ("ᠬ\u180f", "ᠭ\u180f", "ᠩᠨ\u180d", "ᠩ", "ᠮ", "ᠮᠮ", "ᠮᠯ", "ᠯ", "ᠯᠯ", "ᠽ"),
            ("ᠨ", "ᠨ\u180d", "ᠭ", "ᠭ\u180f", "ᠶ", "ᠷ", "ᠮ", "ᠮᠮ", "ᠮᠯ", "ᠯ", "ᠯᠯ", "ᡀ", "ᠲ")):
        for start, end in product(("", "ᠤ"), repeat=2):
            check_joins(font, start + left + right + end, seen, skip_invalid=True)

    for letter in "ᠪᠫᠹᠺᠻ":
        for text in (letter + "ᡀᠠ", "ᠠ" + letter + "ᡀ", "ᠠ" + letter + "ᡀᠠ"):
            check_joins(font, text, seen)


def check_small_text(font):
    """Guard the details most prone to filling in or dropping out at 12 px."""
    def ink(char):
        return pathops.simplify(outline(font, font.get_nominal_glyph(ord(char))), clockwise=True)

    # At 12 px one pixel spans about 83 design units. The two halves of
    # the stop and the colon must still read as distinct dots.
    _, bottom, _, top = ink("᠊").bounds
    if top - bottom < 39:
        raise ValueError("Thin Mongolian joining stroke is too light")
    for char, count in (("᠁", 4), ("᠂", 1), ("᠃", 2), ("᠄", 2), ("᠅", 4)):
        dots = [c.bounds for c in ink(char).contours]
        if len(dots) != count or any(min(r - l, t - b) < 80 for l, b, r, t in dots):
            raise ValueError(f"Missing or undersized dot in {char}")
        if char in "᠃᠄":
            axis = 0 if char == "᠃" else 1
            first, second = sorted(dots, key=lambda box: box[axis])
            if second[axis] - first[axis + 2] < 80:
                raise ValueError(f"Crowded dots in {char}")

    # Simplify the whole glyph first. A crossbar can cut a single bowl
    # into two openings, and static fonts have their overlaps removed.
    for char, count in (("ᠼ", 1), ("ᡒ", 1), ("д", 1), ("в", 2), ("ө", 2)):
        holes = [c.bounds for c in ink(char).contours if not c.clockwise]
        if len(holes) != count or any(min(r - l, t - b) < 92 for l, b, r, t in holes):
            raise ValueError(f"Small counter in {char}")


def has_dagalga_anchors(tt):
    """The separate weight-only edition uses the original shared mark class."""
    return any(sub.ClassCount > 1 and "u18A9" in sub.MarkCoverage.glyphs
               for lookup in tt["GPOS"].table.LookupList.Lookup if lookup.LookupType == 4
               for sub in lookup.SubTable)


def check_dagalga(font):
    """Test the positioned lower sign, including connectors and narrow bases."""
    dagalga = font.get_nominal_glyph(0x18A9)
    mongolian = ("ᠨᢩ", "ᠨᢩᠠ", "ᠠᠨᢩᠠ", "ᠭᢩ", "ᠠᠷᠭᢩ\u180eᠠ",
                 "ᠩᢩᡀ", "ᠪᢩᠹ", "ᡰᢩᢊ", "ᠠᢦᢩᢊ")
    # Localized vowel endings have their own anchors, including the short i in dzi.
    manchu = ("ᡝᢩ", "ᠪᠠᢩ", "ᡴᡝᢩ", "ᡯ\u180bᡳᢩ")
    for text in mongolian + manchu:
        run = shape(font, text, language="mnc" if text in manchu else "mn")
        x = 0
        letters = []
        mark = None
        for gid, pos in run:
            ink = outline(font, gid).transform(1, 0, 0, 1, x + pos.x_offset, pos.y_offset)
            if gid == dagalga:
                if pos.x_advance or pos.x_offset >= 0:
                    raise ValueError(f"Unattached DAGALGA in {text!r}")
                mark = ink
            else:
                letters.append(ink)
            x += pos.x_advance
        if mark is None or not mark.area or mark.bounds[1] < -530:
            raise ValueError(f"Missing or clipped DAGALGA in {text!r}")
        if text in ("ᠨᢩ", "ᠭᢩ") and letters[0].bounds[1] - mark.bounds[3] < 20:
            raise ValueError(f"Insufficient space below the dots in {text!r}")
        if any(pathops.op(letter, mark, pathops.PathOp.INTERSECTION).area for letter in letters):
            raise ValueError(f"Crowded DAGALGA in {text!r}")


def check_reading(font):
    """Measure whole paragraphs and differences visible at text sizes."""
    check_word_details(font)
    # These reference words move between localized Manchu and shared
    # Mongolian outlines. Both have to follow the same joining stroke.
    for word in ("ᠠᢇ", "ᡴᡠᡳ᠇ᡳ"):
        check_joins(font, word, language="mnc")
    check_small_text(font)
    # Upper Ali Gali marks must clear the letter, including the two
    # dots of initial SHA. Check the positioned ink, not just its box.
    for text in ("ᠱ\u1885", "ᠱ\u1886", "ᠱ\u1886ᠠ", "ᠠᢜ\u1885", "ᡭ\u1886"):
        run = shape(font, text)
        index = next(i for i, (gid, _) in enumerate(run)
                     if gid in (font.get_nominal_glyph(0x1885), font.get_nominal_glyph(0x1886)))
        base, p = run[index - 1]
        mark, q = run[index]
        dx = p.x_advance + q.x_offset - p.x_offset
        ink = outline(font, mark).transform(1, 0, 0, 1, dx, q.y_offset - p.y_offset)
        if ink.bounds[3] > 1220 or pathops.op(outline(font, base), ink, pathops.PathOp.INTERSECTION).area:
            raise ValueError(f"Crowded or clipped upper mark in {text!r}")
    shape(font, CYRILLIC_TEXT)
    # Variable engines can round GPOS and HVAR independently. The
    # fixed optical cuts must match the rounded glyph advances exactly.
    tolerance = 1 if font.face.axis_infos else 0
    for letter in "іјij":
        plain = shape(font, letter)[0][1].x_advance
        marked = sum(pos.x_advance for _, pos in shape(font, letter + "\u0301"))
        if abs(plain - marked) > tolerance:
            raise ValueError(f"Accent changes optical spacing of {letter}")
    passage = shape(font, TRADITIONAL)
    if any(font.glyph_to_string(gid).startswith("fvs") and pos.x_advance for gid, pos in passage):
        raise ValueError("Visible selector in a traditional paragraph")

    # Full word spaces, suffix spaces and separated vowels must survive
    # layout as three different advances, including with kerning disabled.
    def blanks(run):
        return [p.x_advance for gid, p in run
                if p.x_advance and not font.get_glyph_extents(gid).width]

    for separator in ("\u180e", "\u202f"):
        sample = "ᠨᠡᠷ\u180eᠡ ᠲᠥᠷᠥ" + separator + "ᠲᠡᠢ"
        vowel, word, suffix = blanks(shape(font, sample, kern=False))
        if suffix - vowel < 60 or word - suffix < 100:
            raise ValueError(f"Unclear word boundaries in {sample!r}")
    spaces = blanks(passage)
    if spaces.count(word) != TRADITIONAL.count(" ") or spaces.count(suffix) < TRADITIONAL.count("\u202f"):
        raise ValueError("Lost a word boundary or suffix in the paragraph")
    if blanks(shape(font, "Sora Sora")) != [font.get_glyph_h_advance(font.get_nominal_glyph(32))]:
        raise ValueError("Mongolian spacing leaked into Latin")

    # In arga, the two dots of GA tuck inside the arc of a separated
    # final A. The tightest clearance is perpendicular to the spine.
    (ga, p), (_, gap), (vowel, q) = shape(font, "ᠠᠷᠭ\u180eᠠ")[-3:]
    dx = p.x_advance + gap.x_advance + q.x_offset - p.x_offset
    for x, y in ((0, -36), (-30, 0), (0, 30)):
        moved = outline(font, vowel).transform(1, 0, 0, 1, dx + x, q.y_offset - p.y_offset + y)
        if pathops.op(outline(font, ga), moved, pathops.PathOp.INTERSECTION).area:
            raise ValueError("Crowded GA dots before the detached vowel in ᠠᠷᠭ᠎ᠠ")

    # A small horizontal inset tests the actual slanted edges. The boxes
    # of two italic outlines can overlap well before the ink touches.
    for pair in ("АХ", "ХА", "АЯ", "ХЯ", "ХХ", "Ах", "Хх", "Ая", "Хя",
                 "Гу", "Гү", "Ту", "Тү", "«А", "«Х", "«Д", "у?", "ү?"):
        (a, p), (b, q) = shape(font, pair)
        dx = p.x_advance + q.x_offset - p.x_offset
        right = outline(font, b).transform(1, 0, 0, 1, dx - 20, q.y_offset - p.y_offset)
        if pathops.op(outline(font, a), right, pathops.PathOp.INTERSECTION).area:
            raise ValueError(f"Insufficient clearance in {pair}")


def check_optical_sizes(font, extra=()):
    """Check optical corrections and the order of weights at each small size."""
    def sample(weight, size):
        font.set_variations({"wght": weight, "opsz": size})
        return tuple((abs(outline(font, gid).area), p.x_advance)
                     for char in "᠊нвөь" for gid, p in shape(font, char))

    def center(dot):
        x0, y0, x1, y1 = dot.bounds
        return complex(x0 + x1, y0 + y1) / 2

    def dot_spacing():
        distances = []
        for name in ("u1831.Sh.init", "u182D.Hx.fina.mvs"):
            ink = outline(font, font.get_glyph_from_name(name))
            _, first, second = sorted(ink.contours, key=lambda c: -abs(c.area))
            # GA follows the arc of a detached vowel. At 3–6 px its dots
            # also spread along the line, so measure both coordinates.
            distances.append(abs(center(first) - center(second)))
        return distances

    # Test the lower sign as the GA dots swing around a detached vowel.
    for weight, size in ((275, 3), (600, 4.5), (755, 3)):
        font.set_variations({"wght": weight, "opsz": size})
        check_dagalga(font)

    # Endpoints alone miss collisions where the dots change direction
    # between masters. Check the actual ink after merging intersections.
    ga = font.get_glyph_from_name("u182D.Hx.fina.mvs")
    for size, weight in product((3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7), range(100, 801, 10)):
        font.set_variations({"wght": weight, "opsz": size})
        ink = pathops.simplify(outline(font, ga))
        if len(list(ink.contours)) != 3:
            raise ValueError(f"Merged GA dots at {weight}, optical size {size}")
        if size <= 5:
            # The right dot can touch LA, LHA or the hook of the next
            # letter as the joining stroke moves towards a pixel centre.
            for word in ("ᠱᠯᠠ", "ᠱᡀᠠ", "ᠬ\u180bᠬ\u180fᠠ", "ᠠᠭ\u180bᠬ\u180fᠠ",
                         "ᠨᠬ\u180fᠠ", "ᠠᠨ\u180bᠬ\u180fᠠ"):
                check_joins(font, word)

    for weight in range(200, 800, 100):
        limit = 3 if weight in (400, 500) else 10
        if sample(weight, limit) != sample(weight, 14):
            raise ValueError(f"Unexpected optical correction at {weight}")
    # A wider counter can make one letter lighter while the rest of the
    # alphabet gets heavier. Measure each letter after merging its contours.
    letters = {c: font.get_nominal_glyph(ord(c)) for c in CYRILLIC + CYRILLIC.lower() + "᠊"}
    for half in range(6, 21):
        size = half / 2
        previous_ink = {}
        for weight in range(100, 801, 100):
            font.set_variations({"wght": weight, "opsz": size})
            check_dagalga(font)
            check_dictionary_finals(font)
            check_palace(font)
            for char, gid in letters.items():
                ink = abs(pathops.simplify(outline(font, gid)).area)
                if ink <= previous_ink.get(char, 0):
                    raise ValueError(f"Weight order reversed for {char} at {weight}, optical size {size}")
                previous_ink[char] = ink
            if size.is_integer() and weight in (200, 300, 600, 700):
                check_reading(font)
    for weight in (100, 800):
        previous = sample(weight, 14)
        normal_spacing = dot_spacing()
        for size in range(13, 2, -1):
            current = sample(weight, size)
            bar = font.get_glyph_extents(font.get_nominal_glyph(0x180A))
            center_y = bar.y_bearing + bar.height / 2
            if abs(center_y - (365 + 48 * max(0, 5 - size))) > 2:
                raise ValueError(f"Misaligned joining stroke at {weight}, optical size {size}")
            if weight == 100:
                if any(new[0] <= old[0] for new, old in zip(current, previous)):
                    raise ValueError(f"Thin lost stroke strength at optical size {size}")
            elif current[0] != previous[0] or any(new[0] >= old[0] or new[1] <= old[1]
                                                 for new, old in zip(current[1:], previous[1:])):
                raise ValueError(f"Check ExtraBold spacing and spine at optical size {size}")
            check_mongolian(font)
            check_reading(font)
            check_details(font)
            if any(new <= old for new, old in zip(dot_spacing(), normal_spacing)):
                raise ValueError(f"Crowded SHA or GA dots at {weight}, optical size {size}")
            if size < 7:
                space, nbsp = (font.get_nominal_glyph(cp) for cp in (0x20, 0xA0))
                if font.get_glyph_h_advance(space) != font.get_glyph_h_advance(nbsp):
                    raise ValueError("Unequal word and no-break spaces at small sizes")
            if size == 7 and weight == 100:
                # Each GA dot must carry at least 0.7 pixel of ink before
                # the detached vowel, even when the grid splits the dot.
                if min(abs(c.area) for c in outline(font, ga).contours) * (size / font.face.upem) ** 2 < .7:
                    raise ValueError("Weak GA dots at 7 px in Thin")
            if size == 10:
                stop = shape(font, "᠃")[0][1].x_advance
            elif size < 10 and shape(font, "᠃")[0][1].x_advance <= stop:
                raise ValueError(f"Missing white space in the full stop at {weight}, optical size {size}")
            seen = set()
            for text in extra:
                check_joins(font, text, seen)
            previous = current
    font.set_variations({"wght": 400, "opsz": 14})


def check_low_density(path, font):
    """Compare 1× grayscale coverage with the next larger optical master."""
    from functools import cache

    import freetype as ft

    face = ft.Face(str(path))
    scaled = hb.Font(font.face)
    phases = range(0, 64, 8)
    pairs = {a + b for a, b in pairwise(CYRILLIC_TEXT) if a.isalpha() and b.isalpha()}
    matrix = ft.Matrix(65536, 0, 0, 65536)

    @cache
    def pixels(gid, x):
        face.set_transform(matrix, ft.Vector(x, 0))
        face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_RENDER)
        slot = face.glyph
        bmp = slot.bitmap
        left, top, pitch = slot.bitmap_left, slot.bitmap_top, bmp.pitch
        return {(left + i % pitch, top - i // pitch): ink
                for i, ink in enumerate(bmp.buffer) if ink}

    def measure(px, size):
        pixels.cache_clear()
        face.set_pixel_sizes(0, px)
        face.set_var_design_coords([100, size])
        weak = 0
        for char, phase in product(CYRILLIC.lower(), phases):
            ink = pixels(scaled.get_nominal_glyph(ord(char)), phase)
            strong = {y for (_, y), value in ink.items() if value >= 80}
            weak += sum(y not in strong for y in range(1, round(.51 * px)))

        # A pair appears joined if half-opaque pixels share an edge.
        pixels.cache_clear()
        face.set_var_design_coords([800, size])
        scaled.scale = (64 * px, 64 * px)
        scaled.set_variations({"wght": 800, "opsz": size})
        touching = 0
        for pair in pairs:
            (left, p), (right, q) = shape(scaled, pair)
            dx = p.x_advance + q.x_offset - p.x_offset
            for phase in phases:
                shift, fraction = divmod(phase + dx, 64)
                a = pixels(left, phase)
                b = pixels(right, fraction)
                touching += any(value >= 128 and b.get((x - shift + u, y + v), 0) >= 128
                                for (x, y), value in a.items()
                                for u, v in ((0, 0), (1, 0), (0, 1), (0, -1)))
        return weak, touching

    for px in range(3, 10):
        old = measure(px, 5 if px < 5 else 7 if px < 7 else 10)
        new = measure(px, px)
        for label, before, after in zip(("weak Thin rows", "touching ExtraBold pairs"), old, new):
            if after >= before:
                raise ValueError(f"{px} px {label} did not improve ({before} to {after})")


def check_font(path, reference=None, extended=False):
    with TemporaryDirectory() as temp:
        sfnt = Path(temp) / "sanitized.ttf"
        result = ots.sanitize(str(path), str(sfnt), capture_output=True)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors="replace"))
        font = hb.Font(hb.Face(sfnt.read_bytes()))
        with TTFont(sfnt, lazy=True) as tt:
            classes = tt["GDEF"].table.GlyphClassDef.classDefs
            for cp in range(0x180B, 0x1810):
                name = tt.getBestCmap()[cp]
                if cp != 0x180E and classes.get(name) != 3:
                    raise ValueError(f"Selector U+{cp:04X} must be a mark")
                if tt["hmtx"][name][0] or outline(font, font.get_nominal_glyph(cp)).area:
                    raise ValueError(f"Control U+{cp:04X} must be empty and zero-width")
            static_weight = tt["OS/2"].usWeightClass
            descent = tt["OS/2"].usWinDescent
            lower_anchors = has_dagalga_anchors(tt)
        if any(axis.tag == "opsz" for axis in font.face.axis_infos):
            check_low_density(sfnt, font)
    axes = [(a.tag, a.min_value, a.default_value, a.max_value) for a in font.face.axis_infos]
    weight_axis = [("wght", 100, 400, 800)]
    optical_axes = weight_axis + [("opsz", 3, 14, 14)]
    if font.face.upem != 1000 or axes not in ([], weight_axis, optical_axes):
        raise ValueError(f"Unexpected em or axes: {font.face.upem}, {axes}")
    # The weight-only Manchu and multilingual editions have separate metrics.
    text_edition = axes == optical_axes or lower_anchors
    if text_edition and descent != 530:
        raise ValueError("Incorrect clipping limit for Mongolian lower marks")
    if reference:
        check_reference(font, reference, extended)
    for weight in (range(100, 801, 100) if axes else (static_weight,)):
        if axes:
            font.set_variations({"wght": weight})
        if text_edition:
            check_dagalga(font)
            check_dictionary_finals(font)
            check_palace(font)
        check_reading(font)
    extra = contextual_samples(font) if extended else ()
    if axes == optical_axes:
        check_optical_sizes(font, extra)
    weights = (*range(100, 801, 100), 625) if extended else (100, 400, 625, 800)
    for weight in (weights if axes else (static_weight,)):
        if axes:
            font.set_variations({"wght": weight})
        check_mongolian(font)
        check_details(font)
        # The standalone check also exercises every pair of modern letters
        # at the start, end and interior of a word, including loan letters.
        seen = set()
        for a, b in product(LETTERS, repeat=2):
            for text in (a + b, "ᠠ" + a + b, a + b + "ᠠ", "ᠠ" + a + b + "ᠠ"):
                check_joins(font, text, seen)
        for text in extra:
            check_joins(font, text, seen)
    if axes:
        check_mongolian_variation(font)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, help="path to notofonts/mongolian/qa/shaping_tests")
    parser.add_argument("--extended", action="store_true",
                        help="also test triples, selector joins and mixed-script reference cases")
    parser.add_argument("fonts", type=Path, nargs="+")
    args = parser.parse_args()
    for path in args.fonts:
        try:
            check_font(path, args.reference, args.extended)
        except Exception as error:
            raise RuntimeError(f"{path}: {error}") from error
        print(f"Passed {path.name} (Cyrillic, ₮, {len(MONGOLIAN)} Mongolian characters, "
              "CJK punctuation, joins, variants and weights)")


if __name__ == "__main__":
    main()
