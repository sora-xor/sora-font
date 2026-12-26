"""Check Arabic coverage, joining and mark placement in compiled Sora fonts."""

import pathops
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.transformPen import TransformPen


MARKS = set(range(0x064B, 0x0656)) | {0x0670}
REQUIRED = (set(range(0x0621, 0x063B)) | set(range(0x0640, 0x064B)) | MARKS
            | set(range(0x0660, 0x066E)) | {0x060C, 0x061B, 0x061F, 0x0671})


def shape(font, text, direction="rtl", **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.script, buf.language, buf.direction = "Arab", "ar", direction
    buf.flags = hb.BufferFlags.REMOVE_DEFAULT_IGNORABLES
    hb.shape(font, buf, features)
    run = [(info.codepoint, pos) for info, pos in zip(buf.glyph_infos, buf.glyph_positions)]
    for gid, pos in run:
        box = font.get_glyph_extents(gid)
        if not gid or not box or not box.width or not box.height or pos.x_advance < 0:
            raise ValueError(f"Missing or invalid Arabic glyph in {text!r}")
    return run


def check_marks(font, text, above):
    # Inspect positioned ink in pen coordinates, including the italic overhang.
    x = 0
    marks = []
    for gid, pos in shape(font, text):
        box = font.get_glyph_extents(gid)
        left = x + pos.x_offset + box.x_bearing
        top = pos.y_offset + box.y_bearing
        bottom = top + box.height
        if pos.x_advance:
            base = (left, left + box.width, top, bottom)
            x += pos.x_advance
        else:
            marks.append((left + box.width / 2, top, bottom))
    if not marks or x != font.get_glyph_h_advance(font.get_nominal_glyph(ord(text[0]))):
        raise ValueError(f"Missing mark or changed advance in {text!r}")
    left, right, top, bottom = base
    edge = top if above else bottom
    for center, high, low in sorted(marks, key=lambda m: m[1], reverse=not above):
        if not left < center < right or (low <= edge if above else high >= edge):
            raise ValueError(f"Misplaced or overlapping mark in {text!r}")
        edge = high if above else low


def positioned_paths(font, text):
    """Draw each shaped glyph at its final position, including GPOS offsets."""
    x = 0
    for gid, pos in shape(font, text):
        path = pathops.Path()
        transform = (1, 0, 0, 1, x + pos.x_offset, pos.y_offset)
        font.draw_glyph_with_pen(gid, TransformPen(path.getPen(), transform))
        yield path, pos.x_advance
        x += pos.x_advance


def check_mark_clearance(font, text):
    # Bounds overlap legitimately on slanted forms. Intersect the ink to
    # distinguish that from a vowel hitting a hamza or a neighboring mark.
    glyphs = list(positioned_paths(font, text))
    if not any(advance == 0 for _, advance in glyphs):
        raise ValueError(f"Missing Arabic mark in {text!r}")
    for i, (path, advance) in enumerate(glyphs):
        for other, width in glyphs[:i]:
            if advance and width:  # Joins between base letters are intentional.
                continue
            if pathops.op(path, other, pathops.PathOp.INTERSECTION).area > 1:
                raise ValueError(f"Overlapping Arabic mark in {text!r}")


def check_clearance(font):
    for text in ("لِإِعَادَةِ", "ـلِإ", "لَأْلَأَ", "لِآثَارِ", "ـلِآثَارِ", "آزَادٌ", "آزُ",
                 "ـئّ", "جَزِيرَةٌ", "لأزّ", "ـلأزّ", "مُدَرِّسَةٌ", "الْعَرَبِيَّةُ"):
        check_mark_clearance(font, text)

    # Reh and waw cannot connect to the next letter. In visual order,
    # the two dots below the initial yeh must clear their descending tail.
    for text in ("ريـ", "زيـ", "ويـ", "ؤيـ", "آآ"):
        (left, _), (right, _) = list(positioned_paths(font, text))[-2:]
        if pathops.op(left, right, pathops.PathOp.INTERSECTION).area > 1:
            raise ValueError(f"Unintended Arabic connection in {text!r}")


def check_connections(font):
    # A correct glyph sequence can still leave a hairline break at a join.
    # Union the actual positioned outlines with tatweel on either side.
    # Teh marbuta must retain two separate dots above its closed bowl.
    for text, expected in (("ـحـ", 1), ("ـح", 1), ("هـ", 3), ("ـعـ", 2),
                           ("ـلا", 2), ("ـمـ", 2), ("ة", 4), ("ـة", 4)):
        path = pathops.Path()
        for glyph, _ in positioned_paths(font, text):
            path.addPath(glyph)
        path.simplify()
        # Ignore microscopic slivers caused by quadratic rounding.
        if sum(c.area > 100 for c in path.contours) != expected:
            raise ValueError(f"Broken Arabic join or counter in {text!r}")


def check_vertical_limits(font, win_ascent, win_descent):
    # The lowest positioned mark is well below the head.yMin of its base.
    # Exercise both attachment directions and stacks, in font units.
    for text in ("يٍ", "ـيٍ", "أُ", "لٌّ", "شٌّ", "أُّ", "إِ", "لِإِ"):
        for gid, pos in shape(font, text):
            box = font.get_glyph_extents(gid)
            top = pos.y_offset + box.y_bearing
            if top > win_ascent or top + box.height < -win_descent:
                raise ValueError(f"Arabic ink outside Windows metrics in {text!r}")


def check_language_system(font):
    # Subsetting can fold ARA into the default even when Arabic shaping
    # still looks right. Check the named records in the distributed font.
    for table, required in (("GPOS", {"mark", "mkmk"}), ("GSUB", {"init", "medi", "fina", "rlig"})):
        scripts = font.face.get_table_script_tags(table)
        if "arab" not in scripts:
            raise ValueError(f"Missing Arabic script in {table}")
        script = scripts.index("arab")
        languages = font.face.get_script_language_tags(table, script)
        if "ARA " not in languages:
            raise ValueError(f"Missing Arabic language system in {table}")
        features = font.face.get_language_feature_tags(table, script, languages.index("ARA "))
        if not required.issubset(features):
            raise ValueError(f"Missing Arabic features in {table}: {sorted(required.difference(features))}")


def check_arabic(font):
    check_language_system(font)
    for cp in sorted(REQUIRED):
        gid = font.get_nominal_glyph(cp)
        box = font.get_glyph_extents(gid) if gid else None
        if not box or not box.width or not box.height:
            raise ValueError(f"Missing or empty Arabic U+{cp:04X}")
        advance = font.get_glyph_h_advance(gid)
        if (cp in MARKS and advance != 0) or (cp not in MARKS and advance <= 0):
            raise ValueError(f"Unexpected advance {advance} for U+{cp:04X}")

    # HarfBuzz returns the final form first in visual order for an RTL run.
    def bases(text):
        return [gid for gid, pos in shape(font, text) if pos.x_advance]

    isolated, = bases("ب")
    final, medial, initial = bases("ببب")
    if len({isolated, initial, medial, final}) != 4:
        raise ValueError("Expected four distinct joining forms of beh")
    for char in "ئبتثجحخسشصضطظعغفقكلمنهىي":
        first, middle, last = bases("ب" + char + "ب")
        if (first, last) != (final, initial) or middle in bases(char):
            raise ValueError(f"Broken dual joining for {char}")
    for char in "آأؤإاةدذرزوٱ":
        first, middle, last = bases("ب" + char + "ب")
        if (first, last) != (isolated, initial) or middle in bases(char):
            raise ValueError(f"Broken right joining for {char}")
    if bases("بءب") != [isolated, *bases("ء"), isolated] or bases("ب\u200cب") != [isolated] * 2:
        raise ValueError("Hamza and ZWNJ should interrupt joining")
    if bases("بـب") != [final, *bases("ـ"), initial]:
        raise ValueError("Tatweel interrupted joining")
    if bases("بِبَبُ") != [final, medial, initial]:
        raise ValueError("Arabic vowels interrupted joining")
    check_connections(font)
    check_clearance(font)

    ligatures = set()
    for prefix in ("", "ب"):
        for alef in "اأإآ":
            text = prefix + "ل" + alef
            plain = shape(font, text)
            marked = shape(font, prefix + "لَ" + alef, liga=False)
            letters = [(gid, pos.x_advance) for gid, pos in plain if pos.x_advance]
            if (len(letters) != len(prefix) + 1 or len(marked) != len(plain) + 1
                    or letters != [(gid, pos.x_advance) for gid, pos in marked if pos.x_advance]):
                raise ValueError(f"Lam–alef failed with or without fatha in {text!r}")
            ligatures.add(letters[0][0])
    if len(ligatures) != 8:
        raise ValueError("Expected distinct isolated and final lam–alef forms for ا أ إ آ")

    for text in ("بَ", "تُ", "بَّ", "بِ"):
        check_marks(font, text, above=text != "بِ")
    for direction in ("ltr", "rtl"):
        for tabular in (False, True):
            digits = shape(font, "٠١٢٣٤٥٦٧٨٩", direction=direction, tnum=tabular)
            if len(digits) != 10 or len({gid for gid, pos in digits if pos.x_advance}) != 10:
                raise ValueError("Expected ten distinct Arabic-Indic digits")
            widths = {pos.x_advance for _, pos in digits}
            if (tabular and widths != {676}) or (not tabular and len(widths) == 1):
                raise ValueError(f"Unexpected Arabic-Indic widths {widths} with tnum={tabular}")


def check_arabic_variation(font):
    # Check interpolated joins and marks between the named instances too.
    for weight in range(100, 801, 25):
        font.set_variations({"wght": weight})
        check_clearance(font)
        check_connections(font)

    # Include contextual forms and a ligature, which have no nominal code point.
    areas = {}
    for weight in (100, 400, 800):
        font.set_variations({"wght": weight})
        for gid in {gid for gid, _ in shape(font, "العربية١٢٣سلام")}:
            pen = AreaPen()
            font.draw_glyph_with_pen(gid, pen)
            if gid in areas and areas[gid] >= abs(pen.value):
                raise ValueError(f"Expected heavier Arabic glyph {gid} at weight {weight}")
            areas[gid] = abs(pen.value)
