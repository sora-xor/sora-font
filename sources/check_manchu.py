"""Exercise Sora's Manchu drawings in compiled fonts, including the webfonts."""

import argparse
import json
import re
from functools import lru_cache
from io import BytesIO
from itertools import product
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from metadata import WEIGHTS

# Unicode Technical Note 57, table 19, including letters used in loanwords.
LETTERS = "ᠠᡝᡳᡟᠣᡠᡡᠨᠩᡴᡤᡥᠪᡦᠰᡧᡨᡩᠯᠮᠴᠵᠶᡵᡶᠸᠺᡬᡭᡮᡯᡰᡱᡷ"
# A bow and a vowel can share a glyph, as in gi, he, ge, ba.
WORDS = {"ᠮᠠᠨᠵᡠ": 5, "ᡤᡳᠰᡠᠨ": 4, "ᡥᡝᡵᡤᡝᠨ": 4, "ᠠᠮᠪᠠ": 3,
         "ᠠ᠊ᠠ": 3, "ᠸᡝᡳᠯᡝ": 5, "ᠠᡴᡩᠠᠨ": 5, "ᡥᠠᠨ": 3}


def shape(font, text, language="mnc", *, joined=False, seen=None):
    # The layout engine rotates a left-to-right run for vertical-lr.
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = language
    buf.guess_segment_properties()
    buf.flags = hb.BufferFlags.REMOVE_DEFAULT_IGNORABLES
    hb.shape(font, buf)
    ids = []
    previous = None
    x = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gid = info.codepoint
        box = font.get_glyph_extents(gid)
        # Shaping may leave a blank placeholder for a valid selector.
        if gid and not pos.x_advance and (not box or not box.width or not box.height):
            continue
        if not gid or not box or not box.width or not box.height or pos.x_advance <= 0:
            raise ValueError(f"Missing or empty Manchu glyph in {text!r}")
        if joined:
            origin = (x + pos.x_offset, pos.y_offset)
            if previous is not None:
                dx, dy = origin[0] - previous[0], origin[1] - previous[1]
                key = (ids[-1], gid, dx, dy)
                if seen is None or key not in seen:
                    before = outline(font, ids[-1])
                    after = outline(font, gid).transform(1, 0, 0, 1, dx, dy)
                    if not pathops.op(before, after, pathops.PathOp.INTERSECTION).area:
                        raise ValueError(f"Gap before glyph {len(ids) + 1} in {text!r}")
                    if seen is not None:
                        seen.add(key)
            previous = origin
        x += pos.x_advance
        ids.append(gid)
    if not ids:
        raise ValueError(f"Empty output for {text!r}")
    return ids


def outline(font, gid):
    path = pathops.Path()
    font.draw_glyph_with_pen(gid, path.getPen())
    return path


def check_manchu(font):
    for cp in [*map(ord, LETTERS), *range(0x1807, 0x1810)]:
        if not font.get_nominal_glyph(cp):
            raise ValueError(f"Missing Manchu U+{cp:04X}")
        if cp < 0x180B or cp > 0x180F:
            shape(font, chr(cp))

    scripts = font.face.get_table_script_tags("GSUB")
    if "mong" not in scripts:
        raise ValueError("Missing mong script in GSUB")
    index = scripts.index("mong")
    languages = font.face.get_script_language_tags("GSUB", index)
    if "MCH " not in languages:
        raise ValueError("Missing Manchu language system in GSUB")
    tags = set(font.face.get_language_feature_tags("GSUB", index, languages.index("MCH ")))
    if not {"isol", "init", "medi", "fina", "rclt"} <= tags:
        raise ValueError(f"Missing Manchu features: {tags}")

    for word, count in WORDS.items():
        run = shape(font, word, joined=True)
        shared = shape(font, word, "und")
        if len(run) != count or len(shared) != count:
            raise ValueError(f"Unexpected Manchu ligation in {word!r}")
        if set(run) & set(shared):
            raise ValueError(f"Manchu localization missing in {word!r}")
    isolated = shape(font, "ᠠ")
    if shape(font, "ᠠ\u200cᠠ") != isolated * 2:
        raise ValueError("ZWNJ failed to interrupt joining")
    joined = shape(font, "ᠠᠠᠠ", joined=True)
    forced = [shape(font, s)[0] for s in ("ᠠ\u200d", "\u200dᠠ\u200d", "\u200dᠠ")]
    if len(set(isolated + joined)) != 4 or joined != forced:
        raise ValueError("Unexpected positional forms for U+1820")
    for a, b, i in (("ᡴᠠ", "ᡴᡝ", 0), ("ᡴᠠ", "ᡴ\u180bᠠ", 0),
                    ("ᠠᠨᠠ", "ᠠᠨᡩᠠ", 1), ("ᡤᡳ", "ᡥᡳ", 0), ("ᠮᠣ", "ᠮᡠ", 1)):
        if shape(font, a)[i] == shape(font, b)[i]:
            raise ValueError(f"Missing distinction between {a!r} and {b!r}")


def check_drawings(font):
    # In sideways storage the spine is at y=365. The fork of final r
    # (Qingwen qimeng I.22 L1) is shorter and opens nearer the spine.
    for text, y, gap in (("ᡝᡵᡝ", -16, 24), ("ᠠᡵ", 70, 60)):
        fork = outline(font, shape(font, text)[1])
        bounds = sections(fork, y)
        if len(bounds) != 2 or bounds[1][0] - bounds[0][2] < gap:
            raise ValueError(f"Insufficient clearance between the arms of r in {text!r}")

    # A substitution can select a different glyph whose ink is identical.
    # Compare the two outlines, allowing for rounding at intermediate weights.
    for left, right, index in (("ᡝᡴ", "ᡝᡴᡝ", 1), ("ᡤᡝ", "ᡤ\u180cᡝ", 0),
                               ("ᠺᠠ", "ᡴᡝ", 0), ("ᡬᠠ", "ᡤᡝ", 0), ("ᡭᠠ", "ᡥᡝ", 0),
                               ("ᡯ\u180bᡳ", "ᡯᡳ", 0), ("ᠠᡳ\u180cᠨᠠᡥᠠ", "ᠠᡳᠨᠠᡥᠠ", 1),
                               ("ᠠᡨᠠ", "ᠠᡨᡝ", 1), ("ᠠᡩᠠ", "ᠠᡩᡝ", 1),
                               ("ᡝᠶᡝ", "ᡝᡵᡝ", 1)):
        a, b = (outline(font, shape(font, word)[index]) for word in (left, right))
        delta = pathops.op(a, b, pathops.PathOp.XOR)
        if delta.area < .025 * pathops.simplify(a).area:
            raise ValueError(f"Insufficient visible difference between {left!r} and {right!r}")

    # Count connected ink shapes and enclosed counters after joining the run.
    # The marked k needs two separate dots. A false contact between the flags
    # on l and m introduces a closed counter, especially at heavy weights.
    for text, expected in (
        ("ᡴ\u180c", (3, 0)), ("ᡴ\u180cᡝ", (3, 0)), ("ᡴ\u180cᡠ", (3, 1)),
        ("ᡝᠩ", (1, 0)), ("ᠪᠣ", (1, 3)), ("ᠪᡠ", (2, 3)), ("ᡴᡠ", (1, 1)), ("ᡥᡠ", (2, 2)),
        ("ᠠᠯᠮᠠ", (1, 0)), ("ᠠᠮᡶᠠ", (1, 0)), ("ᠠᠯᡶᠠ", (1, 0)),
        ("ᠪᡝᡶᠠ", (2, 1)), ("ᡩᡟᠠ", (2, 1)), ("ᠠᡩᠴᠠ", (2, 1)),
        ("ᠨᡳᠶᠠᠯᠮᠠ", (2, 0)), ("ᠠᡷᡶᠠ", (2, 1)), ("ᠠᡟᡶᠠ", (1, 0)),
        ("ᡳᠴᡝᠮᠯᡝᡵᡝ", (4, 0)), ("ᡳᠴᡝᠮᠯᡝᠮᡝ", (4, 0)),
        ("ᠪᡝᠯᠯᠠ", (2, 1)), ("ᠪᠣᠯᠯᠠ", (1, 3)), ("ᠠᠮᠮᡶᠠ", (1, 0)),
        ("ᡯ\u180bᡳ", (1, 0)), ("ᠠᡯ\u180bᡳ", (1, 0)), ("ᡯ\u180bᠮᠠ", (1, 0)),
        ("ᢚᡳ", (3, 1)), ("ᢚᠯᠠ", (3, 1)), ("ᢚᢚᠠ", (5, 2)),
        ("ᢨᡳᠯᡳ", (2, 2)), ("ᢒᠠᡦᠠᠪᠠᢨᠠᠮᠠ", (2, 4)), ("ᢏᡷᠠ", (2, 1)),
    ):
        ink = pathops.Path()
        x = 0
        for gid in shape(font, text, joined=True):
            ink.addPath(outline(font, gid).transform(1, 0, 0, 1, x, 0))
            x += font.get_glyph_h_advance(gid)
        ink.simplify()
        directions = [c.clockwise for c in ink.contours]
        actual = directions.count(False), directions.count(True)
        if actual != expected:
            raise ValueError(f"{text!r} has {actual} (ink shapes, counters), expected {expected}")


def positioned_glyphs(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = "mnc"
    buf.guess_segment_properties()
    buf.flags = hb.BufferFlags.REMOVE_DEFAULT_IGNORABLES
    hb.shape(font, buf)
    return [(font.get_glyph_name(i.codepoint), pos)
            for i, pos in zip(buf.glyph_infos, buf.glyph_positions)]


def check_ali_gali(font):
    # The three combining signs attach at the origin of the preceding
    # letter or ligature, including when it has a localized drawing.
    for text in ("ᡬ\u1885ᠣ", "ᡬ\u1886ᠣᠣ", "ᠠ\u18a9"):
        (_, base), (_, mark) = positioned_glyphs(font, text)[:2]
        if mark.x_advance or mark.y_offset or mark.x_offset != -base.x_advance:
            raise ValueError(f"Displaced Ali Gali mark in {text!r}")
    for text in ("ᢨᠣ᠈", "ᢨᡠ᠉"):
        syllable, stop = shape(font, text)
        edge = outline(font, syllable).bounds[2]
        start = font.get_glyph_h_advance(syllable) + outline(font, stop).bounds[0]
        if start - edge < 30:
            raise ValueError(f"Insufficient space before punctuation in {text!r}")


def check_punctuation(font):
    # In the 1832 and 1889 prints the point is solid and narrows downward
    # (toward the right in sideways storage). A full stop repeats the point.
    for char, count in (("᠈", 1), ("᠉", 2)):
        [gid] = shape(font, char)
        if not font.get_glyph_name(gid).endswith(".mnc"):
            raise ValueError(f"Missing localized punctuation in {char!r}")
        marks = sorted(pathops.simplify(outline(font, gid)).contours,
                       key=lambda c: c.bounds[0])
        if len(marks) != count or any(c.clockwise for c in marks):
            raise ValueError(f"Expected {count} solid points in {char!r}")
        if count == 2 and marks[1].bounds[0] - marks[0].bounds[2] < 80:
            raise ValueError("Manchu full stop needs two separated points")
        for mark in marks:
            left, bottom, right, top = mark.bounds
            # Compare the width at the trailing end with the full width.
            tip = [y for x, y in mark.points if x >= right - .2 * (right - left)]
            if max(tip) - min(tip) > .6 * (top - bottom):
                raise ValueError(f"Lost the downward point in {char!r}")


def check_lingzhi(font, text):
    """Read across the page turn in the 1712 printing, volume 1, scans 13–14."""
    columns = (
        "ᠠᡵᠪᡠᠨ᠈ ᠯᡳᠩ ᡷᡳ\u202fᡳ ᡴᡡᡨᡥᡡᡵᡳ",
        "ᠠᡩᠠᠯᡳ᠈ ᡨᡠᡤᡳ\u202fᡳ ᠪᠠᡴᠰᠠᠯᠠᡥᠠ ᠠᡩᠠᠯᡳ᠈ ᡤᡝᠯᡳ",
        "ᡰᡠ ᡳ\u202fᡳ ᠠᡩᠠᠯᡳ᠉",
    )
    if text != " ".join(columns):
        raise ValueError("Check Lingzhi particles, spelling and points against the 1712 print")

    def parts(word, index):
        glyph = shape(font, word, joined=True)[index]
        ink = pathops.simplify(outline(font, glyph))
        return sorted(ink.contours, key=lambda c: abs(c.area), reverse=True)

    # In sideways storage x increases down the page. The ring sits beside
    # the opening diagonal, below its top, with a clear counter and spine.
    stem, ring, hole = sorted(parts("ᡷᡳ", 0), key=lambda c: c.bounds[1])
    if (ring.clockwise or not hole.clockwise or ring.bounds[0] < stem.bounds[0]
            or ring.bounds[1] - stem.bounds[3] < 45 or hole.bounds[3] - hole.bounds[1] < 90):
        raise ValueError("Check the height, opening and clearance of the ring in zhi")

    # A pair on the left of k and a single dot to the right of u.
    spine, dot1, dot2 = parts("ᠪᠠᡴᠰᠠᠯᠠᡥᠠ", 1)
    if any(c.clockwise or c.bounds[3] >= spine.bounds[1] for c in (dot1, dot2)):
        raise ValueError("Missing left-hand dots on k in baksalaha")
    vowel = parts("ᡰᡠ", 1)
    if len(vowel) != 3 or sum(c.clockwise for c in vowel) != 1 or not any(
            not c.clockwise and c.bounds[1] > 480 for c in vowel):
        raise ValueError("Expected the dotted short vowel in ru")
    if shape(font, "ᡰᡠ") != shape(font, "ᡰᡠ\u180c"):
        raise ValueError("Explicit and contextual short u in ru disagree")


def check_prose(font, passages):
    check_punctuation(font)
    # Keep the specimen in agreement with the four prints cited in Manchu.md.
    check_lingzhi(font, passages[0])
    classic, ode, treaty = passages[1:]
    if (any(word not in classic for word in ("ᠮᡝᠩᡯᡳ\u202fᡳ", "ᡨᡝᡥᡝ\u202fᡳ",
                                            "ᠠᡩᠠᡴᡳ\u202fᠪᡝ", "ᠰᡳᡵᡤᡝ\u202fᠪᡝ"))
            or re.findall("[᠈᠉]", classic) != list("᠈᠈᠈᠈")):
        raise ValueError("Check the particles and punctuation against the 1832 printing")
    if "ᡬᠠᡳ ᡦᡳᠩ ᡥᡳᠶᠠᠨ" not in ode or re.findall("[᠈᠉]", ode) != list("᠈᠈᠈"):
        raise ValueError("Check Gaiping and the punctuation against the 1828 printing")
    if "ᠠᡳᠨᠠᡥᠠ" not in treaty or re.findall("[᠈᠉]", treaty) != list("᠈᠈᠈᠉"):
        raise ValueError("Check ainaha and the punctuation against the 1889 printing")

    # The transcription of ainaha requests an alternate. The explicit
    # selector in jafafi agrees with the contextual form before i.
    for word, letter, expected in (
        ("ᠠᡳᠨᠠᡥᠠ", "u1873", ["II"]),
        ("ᠠᡳ\u180cᠨᠠᡥᠠ", "u1873", ["AI"]),
        ("ᠵᠠᡶᠠᡶᡳ", "u1876", ["V", "W"]),
        ("ᠵᠠᡶᠠᡶ\u180bᡳ", "u1876", ["V", "W"]),
    ):
        names = [name for name, pos in positioned_glyphs(font, word)
                 if pos.x_advance and name.startswith(letter + ".")]
        if names != [f"{letter}.{form}.medi.mnc" for form in expected]:
            raise ValueError(f"Unexpected medial form in {word!r}: {names}")

    # Keep each paragraph intact. Splitting on Unicode whitespace would
    # change the particle i following a narrow no-break space.
    readings = (
        {"u1877.Ic.init": 1, "u1874.Hx.medi": 1, "u1870.Rr.init": 1,
         "u1873.AI.isol": 1, "u1873.I.isol": 3, "u1808": 3, "u1809": 1},
        {"u1873.Iy.fina": 1, "u182A_u185D.BAt.isol": 2},
        {"u186C_u1820.KhA.init": 1, "u1866_u1873.PbI.init": 1, "u1865_u1873.GcI.init": 2},
        {"u1873.II.medi": 1, "u1876.V.medi": 1, "u1876.W.medi": 1},
    )
    check_lines(font, zip(passages, readings, strict=True))


def check_lines(font, cases):
    """Verify the positioned ink in whole lines, including spaced particles."""
    def counts(path):
        directions = [c.clockwise for c in path.contours]
        return directions.count(False), directions.count(True)

    @lru_cache(None)
    def drawing(name):
        path = pathops.simplify(outline(font, font.get_glyph_from_name(name)))
        return path, counts(path)

    for text, targets in cases:
        glyphs = positioned_glyphs(font, text)
        visible = [name for name, pos in glyphs if pos.x_advance]
        for name, expected in targets.items():
            if visible.count(name + ".mnc") != expected:
                raise ValueError(f"Expected {expected} occurrences of {name} in {text!r}")
        if any(n == ".notdef" or n.startswith("fvs") for n in visible):
            raise ValueError(f"Unexpected visible forms in {text!r}: {visible}")
        # III.3 and III.8 also give the short genitive i on its own,
        # encoded with FVS1. A longer word beginning with i is different.
        particles = re.findall(r"(?:\u202fᡳ\u180b?|(?:^|[ ᠈᠉])ᡳ\u180b)(?=$|[ ᠈᠉\u202f])", text)
        if visible.count("u1873.I.isol.mnc") != len(particles):
            raise ValueError(f"Missing particle i in {text!r}")
        if visible.count("space") + visible.count("space.mong") != text.count(" "):
            raise ValueError(f"Word spacing changed in {text!r}")
        # Measure the actual positioned glyphs. Two adjacent letters
        # share a spine. Punctuation must have no contact with that spine.
        previous = None
        x = 0
        for name, pos in glyphs:
            if not pos.x_advance:
                continue
            origin = x + pos.x_offset, pos.y_offset
            x += pos.x_advance
            if name in ("space", "space.mong", "space.suffix", "uni00A0", "uni202F"):
                previous = None
                continue
            if previous:
                left, px, py = previous
                a, (c, h) = drawing(left)
                b, (d, k) = drawing(name)
                b = b.transform(1, 0, 0, 1, origin[0] - px, origin[1] - py)
                joined = not name.startswith(("u1808", "u1809"))
                union = pathops.op(a, b, pathops.PathOp.UNION)
                if counts(union) != (c + d - joined, h + k):
                    raise ValueError(f"Broken join or ink collision between {left} and {name} in {text!r}")
            previous = name, *origin


def printing_samples(html):
    """The contents of both books are bound in volume 1, scans 8–10 and 59–61."""
    contents = Path(__file__).with_name("manchu_1712.txt").read_text(encoding="utf-8").splitlines()
    if len(contents) != 36 or any("᠈ " not in line or not line.endswith("᠉") for line in contents):
        raise ValueError("Expected all 36 scene headings and their verse or tune labels")
    samples = dict(re.findall(r'1712-([a-z]+)\.jpg"[^>]*>\s*<span lang="mnc">([^<]+)</span>', html))
    if len(samples) != 16:
        raise ValueError("Expected 16 more printed details from both volumes")
    # A selector is a modern way to request the form visible on this page.
    # Do not change the default shaping of every occurrence of the word.
    for key, expected in (
        ("an", "ᠠᠨ\u180bᡶᡠᠯᠠᠮᠪᡳᡥᡝ᠈"), ("go", "ᡩ\u180bᡳ ᡬᠣ"),
        ("long", "ᡬᠣ\u180c ᡶᡠᠩ"), ("diyan", "ᡠ ᡳᠩ ᡩ\u180bᡳᠶᠠᠨ\u202fᡳ"),
        ("short", "ᡯ\u180bᡳ"), ("rehe", "ᡰᡝ ᡥᠣ\u202fᡳ ᠪᠠ᠈"),
    ):
        if samples.get(key) != expected:
            raise ValueError(f"Check the 1712 specimen reading for {key}")
    targets = {
        "shi": "u1867.Sp.init", "medial": "u1867.Sp.medi", "spring": "u1829_u1828.AGN.medi",
        "an": "u1828.N.medi", "gai": "u186C_u1820.KhA.init", "kan": "u183A_u1820.K2A.init",
        "go": "u186C_u1823.KhO.isol", "long": "u1823.U.fina", "sy": "u182A_u185D.BAt.isol",
        "chi": "u1871.Cc.init", "pun": "u1866_u1860.PbOh.init", "diyan": "u1869.Tt.init",
        "rehe": "u1870.Rr.init", "ru": "u1860.Oh.fina", "dzi": "u186F.Zs.init", "short": "u186F.Zs2.init",
    }
    cases = [(samples[key], {glyph: 1}) for key, glyph in targets.items()]
    # Prose, repeated š, and contrasting b/p in the production credits.
    cases.extend([
        ("ᠯᡳᠣ ᡯᡠᠩ ᠶᡠᠸᠠᠨ\u202fᡳ", {"u186F.Zs.init": 1}),
        ("ᡶᠠᡧᡧᠠᡥᠠ ᠪᠠᠪᡝ", {"u1867.Sp.medi": 2, "u182A_u185D.BAt.fina": 1}),
        ("ᠸᠠᠩ ᡨᡠ ᠪᡳᠩ᠈", {"u182A_u1873.BI.init": 1}),
        ("ᠯᡳ ᡤᡠᠸᡝ ᡦᡳᠩ᠉", {"u1866_u1873.PbI.init": 1}),
    ])
    return cases + [(line, {"u1809": 1}) for line in contents]


def sections(path, y):
    # A thin strip parallel to the spine (y = 365 in sideways storage).
    strip = pathops.Path()
    pen = strip.getPen()
    pen.moveTo((-200, y))
    for point in ((1900, y), (1900, y + 2), (-200, y + 2)):
        pen.lineTo(point)
    pen.closePath()
    cuts = pathops.op(path, strip, pathops.PathOp.INTERSECTION)
    return sorted(c.bounds for c in cuts.contours)


def check_printing(font, cases):
    check_lines(font, cases)

    def ink(text, index=0):
        return pathops.simplify(outline(font, shape(font, text, joined=True)[index]))

    for text, index in (("ᡧᡳ", 0), ("ᠠᡧᠠ", 1)):
        letter = ink(text, index)
        if len(list(letter.contours)) != 1 or len(sections(letter, 81)) != 2:
            raise ValueError(f"Expected a joined crown and open fork on š in {text!r}")

    # The two diagonal strokes of a loan initial are separate at the top,
    # meet, then part again. The lower arm of sy must also clear the tail.
    for text in ("ᠺᠠᠨ", "ᡬᠠᡳ", "ᡭᠠ", "ᡭᠣ", "ᡭᠠᡳ", "ᡭᠣᡳ"):
        letter = ink(text)
        # Exclude the tooth below the bow when probing the crossed head.
        profile = [sum(c[0] < 600 for c in sections(letter, y)) for y in (21, 161, 304)]
        if profile != [2, 1, 2]:
            raise ValueError(f"Check the crossed initial in {text!r}")
    arms = sections(ink("ᠰᡟ", 1), 626)
    if len(arms) != 3 or min(b[0] - a[2] for a, b in zip(arms, arms[1:])) < 65:
        raise ValueError("The fork on sy is closing up or touching its tail")

    # Compare only the two external contours. Ignore the bowl or ring counter.
    def body_and_mark(text):
        return sorted((c.bounds for c in ink(text).contours if not c.clockwise), key=lambda r: r[1])

    body, dot = body_and_mark("ᠪᡝ")
    if dot[1] <= body[3] or dot[2] > (body[0] + body[2]) / 2:
        raise ValueError("The dot of detached be must sit beside the upper loop")
    stem, ring = body_and_mark("ᡱᡳ")
    arm = sections(ink("ᡱᡳ"), 250)[-1]
    if ring[1] - stem[3] < 45 or ring[0] + ring[2] >= arm[0] + arm[2]:
        raise ValueError("The ring of chi must sit above the return and clear the stem")


def primer_samples(html):
    """Check the scan and live text pairs from Qingwen qimeng, vol. 1."""
    pairs = re.findall(r'1732-([a-z]+)\.jpg"[^>]*>\s*<span lang="mnc">([^<]+)</span>', html)
    # Leaf 9a/b, then scans 21, 23 and 24. K, G and H share the crossed head.
    letters = {"k": "ᠺ", "g": "ᡬ", "h": "ᡭ", "a": "ᠠ", "o": "ᠣ", "i": "ᡳ", "r": "ᡵ", "n": "ᠨ"}
    keys = "ka ga ha ko go ho hai hoi har hor han hon".split()
    if pairs != [(key, "".join(letters[c] for c in key)) for key in keys]:
        raise ValueError("Check the twelve syllables against the 1732 primer")
    return [word for _, word in pairs]


def check_primer(font, words):
    """A dot and a hollow ring distinguish G and H from unmarked K."""
    for word in words:
        gids = shape(font, word, joined=True)
        name = font.glyph_to_string(gids[0])
        prefix = f"u{ord(word[0]):04X}_u{ord(word[1]):04X}."
        position = "isol" if len(word) == 2 else "init"
        if len(gids) != len(word) - 1 or not name.startswith(prefix) or not name.endswith(f".{position}.mnc"):
            raise ValueError(f"Expected a localized initial with its vowel in {word!r}, got {name}")
        ink = pathops.simplify(outline(font, gids[0]))
        bodies = sorted((c.bounds for c in ink.contours if not c.clockwise), key=lambda b: b[1])
        holes = [c.bounds for c in ink.contours if c.clockwise]
        marks = 0 if word[0] == "ᠺ" else 1
        counters = int(word[1] == "ᠣ") + int(word[0] == "ᡭ")
        if len(bodies) != 1 + marks or len(holes) != counters:
            raise ValueError(f"Unexpected mark or vowel loop in {word!r}")
        if word[0] == "ᡭ":
            check_h_ring(bodies, holes, word)


def check_h_ring(bodies, holes, label):
    # Sideways storage puts the ring above the bow. In Ho, distinguish its
    # counter from the vowel loop on the other side of the spine.
    if len(bodies) != 2 or not holes:
        raise ValueError(f"Missing loanword h ring in {label!r}")
    body, ring = bodies
    hole = max(holes, key=lambda b: b[1])
    if not (ring[0] < hole[0] < hole[2] < ring[2] and ring[1] < hole[1] < hole[3] < ring[3]):
        raise ValueError(f"Filled loanword h ring in {label!r}")
    if not 55 <= ring[1] - body[3] <= 105 or hole[3] - hole[1] < 100:
        raise ValueError(f"Check the spacing and opening of the loanword h ring in {label!r}")


def check_dictionary_finals(font):
    """Book 3, scans 13 and 19. The last stroke descends as it sweeps left."""
    # Below 5 px the Mongolian edition shifts the spine and the final
    # strokes together. Keep all three sections relative to the spine.
    bar = font.get_glyph_extents(font.get_nominal_glyph(0x180A))
    shift = round(bar.y_bearing + bar.height / 2 - 365)

    def center(path, y):
        cuts = sections(path, y + shift)
        if not cuts:
            raise ValueError(f"Missing final stroke at {y}")
        left, _, right, _ = cuts[-1]
        return (left + right) / 2

    for text in ("ᡝᡴ", "ᡡᡴ", "ᠠᡴ\u180c", "ᠠᠪ", "ᡶᡳᠪ"):
        path = outline(font, shape(font, text, joined=True)[-1])
        # The font stores the vertical text sideways. Follow the last
        # intersection from just right of the spine to near the left tip.
        if center(path, 46) - center(path, 445) < 20 or not sections(path, -93 + shift):
            raise ValueError(f"Short or upturned final stroke in {text!r}")
    if shape(font, "ᠠᡴ\u180b")[-1] != shape(font, "ᡝᡴ")[-1]:
        raise ValueError("FVS1 should request the curved final k")
    if shape(font, "ᠠᠪ\u180b")[-1] == shape(font, "ᠠᠪ")[-1]:
        raise ValueError("FVS1 should retain the alternate final b")


def palace_columns():
    """Berlin, Libri sin. 135/142. Each series ends with a ruled blank."""
    path = Path(__file__).with_name("manchu_palace.tsv")
    columns = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        image, column, text = line.split("\t")
        ref = int(image), int(column)
        if ref in columns or not 1 <= len(text.split()) <= 9:
            raise ValueError(f"Check palace table at {ref}")
        columns[ref] = text
    # The first series includes ši. The extensions on the third page
    # vary by series, especially the nine extra forms in -ioi and -iong.
    endings = ("785", "6683", "2", "672", "6683", "2", "2", "2", "2", "662", "2", "2")
    expected = {}
    for j, ending in enumerate(endings):
        lengths = ("999996" if j == 0 else "999986") + "7998999" + ending
        for i, length in enumerate(lengths):
            expected[47 + 4 * j + i // 6, i % 6 + 1] = int(length)
    if {ref: len(text.split()) for ref, text in columns.items()} != expected:
        raise ValueError("Check printed syllable counts against the 180 palace columns")
    return columns


def palace_samples(html):
    columns = palace_columns()
    details = re.findall(r'<small>(\d+) · (\d)</small></figcaption>\s*'
                         r'<div class="source-pair">\s*<img src="manchu/pj-([a-z]+)\.jpg"[^>]*>'
                         r'\s*<span lang="mnc">([^<]+)</span>', html)
    if len(details) != 36 or len({key for _, _, key, _ in details}) != 36:
        raise ValueError("Expected 36 details from the printed syllabary")
    for image, column, key, text in details:
        if text not in columns.get((int(image), int(column)), "").split():
            raise ValueError(f"Check printed syllable {key} at {image} · {column}")
    targets = {
        (49, 2): {"u186E.Cs.init": 5, "u185F.Ai.fina": 1},
        (49, 3): {"u186F.Zs.init": 4, "u186F.Zs2.init": 1, "u1873.Iy.fina": 1},
        (49, 4): {"u185F.Ai.fina": 1, "u1871.Cc.init": 1, "u1877.Ic.init": 1},
        (61, 3): {"u1870.Rr.init": 3},  # Ran, Ren, Rin
        (65, 3): {"u1870.Rr.init": 2},  # Rang, Reng
    }
    # Each third page starts with ro, ru, rū, then two forms of f.
    for image in range(49, 94, 4):
        targets[image, 1] = {"u1876.V.init": 2, "u1876.W.init": 4}
    # The added -ioi and -iong groups start after the two R syllables.
    for image, final in ((53, "u1873.I.fina"), (65, "u1829.AG.fina")):
        targets[image, 4] = {"u1870.Rr.init": 2, "u1874_u1873.GI.init": 1,
                             "u1864_u1873.GhI.init": 1, "u1865_u1873.GcI.init": 1,
                             "u1823.O.medi": 7, final: 8}
        targets[image, 5] = {"u1873.AI.init": 1, "u1823.O.medi": 3, final: 3}
    return [(text, targets.get(ref, {})) for ref, text in columns.items()]


def check_palace(font):
    """Trace the leftward stroke in series 1."""
    bar = font.get_glyph_extents(font.get_nominal_glyph(0x180A))
    spine = round(bar.y_bearing + bar.height / 2)

    def depth(path, distance):
        cuts = sections(path, spine - distance)
        if not cuts:
            raise ValueError(f"Missing vowel stroke at {distance} from spine")
        left, _, right, _ = cuts[-1]
        return (left + right) / 2

    for text in "ᡝ ᠪᠠ ᠪᡝ ᡦᠠ ᡦᡝ ᡴᡝ ᡤᡝ ᡥᡝ ᠺᠠ ᡬᠠ ᡭᠠ ᡯ᠋ᡳ".split():
        path = outline(font, shape(font, text, joined=True)[-1])
        reach = 395 if text == "ᡯ᠋ᡳ" else 465
        if depth(path, 340) - depth(path, 90) < 20 or not sections(path, spine - reach):
            raise ValueError(f"Short or upturned vowel stroke in {text!r}")
    if shape(font, "ᡯ᠋ᡳ")[0] == shape(font, "ᡯᡳ")[0]:
        raise ValueError("Preserve the short arm of dz requested by FVS1")


def check_palace_k(font):
    """Series 6, all 112 positions. The vowel alone does not predict the ending."""
    curved = font.get_glyph_from_name("u1874.G4.fina.mnc")
    dotted = font.get_glyph_from_name("u1874.Hx2.fina.mnc")
    # Berlin 67–69. List the curved endings column by column, omitting
    # blank cells. Note dek but not tek, and Kak, Gak, Hak but not Kok, Gok, Hok.
    curved_positions = (
        "268", "3", "12359", "268", "358", "4",
        "6", "359", "268", "358", "123789", "1238",
        "359", "2",
    )
    columns = palace_columns()
    for i, positions in enumerate(curved_positions):
        line = columns[67 + i // 6, i % 6 + 1]
        for row, text in enumerate(line.split(), 1):
            expected = curved if str(row) in positions else dotted
            if shape(font, text)[-1] != expected:
                raise ValueError(f"Wrong final k in {text!r}")


def edition_samples(html, edition="1732"):
    """Match each printing's illustrated readings to its own scan references."""
    prefix, count, illustrated = {
        "1732": ("qm", 88, 24),
        "sanhuaitang": ("sh", 124, 24),
        "yuzhi": ("yz", 124, 40),
    }[edition]
    path = Path(__file__).with_name(f"manchu_{edition}.tsv")
    lines = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()
             if line and not line.startswith("#")]
    pairs = re.findall(r'<small>((?:[IV]+|\d+)\.\d+ [LR]\d)</small></figcaption>\s*'
                       rf'<div class="source-pair">\s*<img src="manchu/{prefix}-([a-z]+)\.jpg"[^>]*>'
                       r'\s*<span lang="mnc">([^<]+)</span>', html)
    details = [(ref, key, text) for ref, key, text, _ in lines if key != "-"]
    if pairs != details or len(pairs) != illustrated or len(lines) != count:
        raise ValueError(f"Check the {edition} details, scan numbers and readings")
    return [(text, {name: 1 for name in targets.split() if name != "-"})
            for _, _, text, targets in lines]


def fengse_samples(html):
    """Sanhuaitang I.16 and IV.5, then imperial dictionary 36, scan 20."""
    cases = [
        ("fe", "ᡶᡝ", {"u1876.V.init": 1}),
        ("fi", "ᡶᡳ", {"u1876.W.init": 1}),
        ("basin", "ᡶᡝᠩᠰᡝ", {"u1876.V.init": 1, "u185D.Ah.medi": 1, "u185D.Ah.fina": 1}),
        ("pot", "ᡶᡝᠩᠰᡝ᠈", {"u1876.V.init": 1, "u185D.Ah.fina": 1, "u1808": 1}),
        ("small", "ᡶᡝᠩᠰᡝᡴᡠ᠈", {"u1876.V.init": 1, "u185D.Ah.medi": 2,
                             "u1874_u1860.GO.fina": 1, "u1808": 1}),
        ("fire", "ᡶᡳᠯᡝᡴᡠ᠈", {"u1876.W.init": 1, "u1874_u1860.GO.fina": 1, "u1808": 1}),
    ]
    pairs = re.findall(r'manchu/f-([a-z]+)\.jpg"[^>]*>\s*<span lang="mnc">([^<]+)</span>', html)
    if pairs != [(key, word) for key, word, _ in cases]:
        raise ValueError("Check the two f forms and printed headword points")
    return [(word, targets) for _, word, targets in cases]


def jafafi_samples(html):
    """The imperial dictionary (juan 8, 42a), the 1732 primer and Möllendorff."""
    word = "ᠵᠠᡶᠠᡶᡳ"
    both = {"u1876.V.medi": 1, "u1876.W.medi": 1}
    entries = [
        ("tufun", "ᡨᡠᡶᡠᠨ", {"u1868.Tb.init": 1, "u1876.W.medi": 1}),
        ("head", word, both),
        ("kurbume", "ᡴᡠᡵᠪᡠᠮᡝ", {"u182A_u1860.BOh.medi": 1}),
        ("fiyelembi", "ᡶᡳᠶᡝᠯᡝᠮᠪᡳ", {"u1876.W.init": 1, "u182A_u1873.BI.fina": 1}),
        ("gloss", word, both),
        ("repeat", word, both),
        ("primer", word, both),
        ("reader", word + "᠈", {**both, "u1808": 1}),
    ]
    pairs = re.findall(r'manchu/jf-([a-z]+)\.jpg"[^>]*>\s*<span lang="mnc">([^<]+)</span>', html)
    if pairs != [(key, text) for key, text, _ in entries]:
        raise ValueError("Check the printed forms of jafafi and the point in the 1892 text")
    return [(text, targets) for _, text, targets in entries] + [
        (" ".join(text for _, text, _ in entries[:4]),
         {"u1876.V.medi": 1, "u1876.W.medi": 2, "u1876.W.init": 1}),
        ("ᡨᠠᡨᠠᠮᡝ ᠵᠠᡶᠠᡶᡳ ᠪᡝᠶᡝ", both),
        ("ᠵᡳᡥᠠ ᠵᠠᡶᠠᡶᡳ", both),  # 1732, II.60 L4
        ("ᠮᡠᠵᡳᠯᡝᠨ ᠪᡝ ᡨᡝᠩ ᠰᡝᠮᡝ ᠵᠠᡶᠠᡶᡳ᠈ ᡤᡡᠨᡳᠨ ᠵᡳᡵᡴᡡᡶᡳ ᡨᠠᠴᡳᠴᡳ",
         {"u1876.V.medi": 1, "u1876.W.medi": 2, "u1808": 1}),
    ]


def check_dental_heads(font):
    # The upright of tu in tufun must stand above the pointed shoulder.
    # Compare the two heads in ton/tun and their dotted companions.
    for text in ("ᡨᡠᡶᡠᠨ", "ᡩᡠ", "ᡨᠣᠨ", "ᡩᠣ"):
        letter = outline(font, shape(font, text)[0])
        stem = sections(letter, 365)
        bow = sections(letter, 538)
        if not stem or len(bow) != 2 or bow[1][0] - bow[0][2] < 80:
            raise ValueError(f"Closed or missing initial loop in {text!r}")
        rise = bow[0][0] - stem[0][0]
        if (text[1] == "ᡠ" and rise < 95) or (text[1] == "ᠣ" and rise > 85):
            raise ValueError(f"Check the height of the opening stem in {text!r}")


def check_fengse(font, cases):
    check_lines(font, cases)
    long_f = shape(font, "ᡶᡝᠩᠰᡝ")
    short_f = shape(font, "ᡶ\u180bᡝᠩᠰᡝ")
    if long_f[0] == short_f[0] or long_f[1:] != short_f[1:] or short_f[0] != shape(font, "ᡶᡳ")[0]:
        raise ValueError("FVS1 must change only the initial to the short f of fi")

    # Sanhuaitang II.21 L4 gives both medial strokes in one word. Only
    # the long f crosses from the right, and both tips turn back inward.
    jafafi = shape(font, "ᠵᠠᡶᠠᡶᡳ", joined=True)
    for gid, crosses in ((long_f[0], True), (short_f[0], False),
                         (jafafi[2], True), (jafafi[4], False)):
        letter = outline(font, gid)
        left, right = sections(letter, 155), sections(letter, 525)
        if len(left) != 2 or left[1][0] - left[0][2] < (60 if crosses else 24):
            raise ValueError(f"Missing or closed hook in {font.glyph_to_string(gid)}")
        if len(right) != int(crosses):
            raise ValueError("Only long f should extend to the right of the stem")
        if crosses and left[0][0] - right[0][0] < 70:
            raise ValueError("The long f must slope down toward the left")


def check_qimeng(font, cases):
    """Verify the ink as well as the selected glyph names in the four books."""
    check_lines(font, cases)

    def ink(text, index=0):
        return pathops.simplify(outline(font, shape(font, text, joined=True)[index]))

    # In I.18 the horizontal arm of ts crosses the bar. The arm of dz
    # stops there. Measure in the direction across the vertical column.
    if ink("ᡮᡝ").bounds[3] - ink("ᡯᡝ").bounds[3] < 140:
        raise ValueError("Loanword ts needs a visible projection beyond the bar of dz")
    body, dot = sorted((c.bounds for c in ink("ᡦᡝ").contours if not c.clockwise), key=lambda r: r[1])
    if dot[1] <= body[3] or dot[2] >= (body[0] + body[2]) / 2:
        raise ValueError("The dot of pe must sit beside its upper loop")
    # In I.27 the outer point sits lower on the page than the inner one.
    outer, inner, stem = sorted((c.bounds for c in ink("ᠠᡴ", -1).contours), key=lambda r: r[1])
    if outer[0] - inner[0] < 120 or inner[1] - outer[1] < 110 or stem[1] <= inner[1]:
        raise ValueError("Check the two diagonal dots of final k")
    for word in ("ᠰᠠᠩ", "ᠠᠪ", "ᡤᡠᠩ"):
        # Probe the left return near its tip, below the teeth or loop.
        letter = ink(word, -1)
        if not any(x > 535 and y < -85 for c in letter.contours for x, y in c.points):
            raise ValueError(f"Shortened final sweep in {word!r}")
    # Synthetic neighbors stress the f/w returns. At ExtraBold a return
    # can close the space above c and j, including the ringed loan forms.
    for start in ("ᠸ", "ᡶ", "ᡶ\u180b"):
        check_lines(font, ((left + start + right, {}) for left in ("", "ᠠ")
                           for right in ("ᠴ", "ᠵ", "ᡱ", "ᡷ")))


def check_reference(font, directory):
    """Compare the selected base forms with the upstream Manchu shaping tests."""
    aliases = {"space.mong": "space", "space.suffix": "nbspace",
               "nirugu": "uni180A", "uni202F": "nnbsp", "uni00A0": "nbspace"}

    def canonical(name):
        name = name.removesuffix(".mnc")
        return aliases.get(name, name)

    count = 0
    for suite in ("core-man", "core-mag"):
        cases = json.loads((directory / (suite + ".json")).read_text(encoding="utf-8"))
        for case in cases["tests"]:
            buf = hb.Buffer()
            buf.add_str(case["input"])
            buf.language = "mnc"
            buf.guess_segment_properties()
            hb.shape(font, buf)
            expected = [canonical(item.partition("=")[0]) for item in case["expectation"].split("|")]
            actual = [canonical(font.glyph_to_string(info.codepoint)) for info in buf.glyph_infos]
            if expected != actual:
                raise ValueError(f"{suite} {case['input']!r} expected {expected}, got {actual}")
            count += 1
    print(f"Matched {count} Manchu reference sequences.")


def check_interpolation(font):
    """Check counters, detached marks and line bounds throughout the weight axis."""
    glyphs = {gid: name for gid in range(font.face.glyph_count)
              if (name := font.get_glyph_name(gid)) and name.endswith(".mnc")}
    if not glyphs:
        raise ValueError("No Manchu drawings found")
    previous = {}
    for weight in range(100, 801, 25):
        font.set_variations({"wght": weight})
        for gid, name in glyphs.items():
            ink = pathops.simplify(outline(font, gid))
            contours = list(ink.contours)
            if not contours or ink.bounds[1] < -290 or ink.bounds[3] > 970:
                raise ValueError(f"{name} is empty or extends beyond the line at {weight}")
            if name.startswith("u186D") and (".init." in name or ".isol." in name):
                bodies = sorted((c.bounds for c in contours if not c.clockwise), key=lambda b: b[1])
                check_h_ring(bodies, [c.bounds for c in contours if c.clockwise], (name, weight))
            counts = (len(contours), sum(c.clockwise for c in contours))
            if gid in previous:
                parts, area = previous[gid]
                if parts != counts or ink.area <= area:
                    raise ValueError(f"{name} lost a contour or stroke weight at {weight}")
            previous[gid] = counts, ink.area
    print(f"Checked {len(glyphs)} Manchu outlines at 29 weights.")


def check_file(path, reference=None):
    with TTFont(path, recalcTimestamp=False) as source:
        source.flavor = None  # HarfBuzz needs an uncompressed sfnt for WOFF2.
        data = BytesIO()
        source.save(data)
    font = hb.Font(hb.Face(data.getvalue()))
    if reference:
        check_reference(font, reference)
    if font.face.axis_infos and path.suffix == ".ttf":
        check_interpolation(font)
    html = Path(__file__).resolve().parents[1] / "docs" / "manchu.html"
    source_text = html.read_text(encoding="utf-8")
    passages = re.findall(r'<p lang="mnc">([^<]+)</p>', source_text)
    samples = printing_samples(source_text)
    primer = primer_samples(source_text)
    qimeng = edition_samples(source_text)
    sanhuaitang = edition_samples(source_text, "sanhuaitang")
    yuzhi = edition_samples(source_text, "yuzhi")
    palace = palace_samples(source_text)
    fengse = fengse_samples(source_text)
    jafafi = jafafi_samples(source_text)
    if len(passages) != 4:
        raise ValueError("Missing Manchu reading examples")
    areas = {}
    for weight in [*WEIGHTS, 375, 625] if font.face.axis_infos else [None]:
        if weight:
            font.set_variations({"wght": weight})
        try:
            check_manchu(font)
            check_drawings(font)
            check_ali_gali(font)
            check_primer(font, primer)
            check_fengse(font, fengse)
            check_lines(font, jafafi)
            check_dental_heads(font)
            check_dictionary_finals(font)
            check_palace(font)
            if weight in (None, 100, 400, 625, 800):
                check_prose(font, passages)
                check_printing(font, samples)
                check_qimeng(font, qimeng)
                check_lines(font, sanhuaitang)
                check_lines(font, yuzhi)
                check_lines(font, palace)
                check_palace_k(font)
                # Use the same short joining strokes as the alphabet specimen.
                for c in LETTERS:
                    for sample in (c, c + "᠊", "᠊" + c + "᠊", "᠊" + c):
                        local = shape(font, sample, joined=True)
                        if set(local) & set(shape(font, sample, "und")):
                            raise ValueError(f"Missing Manchu form in {sample!r}")
                # Include boundaries between custom letters and shared clusters.
                seen = set()
                for a, b in product(LETTERS, repeat=2):
                    for sample in (a + b, "ᠠ" + a + b, a + b + "ᠠ", "ᠠ" + a + b + "ᠠ"):
                        shape(font, sample, joined=True, seen=seen)
            if weight in (100, 400, 800):
                for word in WORDS:
                    area = sum(abs(outline(font, gid).area) for gid in shape(font, word))
                    if area <= areas.get(word, 0):
                        raise ValueError(f"Expected heavier Manchu strokes for {word}")
                    areas[word] = area
        except ValueError as error:
            raise ValueError(f"{path} (wght={weight}): {error}") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, help="Noto Sans Mongolian qa/shaping_tests directory")
    parser.add_argument("fonts", type=Path, nargs="+", help="Sora TTF, OTF or WOFF2 files")
    args = parser.parse_args()
    for path in args.fonts:
        check_file(path, args.reference)
    print(f"Passed Manchu coverage and shaping checks for {len(args.fonts)} fonts.")


if __name__ == "__main__":
    main()
