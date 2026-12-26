"""Check Dzongkha coverage, stacks and vowels in compiled Sora fonts."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import category

import ots
import pathops
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.transformPen import TransformPen

from extensions.dzongkha import STACKS, letters, local_forms
from metadata import WEIGHTS

# Tibetan characters in CLDR's Dzongkha exemplars and locale strings,
# including U+0F0B (tsheg) and U+0F71 (long a) used outside the exemplar sets.
# https://github.com/unicode-org/cldr/blob/main/common/main/dz.xml
LETTERS = "ཀཁགངཅཆཇཉཏཐདནཔཕབམཙཚཛཝཞཟའཡརལཤསཧཨ"
DIGITS = "༠༡༢༣༤༥༦༧༨༩"
DZONGKHA = LETTERS + DIGITS + (
    "ཊཋཌཎཥཱིེཻོཽུཾ྄ྀ"
    "ྐྑྒྔྗྙྚྛྜྞྟྠྡྣྤྥྦྨྩྪྫྭྱྲླྵྶྷྺྻྼ"
    "༄༅༆༈༉༊་༌།༎༏༐༑༒༔༴༶༼༽྾྿࿐࿑࿒࿓࿔"
)


def shape(font, text, language="dz"):
    """Return glyphs and positioned vertical bounds, allowing ligatures or attachments."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.script, buf.language, buf.direction = "Tibt", language, "ltr"
    hb.shape(font, buf)
    invalid = {0, font.get_nominal_glyph(0x25CC)}
    ids, tops, bottoms = [], [], []
    x = columns = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gid = info.codepoint
        box = font.get_glyph_extents(gid)
        if gid in invalid or not box or not box.width or not box.height:
            raise ValueError(f"Missing or blank glyph in {text!r}")
        start = x + pos.x_offset + box.x_bearing
        if pos.x_advance > 0:
            left, right = start, start + box.width
            x += pos.x_advance
            columns += 1
        elif pos.x_advance or not columns or not left < start + box.width / 2 < right:
            raise ValueError(f"Detached mark in {text!r}")
        elif text in ("ཝི", "ཝེ", "ཝོ") and pos.y_offset + box.y_bearing + box.height <= tops[0]:
            raise ValueError(f"Vowel touches the right stem in {text!r}")
        elif text == "རྫོ":
            # Check the o vowel against the advance, accounting for Sora's
            # italic shear about y=365 and allowing optical adjustment.
            y = pos.y_offset + box.y_bearing + box.height / 2
            center = start + box.width / 2 - (y - 365) * font.get_style_value(hb.StyleTag.SLANT_RATIO)
            if abs(center - x / 2) > x / 5:
                raise ValueError(f"Off-center o vowel in {text!r} at {center:g} for advance {x}")
        ids.append(gid)
        tops.append(pos.y_offset + box.y_bearing)
        bottoms.append(tops[-1] + box.height)
    if columns != sum(category(c) != "Mn" for c in text):
        raise ValueError(f"Unexpected number of advancing glyphs in {text!r}: {columns}")
    return ids, max(tops), min(bottoms)


def check_clearance(font, text):
    # The flag on tsa and tsha sits beside the upper vowel. Their bounding
    # boxes can overlap even when there is room between the two outlines.
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = "dz"
    hb.shape(font, buf)
    if len(buf.glyph_infos) != 2 or buf.glyph_positions[1].x_advance:
        raise ValueError(f"Expected a base and a nonspacing mark in {text!r}")
    if text[-1] in "྄ཱ":
        base, mark = [font.get_glyph_extents(g.codepoint) for g in buf.glyph_infos]
        gap = (base.y_bearing + base.height + buf.glyph_positions[0].y_offset
               - mark.y_bearing - buf.glyph_positions[1].y_offset)
        if not 15 <= gap <= 65:
            raise ValueError(f"Expected a clear lower mark in {text!r}, got a gap of {gap}")
        return
    outlines = []
    x = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        path = pathops.Path()
        pen = TransformPen(path.getPen(), (1, 0, 0, 1, x + pos.x_offset, pos.y_offset))
        font.draw_glyph_with_pen(info.codepoint, pen)
        outlines.append(path)
        x += pos.x_advance
    if pathops.op(*outlines, pathops.PathOp.INTERSECTION).area > 1:
        raise ValueError(f"Upper vowel overlaps the base in {text!r}")


def check_dzongkha(font):
    for char in DZONGKHA:
        gid = font.get_nominal_glyph(ord(char))
        box = font.get_glyph_extents(gid) if gid else None
        if not box or not box.width or not box.height:
            raise ValueError(f"Missing or blank Dzongkha glyph U+{ord(char):04X} {char}")
    for text in (LETTERS, DIGITS):
        ids, _, _ = shape(font, text)
        if len(set(ids)) != len(text):
            raise ValueError(f"Expected distinct glyphs for {text!r}")
        shared = shape(font, text, "bo")[0]
        if any(a == b for a, b in zip(ids, shared, strict=True)):
            raise ValueError(f"Missing localized Dzongkha form in {text!r}")
        if text == DIGITS and any(font.get_glyph_h_advance(gid) != 676 for gid in ids):
            raise ValueError("Dzongkha figures do not match Sora’s tabular advances")
    for text in ("རྫོང་ཁ།", "འབྲུག་ཡུལ", "སྤྱི་ལོ་༢༠༢༦", "སྔར་རྒྱུན", "ཝི", "ཝེ", "ཝོ"):
        shape(font, text)

    for stack in ("རྫ", "བྲུ", "སྤྱ", "རྒྱ"):
        ids = shape(font, stack)[0]
        if len(ids) != 1 or ids == shape(font, stack, "bo")[0] or ids != shape(font, stack, "dz-BT")[0]:
            raise ValueError(f"Missing localized Dzongkha stack {stack!r}")

    for text in ("ཙི", "ཙེ", "ཚི", "ཚེ", "ཚྭི", "ཚྭེ", "ཤོ", "ཀ྄", "ས྄", "ཛ྄", "ཆཱ"):
        check_clearance(font, text)

    # The short ta and ha must connect to ra even in Thin. Check the
    # rendered union so static and overlapping variable outlines agree.
    for text in ("ཏྲ", "ཧྲ", "ཏྲུ", "ཧྲུ"):
        ids = shape(font, text)[0]
        outline = pathops.Path()
        for gid in ids:
            font.draw_glyph_with_pen(gid, outline.getPen())
        outline.simplify()
        contours = list(outline.contours)
        if len(ids) != 1 or len(contours) != 1:
            raise ValueError(f"Broken ra join in {text!r}")

    # The upper vowels i, e and o must add ink above the stack. For these
    # specific bases a subjoined consonant or lower vowel extends it below.
    for text in ("རྫ", "རྫོ", "བྲ", "བྲུ", "སྤ", "སྤྱ", "སྤྱི", "སྐྱེ", "རྒྱུ"):
        _, base_top, base_bottom = shape(font, text[:-1])
        _, top, bottom = shape(font, text)
        above = text[-1] in "ིེོ"
        if (above and top <= base_top) or (not above and bottom >= base_bottom):
            raise ValueError(f"Incorrect stack or vowel placement in {text!r}")


def check_local_forms(probe):
    # Confirm that the complete language-specific repertoire is reachable
    # from Unicode, including through the more specific regional tag.
    glyphs = {}
    for text in local_forms():
        ids = shape(probe, text)[0]
        if len(ids) != 1 or ids != shape(probe, text, "dz-BT")[0] or ids == shape(probe, text, "bo")[0]:
            raise ValueError(f"Incorrect language selection for {text!r}")
        glyphs[text] = ids[0]
    if len(set(glyphs.values())) != 266:
        raise ValueError("Expected 266 distinct Dzongkha forms")
    return glyphs


def check_dzongkha_variation(font):
    probe = hb.Font(font.face)
    glyphs = check_local_forms(probe)

    # Varying just the encoded letters can leave the stacks stuck at Regular.
    areas = {}
    for weight in sorted([*WEIGHTS, 375, 625]):
        probe.set_variations({"wght": weight})
        for text, gid in glyphs.items():
            pen = AreaPen()
            probe.draw_glyph_with_pen(gid, pen)
            area = abs(pen.value)
            if area <= areas.get(text, 0):
                raise ValueError(f"Expected heavier Dzongkha ink in {text!r} at weight {weight}")
            areas[text] = area


def check_extended(font):
    """Exercise the upper vowels and detached lower sign on every local base."""
    for base in (*letters.LETTERS, *STACKS):
        for mark in "྄ིེོ":
            check_clearance(font, base + mark)
    # The combining lotus seat has a low fallback origin. Check its actual
    # shaped position as well as high flags, low vowels and stacked letters.
    for text in ("ཀ࿆", "ཉུ", "ཛོ", "ཚྭོ", "རྫོང་ཁ།", "སྤྱི", "རྒྱུ"):
        _, top, bottom = shape(font, text)
        if top > 1160 or bottom < -640:
            raise ValueError(f"Outside the Dzongkha line metrics in {text!r}")
        if text == "ཀ࿆" and bottom > -480:
            raise ValueError("The lotus seat must sit below the stem of ka")
    # Editors and character pickers put isolated marks on the dotted circle.
    # Here the circle is intentional, so the ordinary shape() guard is unsuitable.
    for sign in "༘༙༵༷":
        buf = hb.Buffer()
        buf.add_str("◌" + sign)
        buf.script, buf.language, buf.direction = "Tibt", "dz", "ltr"
        hb.shape(font, buf)
        if len(buf.glyph_infos) != 2 or buf.glyph_positions[1].x_advance:
            raise ValueError(f"Expected a dotted circle and a nonspacing sign for {sign!r}")
        mark = buf.glyph_infos[1]
        top = buf.glyph_positions[1].y_offset + font.get_glyph_extents(mark.codepoint).y_bearing
        if not -100 <= top < 0:
            raise ValueError(f"Incorrect dotted-circle attachment for {sign!r}")


def check_file(path, *, extended=False):
    # Shape the sanitized sfnt, including when OTS decompresses a webfont.
    with TemporaryDirectory() as temp:
        sfnt = Path(temp) / "font.ttf"
        result = ots.sanitize(str(path), str(sfnt), capture_output=True)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors="replace"))
        font = hb.Font(hb.Face(sfnt.read_bytes()))
    for weight in [*WEIGHTS, 375, 625] if font.face.axis_infos else [None]:
        if weight:
            font.set_variations({"wght": weight})
        try:
            check_dzongkha(font)
            if extended:
                check_extended(font)
        except ValueError as error:
            raise ValueError(f"{path} (wght={weight}): {error}") from error
    if font.face.axis_infos:
        check_dzongkha_variation(font)
    else:
        check_local_forms(font)


def main():
    from check import ROOT, files

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts", help="font file or build directory")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--extended", action="store_true", help="check marks on all 123 bases and stacks")
    args = parser.parse_args()
    paths = [args.fonts]
    if args.fonts.is_dir():
        paths = [args.fonts / rel for rel, _, _ in files(args.variable_only)]
    for path in paths:
        check_file(path, extended=args.extended)
    print(f"Passed Dzongkha coverage, stack and weight checks for {len(paths)} fonts.")


if __name__ == "__main__":
    main()
