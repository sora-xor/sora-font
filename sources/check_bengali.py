"""Check Bengali coverage, shaping and interpolated outlines in Sora binaries."""

import argparse
from functools import cache
from io import BytesIO
from pathlib import Path
from unicodedata import category, normalize

import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib import TTFont
from fontTools.varLib.models import piecewiseLinearMap

from metadata import WEIGHTS

# The 96 assigned Bengali characters and the two shared danda signs.
REQUIRED = {cp for cp in range(0x0980, 0x0A00) if category(chr(cp)) != "Cn"} | {0x0964, 0x0965}
LAYOUT = {
    "GSUB": set("akhn blwf cjct half init nukt pstf rlig rphf tnum".split()),
    # The Indic web subset keeps mark-to-mark attachments under abvm/blwm.
    "GPOS": {"abvm", "blwm", "dist", "mark"},
}


def shape(font, text, *, script="Beng", language="bn", **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.direction, buf.script, buf.language = "ltr", script, language
    hb.shape(font, buf, features)
    run = [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
           for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    # The probes use hasanta only inside conjuncts where it must be consumed.
    invalid = {0, font.get_nominal_glyph(0x25CC), font.get_nominal_glyph(0x09CD)}
    if not run or any(gid in invalid for gid, *_ in run):
        raise ValueError(f"Missing glyph, dotted circle or unformed conjunct in {text!r}")
    return run


def check_marks(font):
    # Measure the positioned ink, allowing for the italic overhang. Some
    # lower vowel strokes join the base, while others sit entirely below it.
    for text in ("র্ক", "কঁ", "কু", "কূ", "কৃ"):
        run = shape(font, text)
        if len(run) != 2 or run[0][0] != font.get_nominal_glyph(ord("ক")) or run[1][1]:
            raise ValueError(f"Expected KA and one nonspacing mark in {text!r}: {run}")
        (base, width, x, y), (mark, _, dx, dy) = run
        body, ink = font.get_glyph_extents(base), font.get_glyph_extents(mark)
        if not ink or not ink.width or not ink.height or (dx, dy) == (0, 0):
            raise ValueError(f"Blank or unpositioned Bengali mark in {text!r}")
        center = width + dx + ink.x_bearing + ink.width / 2
        left, top = x + body.x_bearing, y + body.y_bearing
        high = dy + ink.y_bearing
        above = text in ("র্ক", "কঁ")
        placed = high + ink.height > top if above else high + ink.height < top + body.height
        if not left < center < left + body.width or not placed:
            raise ValueError(f"Misplaced Bengali mark in {text!r}: {run}")


def check_bengali(font):
    for table, required in LAYOUT.items():
        scripts = font.face.get_table_script_tags(table)
        for tag in ("beng", "bng2"):
            if tag not in scripts:
                raise ValueError(f"Missing {tag} script in {table}")
            idx = scripts.index(tag)
            missing = required.difference(font.face.get_language_feature_tags(table, idx))
            if missing:
                raise ValueError(f"Missing {tag} features in {table}: {sorted(missing)}")
            # Arabic shares init and rlig. Keep its language rules in script arab.
            languages = {lang.strip() for lang in font.face.get_script_language_tags(table, idx)}
            if languages & {"ARA", "URD"}:
                raise ValueError(f"Arabic or Urdu language rules attached to {tag} in {table}")
    for cp in sorted(REQUIRED):
        gid = font.get_nominal_glyph(cp)
        box = font.get_glyph_extents(gid) if gid else None
        if not box or not box.width or not box.height:
            raise ValueError(f"Missing or blank Bengali glyph U+{cp:04X}")
        if not category(chr(cp)).startswith("M") and font.get_glyph_h_advance(gid) <= 0:
            raise ValueError(f"Missing Bengali advance for U+{cp:04X}")

    for text in ("বাংলা", "চাঁদ", "সূর্য", "শক্তি", "প্রজ্ঞা", "ক্ষ্ম", "শ্রেণি", "ব্যঞ্জনবর্ণ।"):
        shape(font, text)
    for text in ("ক্ষ", "জ্ঞ", "ত্র", "ক্র", "ক্য", "ঙ্ক", "স্ত্র"):
        nominal = {font.get_nominal_glyph(ord(c)) for c in text}
        if not any(gid not in nominal for gid, *_ in shape(font, text, liga=False)):
            raise ValueError(f"Missing Bengali conjunct form in {text!r}")

    # I and E precede KA. O and AU add a second part on its right.
    ka = font.get_nominal_glyph(ord("ক"))
    for text, count in (("কি", 2), ("কে", 2), ("কো", 3), ("কৌ", 3)):
        run = shape(font, text)
        if len(run) != count or run[1][0] != ka or any(width <= 0 for _, width, *_ in run):
            raise ValueError(f"Wrong Bengali vowel order or advance in {text!r}: {run}")
    for text in ("কো", "কৌ", "ড়", "ঢ়", "য়"):
        if shape(font, text) != shape(font, normalize("NFD", text)):
            raise ValueError(f"Different shaping for decomposed {text!r}")
    check_marks(font)

    for tabular in (False, True):
        figures = shape(font, "০১২৩৪৫৬৭৮৯৳", tnum=tabular)
        if len(figures) != 11 or len({gid for gid, *_ in figures}) != 11:
            raise ValueError(f"Expected ten distinct Bengali figures and taka with tnum={tabular}")
        if tabular and {w for _, w, *_ in figures} != {676}:
            raise ValueError("Bengali tabular digits and taka must match Sora’s 676-unit Latin figures")


def check_bengali_variation(font):
    # Include substituted conjuncts and positioned marks, not only cmap entries.
    probe = hb.Font(font.face)
    for text in ("ক", "০", "ক্ষ", "র্ক", "কু"):
        for gid, *_ in shape(font, text):
            area = 0
            for weight in (100, 400, 800):
                probe.set_variations({"wght": weight})
                pen = AreaPen()
                probe.draw_glyph_with_pen(gid, pen)
                if abs(pen.value) <= area:
                    raise ValueError(f"Expected heavier Bengali ink in {text!r} at {weight}")
                area = abs(pen.value)


def glyph_ink(font, gid):
    import pathops

    path = pathops.Path()
    font.draw_glyph_with_pen(gid, path.getPen())
    path.simplify()
    return path


def check_paired_weight(font):
    """Measure the built-in pairing at one setting shared by both scripts."""
    import pathops

    weight = font.get_style_value(hb.StyleTag.WEIGHT)
    # Original 1000-UPM outlines sampled at Latin 100/400/800 and Bengali
    # 100/360/800. Interpolate between those three fitted masters.
    band = pathops.Path()
    band.moveTo(-100, 180)
    band.lineTo(1100, 180)
    band.lineTo(1100, 230)
    band.lineTo(-100, 230)
    band.close()
    for char, count, target in (
        ("H", 2, piecewiseLinearMap(weight, {100: 32, 400: 98, 800: 186})),
        ("া", 1, piecewiseLinearMap(weight, {100: 32, 400: 88.3, 800: 171})),
    ):
        gid = font.get_nominal_glyph(ord(char))
        if not gid:
            raise ValueError(f"Missing {char} for the paired weight check")
        section = pathops.op(glyph_ink(font, gid), band, pathops.PathOp.INTERSECTION)
        stem = abs(section.area) / (50 * count)
        if abs(stem - target) > 1.5:
            raise ValueError(f"At weight {weight:g}, {char} stem is {stem:.1f}, expected {target:.1f}")

    # Check a substituted conjunct as well. Its filled area varies slightly
    # nonlinearly, even when every control point interpolates linearly.
    area = sum(abs(glyph_ink(font, gid).area) for gid, *_ in shape(font, "ক্ষ"))
    expected = piecewiseLinearMap(weight, {100: 106500, 400: 253700, 800: 413200})
    if abs(area - expected) > 4000:
        raise ValueError(f"At weight {weight:g}, ক্ষ ink area is {area:.0f}, expected about {expected:.0f}")

    # The short headline after the half form of ঙ has a negative advance.
    # Its class-pair adjustment must follow the same master as the drawing.
    headline = [advance for _, advance, _, _ in shape(font, "কাঙ্ক্ষিত") if advance < 0]
    target = piecewiseLinearMap(weight, {100: -24, 400: -31, 800: -10})
    if len(headline) != 1 or abs(headline[0] - target) > 1:
        raise ValueError(f"At weight {weight:g}, expected a headline advance near {target:g} in কাঙ্ক্ষিত")


def check_sentences(font):
    """Test the actual outlines at word boundaries, including attached marks."""
    import pathops

    @cache
    def ink(gid):
        return glyph_ink(font, gid)

    spaces = {font.get_nominal_glyph(cp) for cp in (32, 160)}
    punctuation = {font.get_nominal_glyph(ord(c)) for c in '‘’“”?!()[]{}।,;:—/'}

    def check_boundaries(text, run):
        x = 0
        recent = []
        for gid, advance, dx, dy in run:
            if gid in spaces:
                if not 278 <= advance <= 302:
                    raise ValueError(f"Unexpected Bengali space of {advance} units in {text!r}")
                recent.clear()
            else:
                # Check the nominal gap and a 20-unit margin. Counting only
                # bounding boxes would reject clear but overhanging vowels.
                for prev, px, py in recent[-4:]:
                    if (gid in punctuation) == (prev in punctuation):
                        continue
                    left, right = ink(prev), ink(gid)
                    if left.bounds[2] + px + 20 <= right.bounds[0] + x + dx:
                        continue
                    for shift in (0, 20):
                        other = right.transform(translateX=x + dx - px - shift, translateY=dy - py)
                        overlap = pathops.op(left, other, pathops.PathOp.INTERSECTION)
                        if abs(overlap.area) > 0.01:
                            raise ValueError(f"Crowded punctuation in {text!r} at glyphs {prev}, {gid}")
                recent.append((gid, x + dx, dy))
            x += advance

    for text in (
        'শিক্ষক জিজ্ঞেস করলেন, “প্রকৃতি আমাদের কী শেখায়?”',
        'আজকের খাবারের তালিকা (মেনু) দেখে সে বলল, “শুধু আলু, আর কিছু নেই?”',
        'ভোরের আলোয় (সূর্য) আর সন্ধ্যার আকাশে (চাঁদ) দেখা যায়।',
        'তুমি কি সভায় (বৈঠক) আসবে? আমি\u00a0যাব!',
        'মূল্যবৃদ্ধি, বৃষ্টি আর যানজট—সব মিলিয়ে দিনটা কঠিন ছিল।',
    ):
        check_boundaries(text, shape(font, text))

    # In mixed text such as Ready/তৈরি the slash can end the English run.
    # Shape it separately so Bengali pair positioning cannot cross the boundary.
    slash = shape(font, "/", script="Latn", language="en")
    for word in ("তৈরি", "দৈনিক", "বৈঠক"):
        check_boundaries("/" + word, slash + shape(font, word))

    # In English text, the Latin run can own both brackets in See (মেনু).
    # Check the real outline gap with and without that run boundary. Only
    # the final pen advance may differ, never the position of the vowel.
    multilingual = font.get_nominal_glyph(0x12000) is not None
    if multilingual:
        for word in ("মেনু", "জাদু", "বাবু", "লেবু", "শুধু", "আলু"):
            terminal = shape(font, word)
            gid, advance, dx, dy = terminal[-1]
            if font.get_glyph_h_advance(gid) or advance <= 0:
                raise ValueError(f"Expected an end bearing on the attached vowel of {word!r}")
            for left, right in ("()", "[]", "{}"):
                text = left + word + right
                start = shape(font, left, script="Latn", language="en")
                end = shape(font, right, script="Latn", language="en")
                check_boundaries(text, start + terminal + end)
                check_boundaries(text, shape(font, text))
            # The internal vowel and the attached mark before punctuation
            # must keep the same origin without extra tracking.
            for suffix in ("ক", "?", " "):
                run = shape(font, word + suffix)
                expected = terminal[:-1] + [(gid, 0, dx, dy)]
                if run[:len(terminal)] != expected:
                    raise ValueError(f"Unexpected internal vowel position in {word + suffix!r}")

    # A base adjustment through nukta can displace the dot in Core Text.
    # আলু in the main family is covered above, including the end bearing.
    for word in ("শেখায়", "সূর্য", "আলু"):
        if multilingual and word == "আলু":
            continue
        if shape(font, word + "?")[:-1] != shape(font, word):
            raise ValueError(f"Question mark changed an attached Bengali mark in {word!r}")
    buf = hb.Buffer()
    buf.add_str("One word, two words?")
    buf.guess_segment_properties()
    hb.shape(font, buf)
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if info.codepoint in spaces and pos.x_advance != font.get_glyph_h_advance(info.codepoint):
            raise ValueError("Bengali word spacing changed an English space")


def check_file(path, *, sentences=False, paired_weight=False):
    if path.suffix == ".woff2":
        data = BytesIO()
        with TTFont(path, recalcTimestamp=False) as source:
            source.flavor = None
            source.save(data)
        font = hb.Font(hb.Face(data.getvalue()))
    else:
        font = hb.Font(hb.Face(path.read_bytes()))
    for weight in [*WEIGHTS, 375, 625] if font.face.axis_infos else [None]:
        if weight:
            font.set_variations({"wght": weight})
        try:
            check_bengali(font)
            if paired_weight:
                check_paired_weight(font)
            if sentences:
                check_sentences(font)
        except ValueError as exc:
            raise ValueError(f"{path} (wght={weight}): {exc}") from exc
    if font.face.axis_infos:
        check_bengali_variation(font)


if __name__ == "__main__":
    from check import ROOT, files

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts", help="font file or build directory")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--sentences", action="store_true",
                        help="also check word spaces and punctuation in Bengali and mixed-script runs")
    parser.add_argument("--paired-weight", action="store_true",
                        help="verify the built-in English and Bengali weight pairing from the outlines")
    args = parser.parse_args()
    paths = [args.fonts]
    if args.fonts.is_dir():
        paths = [args.fonts / rel for rel, _, _ in files(args.variable_only)]
    for path in paths:
        check_file(path, sentences=args.sentences, paired_weight=args.paired_weight)
    print(f"Passed Bengali coverage, shaping and weight checks for {len(paths)} files.")
