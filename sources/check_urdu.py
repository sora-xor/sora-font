"""Test Urdu coverage and shaping in shipped Sora binaries."""

from itertools import combinations

import pathops
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.transformPen import TransformPen

# CLDR Urdu main and auxiliary letters, signs, figures and punctuation.
# https://github.com/unicode-org/cldr/blob/main/common/main/ur.xml
LETTERS = "ابپتٹثجچحخدڈذرڑزژسشصضطظعغفقکگلمنوہھءیےآأؤئںۂۃۓٻةٺټٽهي"
DIGITS = "۰۱۲۳۴۵۶۷۸۹"
MARKS = "".join(map(chr, range(0x064B, 0x0659))) + "\u0670"
REQUIRED = LETTERS + DIGITS + MARKS + "،؍؛؟۔٫٬" + "\u0600\u0601\u0602\u0603"


def shape(font, text, direction="rtl", language="ur", **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.direction, buf.script, buf.language = direction, "Arab", language
    buf.flags = hb.BufferFlags.REMOVE_DEFAULT_IGNORABLES
    hb.shape(font, buf, features)
    run = [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
           for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    if not run or any(not gid for gid, *_ in run):
        raise ValueError(f"Missing glyph in {text!r} ({language})")
    return run


def check_cascade(font):
    # مسلسل has two medial seen forms. In RTL visual order the first one
    # comes later in the word and should sit lower in Urdu than the second.
    def top(glyph):
        gid, _, _, y = glyph
        return font.get_glyph_extents(gid).y_bearing + y

    def seen_rise(run):
        _, left, _, right, _ = run
        return top(right) - top(left)

    urdu = shape(font, "مسلسل")
    arabic = shape(font, "مسلسل", language="ar")
    if seen_rise(urdu) < 50 or seen_rise(arabic) != 0:
        raise ValueError("Expected descending Urdu and level Arabic joins in مسلسل")
    for gid, advance, dx, _ in urdu:
        if advance != font.get_glyph_h_advance(gid) or dx:
            raise ValueError("Urdu cursive entry does not match its weight's advance")
    if max(y for _, _, _, y in shape(font, "ب" * 16)) > 350:
        raise ValueError("Long Urdu chain rises outside the intended line")
    marked = shape(font, "مُسَلْسَل")
    if [glyph for glyph in marked if glyph[1]] != urdu or len(marked) != len(urdu) + 4:
        raise ValueError("Vowel marks interrupted the Urdu cascade")
    # All four vowels in the sample are above-base marks. Cursive
    # positioning must run before attachment for them to follow the rise.
    for mark, base in zip(marked[1::2], marked[2::2]):
        if top(mark) + font.get_glyph_extents(mark[0]).height <= top(base):
            raise ValueError("Urdu vowel overlaps the raised letter below it")
    if shape(font, "سل\u200cسل") != 2 * shape(font, "سل"):
        raise ValueError("Urdu cascade crossed a non-joiner")

    # Include the rise of the entire group when checking stacked marks
    # against the Windows clipping bounds.
    for text in ("اللّٰہِ", "مُحَمَّد", "قُرآنِ", "الرَّحْمٰنِ", "آبِ", "فُضُول", "خُشکی", "پٍ", "فُّببب"):
        for gid, _, _, dy in shape(font, text):
            box = font.get_glyph_extents(gid)
            high = box.y_bearing + dy
            if high > 1760 or high + box.height < -640:
                raise ValueError(f"Urdu marks exceed clipping bounds in {text}")


def check_ink(font):
    def outline(run):
        path = pathops.Path()
        x = 0
        for gid, advance, dx, dy in run:
            pen = TransformPen(path.getPen(), (1, 0, 0, 1, x + dx, dy))
            font.draw_glyph_with_pen(gid, pen)
            x += advance
        return pathops.simplify(path, clockwise=False)

    # Count detached dots separately from counters. Ignore small fragments
    # left by rounding after merging the strokes on either side of a join.
    for text, bodies, holes in (("ـھـ", 1, 2), ("ـپـ", 4, 0), ("ـچـ", 4, 0),
                               ("ـگـ", 2, 0), ("ـں", 1, 0), ("ة", 3, 1),
                               ("ـة", 3, 1), ("ٽـ", 4, 0)):
        ink = outline(shape(font, text))
        winding = [c.clockwise for c in ink.contours if c.area > 100]
        if (winding.count(False), winding.count(True)) != (bodies, holes):
            raise ValueError(f"Broken Urdu join or merged detail in {text}")

    # Alef does not join to its left. Check the actual gap to the raised
    # dots or hamza, retaining the word's contextual shapes and offsets.
    for text in ("آتشیں", "آئینہ", "آئیے", "آٹا"):
        left, alef = shape(font, text)[-2:]
        right = outline([alef]).transform(translateX=left[1])
        if pathops.op(outline([left]), right, pathops.PathOp.INTERSECTION).area > 0:
            raise ValueError(f"Urdu alef collides with the following letter in {text}")

    # Two successive right-aligned lines, using the stylesheet's line heights.
    # These pairs touched in the old compact edition at 1.26 and 1.6 em.
    for first, second, spacing in (("وجہ", "قیمت", 1650), ("رِشتہ", "خُشکی", 2000)):
        upper, lower = shape(font, first), shape(font, second)
        dx = sum(g[1] for g in upper) - sum(g[1] for g in lower)
        below = outline(lower).transform(translateX=dx, translateY=-spacing)
        if pathops.op(outline(upper), below, pathops.PathOp.INTERSECTION).area > 0:
            raise ValueError(f"Urdu lines touch at {spacing} units in {first} / {second}")


def check_urdu(font):
    for char in REQUIRED:
        gid = font.get_nominal_glyph(ord(char))
        box = font.get_glyph_extents(gid) if gid else None
        if not box or not box.width or not box.height:
            raise ValueError(f"Missing or blank Urdu U+{ord(char):04X}")
        advance = font.get_glyph_h_advance(gid)
        if (char in MARKS and advance != 0) or (char not in MARKS and advance <= 0):
            raise ValueError(f"Unexpected Urdu advance {advance} for U+{ord(char):04X}")

    def ids(text):
        return tuple(gid for gid, *_ in shape(font, text))

    shape(font, "ٹھنڈی ہوا، چھوٹے بچے اور پتنگیں۔ آپ کیسے ہیں؟")
    check_cascade(font)
    check_ink(font)
    # Exercise each form with ZWJ, independent of glyph names and component counts.
    for letter in "پٹچکگںھہۂی":
        forms = {ids(left + letter + right) for left in ("", "\u200d") for right in ("", "\u200d")}
        if len(forms) != 4:
            raise ValueError(f"Missing Urdu joining form for {letter}")
    isolated_pair = ids("پ") * 2
    if ids("پ\u200cپ") != isolated_pair or ids("پپ") == isolated_pair:
        raise ValueError("Urdu non-joiner failed")
    for letter in "ڈڑژۃےۓ":
        if ids(letter + "پ") != ids("پ") + ids(letter) or ids("\u200d" + letter) == ids(letter):
            raise ValueError(f"Incorrect right joining for {letter}")
    for composed, base in (("ۂ", "ہ"), ("ۓ", "ے")):
        if ids("ب" + composed) != ids("ب" + base + "\u0654"):
            raise ValueError(f"Decomposed hamza differs for {composed}")
    if ids("لا") == ids("\u200dا") + ids("ل\u200d"):
        raise ValueError("Missing Urdu lam-alef substitution")

    peh_width = sum(advance for _, advance, *_ in shape(font, "پ"))
    for text in ("پَ", "پِ", "پّ"):
        marked = shape(font, text)
        if sum(advance for _, advance, *_ in marked) != peh_width:
            raise ValueError(f"Urdu mark changed advance in {text}")
        if marked == shape(font, text, mark=False):
            raise ValueError(f"Missing Urdu mark attachment in {text}")
    for direction in ("ltr", "rtl"):
        figures = shape(font, DIGITS, direction, tnum=True)
        if len({gid for gid, *_ in figures}) != 10 or {advance for _, advance, *_ in figures} != {676}:
            raise ValueError(f"Invalid Urdu tabular figures ({direction})")


def check_urdu_variation(font):
    # Ink area tests the weight of composites as well as simple glyphs.
    areas = {}
    for weight in (100, 400, 800):
        font.set_variations({"wght": weight})
        # Include Urdu-only alternates from rlig, including the two
        # different medial forms of seen in a single extended word.
        glyphs = {font.get_nominal_glyph(ord(c)) for c in "اپٹگہھںے۴"}
        for word in ("مسلسل", "پھول", "ٹیلہ", "گھڑی", "چائے"):
            glyphs.update(gid for gid, *_ in shape(font, word))
        for gid in glyphs:
            pen = AreaPen()
            font.draw_glyph_with_pen(gid, pen)
            if abs(pen.value) <= areas.get(gid, 0):
                raise ValueError(f"Expected heavier Urdu glyph {gid} at weight {weight}")
            areas[gid] = abs(pen.value)


def check_urdu_edges(font):
    """Test edges and mark clearance after shaping the Urdu-first family."""
    from metadata import URDU_ASCENT, URDU_DESCENT

    if shape(font, "۱‑۲") != shape(font, "۱-۲"):
        raise ValueError("Nonbreaking hyphen differs from the hyphen between Urdu figures")

    # Exercise both final heh (U+0647) and heh goal (U+06C1), marks next to
    # alef with madda, and three-mark stacks on the highest part of a join.
    outlines = {}
    for word in ("وجہ", "قیمت", "رِشتہ", "خُشکی", "قُرآنِ", "اللّٰہِ", "فُّببب", "پٍ",
                 "بهٓ", "بہٓ", "كٓب", "كٓهيعٓصٓ", "ٹّآ", "ٹّآَ", "نٌآ", "نٌآَ", "فَّٰببب", "قَّٰببب",
                 "ببٓہَب", "اَللَّٰہُمَّ",
                 "آئیے", "ڈاکٹر", "اُردُو", "اَلسَّلام", "اِسلام", "ٹھیلے،", "گُھٹْنے", "مُسَلْسَل",
                 "اِّ", "باِّ", "بلاِّ", "ءُ", *"ء،؍؛؟۔٫٬", *DIGITS):
        x = 0
        left, right = float("inf"), float("-inf")
        ink = []
        for gid, advance, dx, dy in shape(font, word):
            if gid not in outlines:
                path = pathops.Path()
                font.draw_glyph_with_pen(gid, path.getPen())
                if not path:
                    raise ValueError(f"Missing Urdu ink in {word}")
                outlines[gid] = path
            placed = outlines[gid].transform(translateX=x + dx, translateY=dy)
            ink.append((advance, placed))
            # Tight Bézier bounds exclude off-curve CFF control points.
            xmin, ymin, xmax, ymax = placed.bounds
            if ymax > URDU_ASCENT or ymin < -URDU_DESCENT:
                raise ValueError(f"Vertical Urdu ink overflow in {word} ({ymin}, {ymax})")
            left = min(left, xmin)
            right = max(right, xmax)
            x += advance
        if min(left, x - right) < 10:
            raise ValueError(f"Insufficient Urdu edge space in {word} ({left}, {x-right})")
        # Joined bases share ink by design. A zero-advance mark must clear
        # every base (including its neighbours) and the other marks.
        for (a, first), (b, second) in combinations(ink, 2):
            if a and b:
                continue
            area = pathops.op(first, second, pathops.PathOp.INTERSECTION).area
            if area > 0:
                raise ValueError(f"Urdu mark collision in {word} ({area:.2f} units²)")
