"""Check Tibetan coverage, stacking and mark placement in compiled Sora fonts."""

import argparse
import re
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import category

import ots
import pathops
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib import TTFont

from metadata import WEIGHTS

# All 211 assigned characters in the Tibetan block, independent of the source font.
REQUIRED = set(range(0x0F00, 0x0FDB)) - {
    0x0F48, 0x0F6D, 0x0F6E, 0x0F6F, 0x0F70, 0x0F98, 0x0FBD, 0x0FCD,
}
SEAT_SAMPLES = ("ཨོཾ࿆", "ༀ࿆", "ཀི࿆", "ཧཱུ࿆ྃ", "གྲྱཱུ࿆", "ཏྲྱཱུ࿆", "རྭ࿆", "འུ࿆")


def shape(font, text, *, language="bo", **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.direction, buf.script, buf.language = "ltr", "Tibt", language
    hb.shape(font, buf, features)
    return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def check_tibetan(font):
    for cp in sorted(REQUIRED):
        gid = font.get_nominal_glyph(cp)
        box = font.get_glyph_extents(gid) if gid else None
        if not box or not box.width or not box.height:
            raise ValueError(f"Missing or blank Tibetan glyph U+{cp:04X}")
        width = font.get_glyph_h_advance(gid)
        nonspacing = category(chr(cp)) == "Mn"
        if width < 0 or (width == 0) != nonspacing:
            raise ValueError(f"Incorrect Tibetan advance {width} for U+{cp:04X}")

    for tabular in (False, True):
        figures = shape(font, "༠༡༢༣༤༥༦༧༨༩", tnum=tabular)
        if len({gid for gid, *_ in figures}) != 10 or {w for _, w, *_ in figures} != {676}:
            raise ValueError("Expected ten distinct Tibetan digits on the 676-unit tabular grid")

    invalid = {0, font.get_nominal_glyph(0x25CC)}
    for text in ("བོད་ཡིག", "བཀྲ་ཤིས་བདེ་ལེགས།", "བསྒྲུབས", "བརྒྱུད", "༢༠༢༦"):
        run = shape(font, text)
        columns = sum(category(c) != "Mn" for c in text)
        if any(gid in invalid for gid, *_ in run) or sum(w > 0 for _, w, *_ in run) != columns:
            raise ValueError(f"Broken Tibetan syllable in {text!r}")

    # Common stacks have tailored forms, including combinations with the vowel u.
    stacks = set()
    for text in ("ཀྲ", "ཀྱ", "རྒྱ", "སྒྲ", "སྒྲུ"):
        run = shape(font, text)
        if len(run) != 1 or run[0][1] <= 0 or run == shape(font, text, blws=False):
            raise ValueError(f"Missing Tibetan stack for {text!r}")
        gid = run[0][0]
        if gid in invalid or gid in stacks or gid == font.get_nominal_glyph(ord(text[0])):
            raise ValueError(f"Indistinct Tibetan stack for {text!r}")
        box = font.get_glyph_extents(gid)
        if not box or not box.width or not box.height:
            raise ValueError(f"Blank Tibetan stack for {text!r}")
        stacks.add(gid)

    # Test upper vowels on plain and stacked bases, a combined upper sign and
    # the lower halanta. Measure the ink after positioning, including the slant.
    for text in ("བོ", "སྤྱི", "རྟེ", "ཨོཾ", "ཀ྄"):
        below = text.endswith("྄")
        run = shape(font, text)
        unpositioned = shape(font, text, abvm=False, blwm=False, mark=False, mkmk=False)
        if len(run) != 2 or run[1][1] != 0 or run == unpositioned:
            raise ValueError(f"Missing Tibetan mark attachment in {text!r}")
        (base, width, x, y), (mark, _, dx, dy) = run
        body, ink = font.get_glyph_extents(base), font.get_glyph_extents(mark)
        center = width + dx + ink.x_bearing + ink.width / 2
        left, top = x + body.x_bearing, y + body.y_bearing
        bottom = dy + ink.y_bearing + ink.height
        positioned = bottom < top + body.height if below else bottom > top
        if not left < center < left + body.width or not positioned:
            raise ValueError(f"Misplaced Tibetan mark in {text!r}")


def check_tibetan_variation(font):
    # Test the substituted stacks and vowel signs as well as encoded base glyphs.
    probe = hb.Font(font.face)
    for text in ("བ", "༢", "སྒྲུ", "སྤྱི"):
        for gid, *_ in shape(font, text):
            area = 0
            for weight in (100, 400, 800):
                probe.set_variations({"wght": weight})
                pen = AreaPen()
                probe.draw_glyph_with_pen(gid, pen)
                if abs(pen.value) <= area:
                    raise ValueError(f"Expected heavier Tibetan ink in {text!r} at {weight}")
                area = abs(pen.value)


@cache
def source_stacks():
    """Collect conjunct sequences from the bundled Glyphs production names."""
    from extensions.tibetan import _source

    sequences = set()
    for glyph in _source()["glyphs"]:
        name = glyph.get("production", "")
        if not re.fullmatch(r"uni(?:0F[0-9A-F]{2}){2,}", name):
            continue
        text = "".join(chr(int(name[i:i + 4], 16)) for i in range(3, len(name), 4))
        if 0x0F40 <= ord(text[0]) <= 0x0F6C and all(category(c) == "Mn" for c in text[1:]):
            sequences.add(text)
    if len(sequences) != 1075:
        raise ValueError("Review the Tibetan stack inventory for this source version")
    return sorted(sequences)


@cache
def consonant_bases():
    letters = set("ཀཁགངཅཆཇཉཏཐདནཔཕབམཙཚཛཝཞཟའཡརལཤསཧཨ")
    letters.update(t for t in source_stacks() if all(0x0F90 <= ord(c) <= 0x0FBC for c in t[1:]))
    return sorted(letters)


def check_clearance(font, text, run):
    """Check the final sign against the preceding ink, including overhangs.

    Internal joins in the preceding syllable are deliberate. In particular,
    the long A attaches to pa, but the following shad must clear both.
    """
    x = 0
    previous = []
    for i, (gid, width, dx, dy) in enumerate(run):
        ink = font.get_glyph_extents(gid)
        if not gid or not ink or not ink.width or not ink.height:
            raise ValueError(f"Blank glyph in {text!r}")
        left, top = x + dx + ink.x_bearing, dy + ink.y_bearing
        right, bottom = left + ink.width, top + ink.height
        if i < len(run) - 1:
            previous.append((gid, x + dx, dy, left, bottom, right, top))
            x += width
            continue
        for other, u, v, x_min, y_min, x_max, y_max in previous:
            if right <= x_min or left >= x_max or bottom >= y_max or top <= y_min:
                continue
            p, q = pathops.Path(), pathops.Path()
            font.draw_glyph_with_pen(other, p.getPen())
            font.draw_glyph_with_pen(gid, q.getPen())
            q = q.transform(1, 0, 0, 1, x + dx - u, dy - v)
            if pathops.op(p, q, pathops.PathOp.INTERSECTION).area:
                raise ValueError(f"Tibetan ink collision in {text!r}")


def check_context(font):
    # A filtering set on the special ra-ga-ya-u lookup must not inhibit
    # later selections of short forms in front of the next letter.
    a = font.get_nominal_glyph(0x0F68)
    if shape(font, "ཨོཾག")[0][0] != a or shape(font, "ཨོཾ")[0][0] == a:
        raise ValueError("Incorrect contextual Tibetan A before ga")
    if shape(font, "རྙཱ")[0][0] == shape(font, "རྙྱ")[0][0]:
        raise ValueError("Missing contextual ra in Tibetan ra-nya stacks")
    for text in ("རྙཱ", "རྙྱ", "རྙྲ", "ཀྐྐ", "ཀྠྭུ"):
        run = shape(font, text)
        if len(run) < 2 or any(w or dx >= 0 for _, w, dx, _ in run[1:]):
            raise ValueError(f"Unattached fallback stack in {text!r}")
    for text in ("རཤ", "ངཤ", "ཇཤ", "འཤ", "ཛཤ", "དཧུ", "འཆུ", "ཛུྂ", "ཛུྃ", "འུ།", "ཞུ།"):
        check_clearance(font, text, shape(font, text))


def check_height(font, text, run, bottom, top):
    """Include GPOS offsets, which are missing from the font's global bounds."""
    for gid, _, _, y in run:
        ink = font.get_glyph_extents(gid)
        if not gid or not ink or not ink.height:
            raise ValueError(f"Missing ink in {text!r}")
        high = y + ink.y_bearing
        low = high + ink.height
        if high > top or low < bottom:
            raise ValueError(f"Tibetan ink in {text!r} spans {low}..{high}, outside {bottom}..{top}")


def check_extended(font, metrics):
    """Exercise the named stacks, punctuation, vowel placement and fallback rules."""
    check_context(font)

    invalid = {0, font.get_nominal_glyph(0x25CC)}
    for text in source_stacks():
        run = shape(font, text)
        # Long A on pa uses a separate positioned mark even in the source.
        expected_length = 2 if text == "པཱ" else 1
        if len(run) != expected_length or run[0][1] <= 0 or any(gid in invalid for gid, *_ in run):
            raise ValueError(f"Broken Tibetan stack {text!r}")
        if any(width for _, width, *_ in run[1:]):
            raise ValueError(f"Spacing mark in {text!r}")
        check_height(font, text, run, metrics.sTypoDescender, metrics.sTypoAscender)
        for sign in "་༌།༎":
            punctuated = shape(font, text + sign)
            if punctuated[-1][0] != font.get_nominal_glyph(ord(sign)):
                raise ValueError(f"Lost punctuation in {text + sign!r}")
            check_clearance(font, text + sign, punctuated)

    for base in consonant_bases():
        for vowel in "ིེོུ":
            text = base + vowel
            run = shape(font, text)
            check_height(font, text, run, -metrics.usWinDescent, metrics.usWinAscent)
            if vowel == "ུ":
                # The lower u can join the base or be drawn as part of it.
                continue
            if len(run) != 2 or run[1][1] != 0:
                raise ValueError(f"Missing upper vowel in {text!r}")
            (a, advance, ax, _), (b, _, bx, _) = run
            body, mark = font.get_glyph_extents(a), font.get_glyph_extents(b)
            center = advance + bx - ax + mark.x_bearing + mark.width / 2
            if not body.x_bearing < center < body.x_bearing + body.width:
                raise ValueError(f"Off-center vowel in {text!r}")
            check_clearance(font, text, run)


@cache
def deep_samples():
    # 556 bases × 7 endings. Adding a vowel can expand a single named
    # conjunct into several attached glyphs with independent GPOS offsets.
    endings = ("ཱི", "ོཾ", "ིཿ", "ཱུ", "ཱཿ", "ྂ", "ྃ")
    samples = [base + ending for base in consonant_bases() for ending in endings]
    if len(samples) != 3892:
        raise ValueError("Review the Tibetan consonant and vowel inventory")
    # On flagged consonants a narrow vowel can lift the final sign much
    # higher than its unpositioned outline. Also exercise both marks in context.
    samples.extend(base + vowel + mark for base in "ཙཚཛཛྷཨ" for vowel in "ིེོཻཽྀ" for mark in "ཾྂྃ")
    samples.extend((
        "ཚཻྂ་ཀཽ", "ཀཽ་ཛཽྂ", "ཀྵྨྱཱུ", "ཥྚྲཱུ", "ཀྠྭཱུ", "གྲྱཱུ",
        "བསྒྲུབས།", "རྡོ་རྗེ།", "བརྒྱུད་པ།", "ནམ་མཁའ་སྔོན་པོ།", "འབྲུག་ཡུལ།", "རྫོང་ཁ།",
        "ཨོཾ་མ་ཎི་པདྨེ་ཧཱུྃ།", "ཨོཾ་ཨཱཿ་ཧཱུྃ་བཛྲ་གུ་རུ་པདྨ་སིདྡྷི་ཧཱུྃ།",
        "བཛྲ་སཏྟྭ", "སྭཱ་ཧཱ།", "ཧྲཱིཿ", "བྷྲཱུྃ", "ལཀྵྨཱི", "སཾ་སྐྲྀ་ཏ།",
    ))
    return samples


def check_deep(font, metrics, language):
    # The typographic limits also apply to hhea, checked when opening the font.
    bottom = max(metrics.sTypoDescender, -metrics.usWinDescent)
    top = min(metrics.sTypoAscender, metrics.usWinAscent)
    invalid = {0, font.get_nominal_glyph(0x25CC)}
    # Prevent lost mark-to-mark positioning from making a stack appear shorter.
    lower = {"གྲྱཱུ": 4, "ཏྲྱཱུ": 4, "ཀྵྨྱཱུ": 3}
    for text in deep_samples():
        run = shape(font, text, language=language)
        if not run or any(gid in invalid or (not width and not dx and not dy) for gid, width, dx, dy in run):
            raise ValueError(f"Missing or detached Tibetan glyph in {text!r}")
        if text in lower:
            if len(run) != lower[text] or any(a[3] <= b[3] for a, b in zip(run, run[1:])):
                raise ValueError(f"Broken lower Tibetan stack in {text!r}")
        if text == "ཚཻྂ" and (len(run) != 3 or run[-1][3] <= run[-2][3]):
            raise ValueError(f"Broken upper Tibetan stack in {text!r}")
        check_height(font, text, run, bottom, top)

    # A lotus seat must clear the bottom of the whole stack. It cannot
    # attach to the last upper vowel or nasal sign in the input instead.
    seat = font.get_nominal_glyph(0x0FC6)
    for text in SEAT_SAMPLES:
        run = shape(font, text, language=language)
        if len(run) < 2 or run[-1][:2] != (seat, 0):
            raise ValueError(f"Missing Tibetan lotus seat in {text!r}")
        check_height(font, text, run, bottom, top)
        check_clearance(font, text, run)
        edge = min(y + (box := font.get_glyph_extents(gid)).y_bearing + box.height
                   for gid, _, _, y in run[:-1])
        if run[-1][3] + font.get_glyph_extents(seat).y_bearing >= edge:
            raise ValueError(f"Lotus seat is not below the stack in {text!r}")


def check_file(path, *, extended=False, deep=False):
    extended = extended or deep
    # OTS also expands WOFF2 into an sfnt HarfBuzz can shape directly.
    with TemporaryDirectory() as temp:
        sfnt = Path(temp) / "font.ttf"
        result = ots.sanitize(str(path), str(sfnt), capture_output=True)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors="replace"))
        font = hb.Font(hb.Face(sfnt.read_bytes()))
        if extended:
            with TTFont(sfnt, lazy=True) as tt:
                metrics = tt["OS/2"]
                if deep:
                    hhea = tt["hhea"]
                    lines = (hhea.ascent, hhea.descent, hhea.lineGap)
                    if lines != (metrics.sTypoAscender, metrics.sTypoDescender, metrics.sTypoLineGap):
                        raise ValueError(f"{path} has inconsistent hhea and OS/2 line metrics")
    for weight in [*WEIGHTS, 375, 625] if font.face.axis_infos else [None]:
        if weight:
            font.set_variations({"wght": weight})
        try:
            check_tibetan(font)
            if extended:
                check_extended(font, metrics)
            if deep:
                # Dzongkha uses different letter drawings and lower anchors.
                for language in ("bo", "dz"):
                    try:
                        check_deep(font, metrics, language)
                    except ValueError as error:
                        raise ValueError(f"{language}: {error}") from error
        except ValueError as error:
            raise ValueError(f"{path} (wght={weight}): {error}") from error
    if font.face.axis_infos:
        check_tibetan_variation(font)
    if deep:
        return lines + (metrics.usWinAscent, metrics.usWinDescent)


def main():
    from check import ROOT, files

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts", help="font file or build directory")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--extended", action="store_true", help="check all named stacks, marks, punctuation and spacing")
    parser.add_argument("--deep", action="store_true", help="include extended checks and test deep stacks for clipping")
    args = parser.parse_args()
    paths = [args.fonts]
    if args.fonts.is_dir():
        paths = [args.fonts / rel for rel, _, _ in files(args.variable_only)]
    expected = None
    for path in paths:
        metrics = check_file(path, extended=args.extended, deep=args.deep)
        if expected is not None and metrics != expected:
            raise ValueError(f"{path} has different line metrics from {paths[0]}: {metrics} vs {expected}")
        expected = metrics
    print(f"Passed Tibetan coverage, stack and weight checks for {len(paths)} font{'s' if len(paths) != 1 else ''}.")


if __name__ == "__main__":
    main()
