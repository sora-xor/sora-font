"""Check Devanagari coverage, shaping and weight in compiled Sora fonts."""

import argparse
from pathlib import Path
from unicodedata import category, normalize

import pathops
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.transformPen import TransformPen


# Devanagari, Devanagari Extended, Extended-A, Common Indic Number Forms
# and the 41 Vedic Extensions signs in this edition.
REQUIRED = (set(range(0x0900, 0x0980)) | set(range(0xA8E0, 0xA900))
            | set(range(0x11B00, 0x11B0A)) | set(range(0xA830, 0xA83A))
            | set(range(0x1CD0, 0x1CF7)) | {0x1CF8, 0x1CF9})
DIGITS = "०१२३४५६७८९"


def shape(font, text, language="hi", **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.direction, buf.script, buf.language = "ltr", "Deva", language
    # Let ZWNJ inhibit a conjunct, then compare the resulting visible glyphs.
    buf.flags = hb.BufferFlags.REMOVE_DEFAULT_IGNORABLES
    hb.shape(font, buf, features)
    run = [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
           for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    invalid = {0, font.get_nominal_glyph(0x25CC)}
    if not run or any(gid in invalid for gid, *_ in run) or sum(g[1] for g in run) <= 0:
        raise ValueError(f"Missing glyph or broken Devanagari syllable in {text!r} ({language})")
    return run


def check_marks(font):
    ka = font.get_nominal_glyph(ord("क"))
    # Short i is written before the consonant, long i after it.
    for text, index in (("कि", 1), ("की", 0)):
        run = shape(font, text)
        if len(run) != 2 or run[index][0] != ka or run[1 - index][1] <= 0:
            raise ValueError(f"Incorrect Devanagari vowel order or advance in {text!r}")

    # Reph and upper vowels can join the headline. The nasal dot and
    # explicit halant must leave a gap. Include GPOS and italic overhang.
    for text in ("र्क", "के", "कं", "कु", "कू", "कृ", "क्"):
        run = shape(font, text)
        if len(run) != 2 or run[0][0] != ka or run[1][1]:
            raise ValueError(f"Expected a base and a nonspacing mark in {text!r}")
        if run == shape(font, text, abvm=False, blwm=False, mark=False, mkmk=False):
            raise ValueError(f"Missing Devanagari mark positioning in {text!r}")
        (_, width, x, y), (gid, _, dx, dy) = run
        base, mark = font.get_glyph_extents(ka), font.get_glyph_extents(gid)
        if not mark or not mark.width or not mark.height:
            raise ValueError(f"Blank Devanagari mark in {text!r}")
        left, top = x + base.x_bearing, y + base.y_bearing
        center = width + dx + mark.x_bearing + mark.width / 2
        high, low = dy + mark.y_bearing, dy + mark.y_bearing + mark.height
        above = text in ("र्क", "के", "कं")
        middle = (high + low) / 2
        positioned = middle > top if above else middle < top + base.height
        if not left < center < left + base.width or not positioned:
            raise ValueError(f"Detached Devanagari mark in {text!r}")
        if (text == "कं" and low <= top) or (text == "क्" and high >= top + base.height):
            raise ValueError(f"Devanagari mark touches the base in {text!r}")


def check_strokes(font, *, desktop_forms=False):
    # In कमल only the headline connects the letters. Check that one
    # continuous outline spans all three bodies after shaping.
    ink = pathops.Path()
    x = 0
    for gid, width, dx, dy in shape(font, "कमल"):
        font.draw_glyph_with_pen(gid, TransformPen(ink.getPen(), (1, 0, 0, 1, x + dx, dy)))
        x += width
    ink.simplify()
    if not any(c.bounds[2] - c.bounds[0] >= x - 2 for c in ink.contours):
        raise ValueError("Broken Devanagari headline in कमल")

    # Compare the actual flat ends, below the flag on Sora's lowercase l.
    danda = pathops.Path()
    font.draw_glyph_with_pen(font.get_nominal_glyph(ord("।")), danda.getPen())
    latin = pathops.Path()
    font.draw_glyph_with_pen(font.get_nominal_glyph(ord("l")), latin.getPen())
    _, bottom, _, top = danda.bounds
    base = [x for x, y in danda.points if y == bottom]
    stem = [x for x, y in latin.points if y == latin.bounds[1]]
    if abs((max(base) - min(base)) - (max(stem) - min(stem))) > 2:
        raise ValueError("Devanagari danda stroke does not match Sora l")
    shift = min(x for x, y in danda.points if y == top) - min(base)
    if abs(shift - (top - bottom) * font.get_style_value(hb.StyleTag.SLANT_RATIO)) > 2:
        raise ValueError("Devanagari danda slant does not match the font")

    # Count the visible paths after uniting overlaps in variable drawings.
    # Sora's visarga includes the headline. ख and ॿ have one counter, छ
    # stays open, ख़ adds a separate nukta and १ has a closed upper loop.
    # The Latin dot replacement must also leave the Vedic rings intact.
    drawings = {"ः": 3, "ख": 2, "छ": 1, "ख़": 3, "ॿ": 2, "१": 2}
    if desktop_forms:
        # The desktop TTFs omit the visarga bar, open the top of १ and
        # close the eyes of the bowls. Each form has a single expected count.
        drawings = {"ः": 2, "ख": 3, "छ": 2, "ख़": 4, "ॿ": 3, "१": 1}
    drawings.update({"०": 2, "\u1cf8": 2, "\u1cf9": 4, "\ua8e0": 2})
    for char, count in drawings.items():
        outline = pathops.Path()
        font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)), outline.getPen())
        outline.simplify()
        if len(list(outline.contours)) != count:
            raise ValueError(f"Unexpected counter or detached mark in U+{ord(char):04X}")

    # Keep the bar below DDDA and the crescent above long candra e
    # separate, even at ExtraBold. Both were touching in heavier weights.
    for char in "ॾॕ":
        ink = pathops.Path()
        font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)), ink.getPen())
        ink.simplify()
        paths = sorted((c.bounds for c in ink.contours), key=lambda box: box[1])
        if len(paths) != 2 or paths[1][1] - paths[0][3] < 30:
            raise ValueError(f"Insufficient stroke clearance in U+{ord(char):04X}")
    for word in ("ॾ्", "ॾ़"):
        (base, _, _, _), (mark, _, _, dy) = shape(font, word)
        letter = font.get_glyph_extents(base)
        top = font.get_glyph_extents(mark).y_bearing + dy
        if letter.y_bearing + letter.height - top < 28:
            raise ValueError(f"Lower mark too close to DDDA in {word!r}")


def check_devanagari(font, *, desktop_forms=False):
    for table, required in (("GSUB", {"akhn", "half", "nukt", "rphf", "tnum"}),
                            ("GPOS", {"abvm", "blwm", "dist"})):
        scripts = font.face.get_table_script_tags(table)
        for tag in ("deva", "dev2"):
            if tag not in scripts:
                raise ValueError(f"Missing {tag} script in {table}")
            tags = font.face.get_language_feature_tags(table, scripts.index(tag))
            if missing := required.difference(tags):
                raise ValueError(f"Missing {tag} {table} features {missing}")
    for cp in sorted(REQUIRED):
        gid = font.get_nominal_glyph(cp)
        box = font.get_glyph_extents(gid) if gid else None
        if not box or not box.width or not box.height:
            raise ValueError(f"Missing or blank Devanagari U+{cp:04X}")
        advance = font.get_glyph_h_advance(gid)
        if (advance == 0) != (category(chr(cp)) == "Mn"):
            raise ValueError(f"Incorrect advance {advance} for Devanagari U+{cp:04X}")

    for language, text in (("hi", "नमस्ते दुनिया। हिन्दी में शिक्षा और विज्ञान"),
                           ("mr", "मराठी भाषा आणि शाळा"), ("ne", "नेपाली भाषा र झण्डा"),
                           ("sa", "अ॒ग्निमी॑ळे")):
        shape(font, text, language)
    for language, text in (("mr", "ल"), ("mr", "श"), ("ne", "झ"), ("ne", "५"), ("ne", "८")):
        if shape(font, text, language) == shape(font, text):
            raise ValueError(f"Missing localized form of {text!r} for {language}")
    # Localized language systems must still inherit basic shaping rules.
    for text in ("र्क", "क्ष", "ज्ञ", "क़", "किं"):
        default = shape(font, text)
        for language in ("mr", "ne", "sa"):
            if shape(font, text, language) != default:
                raise ValueError(f"Lost default shaping in {text!r} for {language}")

    visargas = set()
    for cp in range(0x1CE2, 0x1CE9):
        run = shape(font, "अः" + chr(cp), "sa")
        if len(run) != 2 or not run[1][1] or run[1][0] in visargas:
            raise ValueError(f"Missing Vedic visarga combination for U+{cp:04X}")
        visargas.add(run[1][0])

    # Check rakar, akhand conjuncts, a half form and explicit suppression.
    conjuncts = set()
    for text in ("क्र", "क्ष", "ज्ञ", "त्र"):
        run = shape(font, text)
        if len(run) != 1 or run[0][0] in conjuncts or run == shape(font, text[0]):
            raise ValueError(f"Missing Devanagari conjunct in {text!r}")
        conjuncts.add(run[0][0])
    if shape(font, "न्द") == shape(font, "न्\u200cद"):
        raise ValueError("Missing Devanagari half form in न्द")
    # Keep the rakar and nukta when Nepali half forms precede ya.
    ya = font.get_nominal_glyph(ord("य"))
    for half, other in (("छ़्र्", "छ़्"), ("झ्र्", "झ्र"), ("झ़्र्", "झ़्र")):
        run = shape(font, half + "य", "ne")
        if len(run) != 2 or run[1][0] != ya or run[0][0] == shape(font, other + "य", "ne")[0][0]:
            raise ValueError(f"Incorrect Devanagari half form in {half}य")
    # Other scripts also install these controls. HarfBuzz normally hides
    # them, so check the shared cmap and advances before testing each form.
    for cp in (0x200C, 0x200D):
        gid = font.get_nominal_glyph(cp)
        if not gid or font.get_glyph_h_advance(gid):
            raise ValueError(f"Expected a zero-width join control at U+{cp:04X}")
    if shape(font, "क्\u200cष") != shape(font, "क्") + shape(font, "ष"):
        raise ValueError("Devanagari ZWNJ failed to preserve the visible halant")
    half_ka = shape(font, "क्\u200dष")
    if len(half_ka) != 2 or half_ka[0][0] == font.get_nominal_glyph(ord("क")) or half_ka[1:] != shape(font, "ष"):
        raise ValueError("Devanagari ZWJ failed to select half ka before ssa")
    text = "र्\u200dय"
    eyelash = shape(font, text, "mr")
    if len(eyelash) != 2 or eyelash[0][1] <= 0 or eyelash[1][0] != font.get_nominal_glyph(ord("य")):
        raise ValueError("Missing Marathi eyelash ra after ZWJ")
    if eyelash[0][1] >= shape(font, text, "mr", dist=False)[0][1]:
        raise ValueError("Lost Devanagari pair spacing for eyelash ra before ya")
    for char in "क़ख़ग़ज़ड़ढ़फ़य़":
        decomposed = normalize("NFD", char)
        run = shape(font, char)
        if run != shape(font, decomposed) or run == shape(font, decomposed[0]):
            raise ValueError(f"Incorrect nukta form for {char!r}")
    check_marks(font)
    check_strokes(font, desktop_forms=desktop_forms)

    for language in ("hi", "ne"):
        plain = shape(font, DIGITS, language)
        tabular = shape(font, DIGITS, language, tnum=True)
        for digits in (plain, tabular):
            if len(digits) != 10 or len({g[0] for g in digits}) != 10 or any(g[1] <= 0 for g in digits):
                raise ValueError(f"Expected ten distinct Devanagari figures for {language}")
        if plain[1][1] >= plain[7][1]:
            raise ValueError(f"Lost proportional spacing of १ and ७ for {language}")
        if {g[1] for g in tabular} != {676} or shape(font, "₹", language, tnum=True)[0][1] != 676:
            raise ValueError(f"Tabular Devanagari figures do not match Latin advances for {language}")


def check_devanagari_variation(font):
    # Include substituted conjuncts and marks, not just encoded letters.
    probe = hb.Font(font.face)
    for text in ("क्ष", "क्र", "र्क", "कि", "कु", "कं", DIGITS):
        for gid, *_ in shape(font, text):
            area = 0
            for weight in (100, 400, 800):
                probe.set_variations({"wght": weight})
                pen = AreaPen()
                probe.draw_glyph_with_pen(gid, pen)
                if abs(pen.value) <= area:
                    raise ValueError(f"Expected heavier Devanagari ink in {text!r} at {weight}")
                area = abs(pen.value)


def check_file(path):
    from check import load_font

    font = load_font(path)
    for weight in range(100, 801, 10) if font.face.axis_infos else [None]:
        if weight:
            font.set_variations({"wght": weight})
        try:
            check_devanagari(font)
        except ValueError as exc:
            raise ValueError(f"{path} at {weight}: {exc}") from exc
    if font.face.axis_infos:
        check_devanagari_variation(font)


if __name__ == "__main__":
    from check import ROOT, files

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts", help="Sora font file or build directory")
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    paths = [args.fonts] if args.fonts.is_file() else [args.fonts / path for path, _, _ in files(args.variable_only)]
    for path in paths:
        check_file(path)
    print(f"Passed Devanagari coverage, shaping and weight checks in {len(paths)} files.")
