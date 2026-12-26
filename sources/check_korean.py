"""Check modern and historical Hangul shaping, Hanja and weights in Sora KR."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import name, normalize

import ots
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from build_korean import KR_VERSION
from check import check_currency
from extensions.korean_symbols import MARKS, RANGES
from metadata import VENDOR_ID, WEIGHTS, style


def block(first, last):
    return "".join(map(chr, range(first, last + 1)))


SYLLABLES = block(0xAC00, 0xD7A3)
LEADING = block(0x1100, 0x115F) + block(0xA960, 0xA97C)
VOWELS = block(0x1160, 0x11A7) + block(0xD7B0, 0xD7C6)
TRAILING = block(0x11A8, 0x11FF) + block(0xD7CB, 0xD7FB)
JAMO = LEADING + VOWELS + TRAILING + block(0x3131, 0x318E)
FILLERS = "\u115f\u1160\u3164"
TONES = "\u302e\u302f"
HALFWIDTH = "".join(c for c in block(0xFFA0, 0xFFDC) if name(c, ""))
RADICALS = "".join(c for c in block(0x2E80, 0x2FDF) if name(c, ""))
SYMBOLS = MARKS + "".join(block(first, last) for first, last in RANGES)
# Decode the 52 Hanja rows of KS X 1001. Don't normalize the compatibility
# characters here, since a shaper can silently replace them with unified forms.
HANJA = "".join(bytes((row, col)).decode("euc_kr")
                for row in range(0xCA, 0xFE) for col in range(0xA1, 0xFF))


def layout(font, text, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = "ko"
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    return zip(buf.glyph_infos, buf.glyph_positions, strict=True)


def shape(font, text, **features):
    return [(i.codepoint, p.x_advance) for i, p in layout(font, text, **features)]


def check_metadata(font, italic):
    face = font.face
    if face.get_name(1) != "Sora KR" or face.get_name(2) != style(400, italic):
        raise ValueError("Unexpected Sora KR family or style")
    axes = [(a.tag, a.min_value, a.default_value, a.max_value) for a in face.axis_infos]
    if face.upem != 1000 or axes != [("wght", 100, 400, 800)]:
        raise ValueError(f"Unexpected em or axes: {face.upem}, {axes}")
    instances = [(i.design_coords, face.get_name(i.subfamily_name_id)) for i in face.named_instances]
    if instances != [([w], style(w, italic)) for w in WEIGHTS]:
        raise ValueError(f"Unexpected named instances: {instances}")
    if font.get_font_extents("ltr") != (970, -290, 0):
        raise ValueError("Line metrics differ from Sora")


def check_tables(path, italic):
    with TTFont(path, lazy=True) as ttf:
        names = ttf["name"].getDebugName
        ps = "SoraKR-" + style(400, italic)
        if (names(3), names(5), names(6)) != (f"{KR_VERSION};{VENDOR_ID};{ps}", "Version " + KR_VERSION, ps):
            raise ValueError("Unexpected Korean version, unique identifier or PostScript name")
        if abs(ttf["head"].fontRevision - float(KR_VERSION)) > .00001:
            raise ValueError("Incorrect font revision")
        if "Adobe" not in names(0) or "SIL Open Font License" not in names(13):
            raise ValueError("Missing Korean source credit or license")
        if ttf["head"].macStyle != 2 * int(italic) or ttf["post"].italicAngle != (-9 if italic else 0):
            raise ValueError("Incorrect italic metadata")
        os2 = ttf["OS/2"]
        if os2.fsType or os2.fsSelection != (0x81 if italic else 0xC0):
            raise ValueError("Incorrect embedding or style selection flags")
        if os2.xAvgCharWidth != os2.recalcAvgCharWidth(ttf):
            raise ValueError("Stale average advance width")
        if not {19, 21}.issubset(os2.getCodePageRanges()):
            raise ValueError("Missing Korean code page flags")
        stat = ttf["STAT"].table
        values = stat.AxisValueArray.AxisValue
        if ([a.AxisTag for a in stat.DesignAxisRecord.Axis] != ["wght", "ital"]
                or [v.Value for v in values if v.AxisIndex == 0] != list(WEIGHTS)
                or [v.Value for v in values if v.AxisIndex == 1] != [int(italic)]):
            raise ValueError("Unexpected STAT axes or instances")
        check_halfwidth_bounds(ttf)
        check_jamo_names(ttf)


def check_halfwidth_bounds(ttf):
    # A fractional component transform can draw past the integer bounds
    # recorded in glyf. The visible half-width letters have their own points.
    cmap = ttf.getBestCmap()
    for char in HALFWIDTH:
        if char == "\uFFA0":
            continue
        glyph_name = cmap[ord(char)]
        glyph = ttf["glyf"][glyph_name]
        if glyph.numberOfContours <= 0:
            raise ValueError(f"Expected a simple half-width outline for {glyph_name}")
        bounds = glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax
        if bounds != glyph.coordinates.calcBounds() or ttf["hmtx"][glyph_name] != (500, glyph.xMin):
            raise ValueError(f"Incorrect half-width bounds or metrics for {glyph_name}")


def check_jamo_names(ttf):
    # Recover the original Unicode scalar from each positional form as a
    # PDF exporter would. Cross-check it against the actual substitution.
    cmap = ttf.getBestCmap()
    letters = {cmap[ord(c)]: ord(c) for c in LEADING + VOWELS + TRAILING}
    forms = set()
    for lookup in ttf["GSUB"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            table = getattr(sub, "ExtSubTable", sub)
            for src, dest in getattr(table, "mapping", {}).items():
                if src in letters:
                    expected = f"uni{letters[src]:04X}.kr{ttf.getGlyphID(dest)}"
                    if dest != expected:
                        raise ValueError(f"Expected historical jamo name {expected}, found {dest}")
                    forms.add(dest)
    if len(forms) != 1481:
        raise ValueError(f"Expected 1,481 positional jamo, found {len(forms):,}")


def check_symbols(font):
    for char in SYMBOLS + HALFWIDTH:
        gid = font.get_nominal_glyph(ord(char))
        expected = 500 if char in HALFWIDTH else 1000
        if not gid or font.get_glyph_h_advance(gid) != expected:
            raise ValueError(f"Missing or incorrect advance for {char} U+{ord(char):04X}")
        box = font.get_glyph_extents(gid)
        ink = box and box.width > 0 and box.height < 0
        if bool(ink) != (char != "\uFFA0"):
            raise ValueError(f"Unexpected ink for {char} U+{ord(char):04X}")
    if sum(width for _, width in shape(font, "ﾾￂﾤ")) != 1500:
        raise ValueError("Half-width jamo should stay separate")


def check_composition(font, glyphs):
    # Shape in two runs so every possible onset, vowel and coda combination
    # must resolve to the same glyph and advance in either normalization.
    for form in ("NFC", "NFD"):
        run = shape(font, normalize(form, SYLLABLES))
        if len(run) != len(SYLLABLES):
            raise ValueError(f"{form} produced {len(run)} glyphs for {len(SYLLABLES)} syllables")
        for char, result in zip(SYLLABLES, run):
            if result != (glyphs[char], 1000):
                raise ValueError(f"Unexpected {form} glyph or width for {char}: {result}")


def check_block(font, text):
    # A zero-width vowel or final must also draw over the initial. Checking
    # advances alone would miss a detached glyph in the next character cell.
    ids = []
    x = 0
    for info, pos in layout(font, text):
        gid = info.codepoint
        if not gid:
            raise ValueError(f"Missing glyph in {text!r}")
        box = font.get_glyph_extents(gid)
        if box and box.width:
            left = x + pos.x_offset + box.x_bearing
            if left < -100 or left + box.width > 1100:
                raise ValueError(f"Misplaced jamo in {text!r}")
            if box.y_bearing > 970 or box.y_bearing + box.height < -290:
                raise ValueError(f"Jamo exceeds Sora line metrics in {text!r}")
        x += pos.x_advance
        ids.append(gid)
    if x != 1000:
        raise ValueError(f"Expected one Old Hangul block for {text!r}, got advance {x}")
    return ids


def check_old_hangul(font, glyphs):
    # Exercise each positional jamo at the current weight. Sample vertical,
    # horizontal, compound and historical vowels with and without a final.
    for vowel in "ᅡᅩᅪᆡᆞힰ":
        for lead in LEADING:
            check_block(font, lead + vowel)
            check_block(font, lead + vowel + "ᇹ")
        for tail in TRAILING:
            check_block(font, "ᅙ" + vowel + tail)
    for vowel in VOWELS:
        check_block(font, "ᅀ" + vowel)
        check_block(font, "ᅀ" + vowel + "ᆫ")
    # A precomposed modern LV followed by an archaic final must decompose
    # and rejoin, rather than leaving the final as a separate letter.
    if shape(font, "가ퟋ") != shape(font, "가ퟋ"):
        raise ValueError("Mixed modern and historical syllable shaped differently after NFD")
    if shape(font, "ᄒᆞᆫᆫ") != shape(font, "ᄒᆞᇿ"):
        raise ValueError("Two trailing nieuns did not combine into ssangnieun")
    if shape(font, "ㅎㆍㄴ") != [(glyphs[ch], 1000) for ch in "ㅎㆍㄴ"]:
        raise ValueError("Compatibility jamo should stay separate")


def check_tones(font, glyphs):
    # The mark stays last in the glyph stream for text extraction, while
    # its ink is centered in the quarter-em space to the left of the block.
    for block_text in ("한", "ᄒᆞ", "ᄆᆞᆯ"):
        ids = check_block(font, block_text)
        if len(ids) != len(block_text):
            raise ValueError(f"Unexpected number of parts in {block_text!r}")
        for mark in TONES:
            text = block_text + mark
            run = list(layout(font, text))
            if [i.codepoint for i, _ in run] != ids + [glyphs[mark]]:
                raise ValueError(f"Incorrect tone mark order in {text!r}")
            if font.get_glyph_h_advance(glyphs[mark]) != 0:
                raise ValueError(f"Expected zero nominal advance for {mark!r}")
            first, *rest = [p for _, p in run]
            if ((first.x_offset, first.x_advance) != (250, 1250)
                    or any(p.x_advance for p in rest) or any(p.x_offset for p in rest[:-1])):
                raise ValueError(f"Incorrect block placement or advance in {text!r}")
            box = font.get_glyph_extents(glyphs[mark])
            origin = first.x_advance + rest[-1].x_offset
            if not box or abs(origin + box.x_bearing + box.width / 2 - 125) > 1:
                raise ValueError(f"Misplaced tone mark ink in {text!r}")


def check_hanja(font):
    ideographs = {cp for cp in font.face.unicodes
                  if name(chr(cp), "").startswith(("CJK UNIFIED IDEOGRAPH-", "CJK COMPATIBILITY IDEOGRAPH-"))}
    if len(ideographs) != 30289 or not ideographs.issuperset(map(ord, HANJA)):
        raise ValueError(f"Incomplete Korean ideograph coverage ({len(ideographs):,} entries)")
    # A PDF reader may otherwise extract ⺠, ⼤ or ⾳ in place of 民, 大 or 音.
    seen = {}
    for cp in ideographs.union(map(ord, RADICALS)):
        gid = font.get_nominal_glyph(cp)
        if not gid:
            raise ValueError(f"Missing Hanja or radical U+{cp:04X}")
        if gid in seen:
            raise ValueError(f"Shared Hanja or radical glyph for {chr(seen[gid])} and {chr(cp)}")
        seen[gid] = cp
    # Default sequences explicitly select the normal glyph. Other sequences
    # specify a different form, as in the Korean variants of 城 and 龜.
    variants = {(cp, vs): font.get_variation_glyph(cp, vs)
                for vs in font.face.variation_selectors
                for cp in font.face.variation_unicodes(vs) if cp in ideographs}
    alternates = sum(gid != font.get_nominal_glyph(cp) for (cp, _), gid in variants.items())
    if len(variants) != 306 or alternates != 20 or not all(variants.values()):
        raise ValueError(f"Unexpected Hanja variation sequences ({len(variants)}, {alternates} alternate forms)")
    return "".join(map(chr, sorted(ideographs)))


def check_drawings(font, glyphs):
    # Unique glyph IDs alone cannot detect two blocks assembled from
    # identical components. Only retain fingerprints of the outlines.
    def outline(char):
        pen = RecordingPen()
        font.draw_glyph_with_pen(glyphs[char], pen)
        return tuple(pen.value)

    seen = {}
    for char in SYLLABLES:
        drawing = outline(char)
        key = hash(drawing)
        if key in seen and drawing == outline(seen[key]):
            raise ValueError(f"Duplicate Hangul outlines for {seen[key]} and {char}")
        seen[key] = char


def check_font(path):
    italic = "-Italic" in path.stem
    check_tables(path, italic)
    # Check the sanitized sfnt for both the desktop and compressed web files.
    with TemporaryDirectory() as temp:
        sfnt = Path(temp) / "sanitized.ttf"
        result = ots.sanitize(str(path), str(sfnt), capture_output=True)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors="replace"))
        font = hb.Font(hb.Face(sfnt.read_bytes()))

    check_metadata(font, italic)
    hanja = check_hanja(font)
    glyphs = {char: font.get_nominal_glyph(ord(char)) for char in SYLLABLES + JAMO + TONES + hanja}
    for char, gid in glyphs.items():
        if not gid:
            raise ValueError(f"Missing U+{ord(char):04X} {char}")
    check_composition(font, glyphs)
    check_drawings(font, glyphs)
    areas = {}
    for weight in (100, 400, 625, 800):
        font.set_variations({"wght": weight})
        check_old_hangul(font, glyphs)
        check_tones(font, glyphs)
        check_symbols(font)
        check_currency(font)
        for char, gid in glyphs.items():
            box = font.get_glyph_extents(gid)
            if char in FILLERS:
                if box and (box.width or box.height):
                    raise ValueError(f"Expected a blank Hangul filler U+{ord(char):04X}")
                continue
            if not box or box.width <= 0 or box.height >= 0:
                raise ValueError(f"Empty outline for {char} at {weight}")
            if box.y_bearing > 970 or box.y_bearing + box.height < -290:
                raise ValueError(f"{char} exceeds Sora line metrics at {weight}")
            if char not in TONES and font.get_glyph_h_advance(gid) != 1000:
                raise ValueError(f"Expected a full-em advance for {char} at {weight}")

        # Check actual ink, including the contextual forms reached only by
        # shaping. A block may be a ligature or a group of overlaid glyphs.
        samples = {c: [glyphs[c]] for c in JAMO + TONES + "가고과귀글한쌍뿔값읽꽃괜찮흙힣韓國漢字訓民正音金"
                   if c not in FILLERS}
        for text in ("ᄒᆞᆫ", "ᄊᆞ", "ᅀᅡ", "ᅌᅵᇫ", "ᅙᆞᇹ", "ꥠힰퟋ", "가ퟋ"):
            samples[text] = check_block(font, text)
        for char, ids in samples.items():
            pen = AreaPen()
            for gid in ids:
                font.draw_glyph_with_pen(gid, pen)
            if abs(pen.value) <= areas.get(char, 0):
                raise ValueError(f"Expected heavier {char} at {weight}")
            areas[char] = abs(pen.value)
        mixed = shape(font, "한글 Sora · Київ ₩12,345")
        if not all(gid and advance > 0 for gid, advance in mixed):
            raise ValueError(f"Missing mixed-script glyph at {weight}")
        titles = shape(font, "〈〉《》「」『』")
        if len(titles) != 8 or any(not gid or advance != 500 for gid, advance in titles):
            raise ValueError(f"Expected half-em Korean title brackets at {weight}")
        if {advance for _, advance in shape(font, "₩0123456789", tnum=True)} != {676}:
            raise ValueError(f"Unequal tabular won and digit widths at {weight}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, nargs="+")
    args = parser.parse_args()
    for path in args.fonts:
        try:
            check_font(path)
        except Exception as error:
            raise RuntimeError(f"{path}: {error}") from error
        print(f"Passed {path.name} ({len(SYLLABLES):,} syllables, {len(JAMO)} jamo, "
              f"30,289 Hanja including {len(HANJA):,} KS entries, Old Hangul, tone marks and weights)")


if __name__ == "__main__":
    main()
