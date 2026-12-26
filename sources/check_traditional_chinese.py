"""Check Traditional Chinese coverage and shaping in Sora TC and Sora TC Ext."""

import argparse
import unicodedata
from io import BytesIO, TextIOWrapper
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import ots
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from check import check_shaping, require, shape as shape_latin
from extensions import tc_metadata, tc_spacing
from extensions.tc_metadata import VERSION
from metadata import VENDOR_ID, WEIGHTS, style


# Code points in the Hong Kong Digital Policy Office's 5,033-entry data set
# outside the three Python codec maps, including the two 2021 additions.
# https://www.digitalpolicy.gov.hk/open_data/ccli/HKSCS2016.json
HK_EXTRA = (
    "㓦㗩㡵㫵㻬䂴䄱䆁䌊䓡䚮䤯䤰兑剏吿呌垳堘墖媪岃悦愠拁捝敚晠枂棁権氲涚灮煴珄瑌瓆"
    "秐税稬稲穲竼箮篅緼脱腽蒄蔄藴蘓蜕袝説讏輼遆醖鈘鋭鐯閲靊鱇龖龗鿇鿈鿉鿊鿋鿐"
    "𠪊𡵓𢒼𢓁𢓉𢓌𣇪𣉞𣖻𣚎𣚞𤅡𥣞𥶙𥶹𦀡𦺈𧃰𧭥𨤍𪏭𪷿𫬷𭉝"
)
# The only character in Taiwan's 4,808 common characters outside those maps.
# https://language.moe.gov.tw/material/info?m=9fe3ff5a-5a8c-4817-9e60-6337dd55a509
MOE_EXTRA = "彞"
BOPOMOFO = set(range(0x3105, 0x3130)) | set(range(0x31A0, 0x31C0))
TONES = "ˇˉˊˋ˙˪˫"
MAIN, EXT = "Sora TC", "Sora TC Ext"
COUNTS = {MAIN: 34859, EXT: 31046}
# Python 3.12's Unicode database predates some of these characters. These
# intervals cover the unified and compatibility ideographs in Unicode 18.
HAN_RANGES = (
    (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFA6D), (0xFA70, 0xFAD9),
    (0x20000, 0x2A6DF), (0x2A700, 0x2B81E), (0x2B820, 0x2CEAD),
    (0x2CEB0, 0x2EBE0), (0x2EBF0, 0x2EE5D), (0x2F800, 0x2FA1D),
    (0x30000, 0x3134A), (0x31350, 0x33479),
)


def traditional_repertoire():
    """Use the double-byte maps, including decomposed vowel/tone sequences."""
    codes = set()
    for codec, count in (("big5", 13706), ("cp950", 13742), ("big5hkscs", 18388)):
        chars = set()
        for lead, trail in product(range(0x81, 0xFF), range(0x40, 0xFF)):
            try:
                text = bytes((lead, trail)).decode(codec)
            except UnicodeDecodeError:
                continue
            chars.update(map(ord, text))
        if len(chars) != count:
            raise ValueError(f"Unexpected {codec} repertoire of {len(chars)} code points")
        codes.update(chars)
    codes.update(map(ord, HK_EXTRA + MOE_EXTRA))
    if len(codes) != 18500:
        raise ValueError(f"Unexpected combined repertoire of {len(codes)} code points")
    return codes


def check_unihan(path, families):
    """Cross-check the actual cmaps against an independent local Unicode 18 archive."""
    if not {MAIN, EXT} <= families.keys():
        raise ValueError("--unihan requires both Sora TC and Sora TC Ext")
    main, ext = families[MAIN], families[EXT]
    expected = {"kIRG_TSource": 60270, "kIRG_HSource": 17669, "kIRG_MSource": 348,
                "kTaiwanTelegraph": 9024, "kTraditionalVariant": 7291}
    sets = {key: set() for key in expected}
    lower_planes = set()
    with ZipFile(path) as archive:
        for table in ("IRGSources", "OtherMappings", "Variants"):
            with TextIOWrapper(archive.open(f"Unihan_{table}.txt"), encoding="utf-8") as data:
                for row in data:
                    if not row.startswith("U+"):
                        continue
                    code, key, value = row.split("\t")
                    if key not in sets:
                        continue
                    if key == "kTraditionalVariant":
                        sets[key].update(int(v[2:], 16) for v in value.split())
                    else:
                        cp = int(code[2:], 16)
                        sets[key].add(cp)
                        if key == "kIRG_TSource" and value.startswith(("T1-", "T2-", "T3-", "T4-")):
                            lower_planes.add(cp)
    for key, count in expected.items():
        if len(sets[key]) != count:
            raise ValueError(f"Expected Unicode 18.0.0 with {count:,} {key} code points")
    taiwan = sets.pop("kIRG_TSource")
    sets["kIRG_TSource T1–T4"] = lower_planes
    for key, codes in sets.items():
        if missing := codes - main:
            raise ValueError(f"Sora TC is missing {key} U+{min(missing):04X}")
    if missing := taiwan - main - ext:
        raise ValueError(f"Both fonts are missing kIRG_TSource U+{min(missing):04X}")
    if ext != taiwan - main:
        raise ValueError("Sora TC Ext must contain exactly the remaining Taiwan ideographs")
    print(f"Verified Unicode 18.0.0 including {len(taiwan):,} Taiwan source characters across both families")


def check_outlines(font, family, required):
    han = {cp for cp in font.face.unicodes if any(a <= cp <= b for a, b in HAN_RANGES)}
    if len(han) != COUNTS[family]:
        raise ValueError(f"Expected {COUNTS[family]:,} Han characters, got {len(han):,}")
    # A shared GID can make PDF copy/paste turn 山 into the radical ⼭.
    ideographs = han | {cp for cp in font.face.unicodes if 0x2E80 <= cp < 0x3000}
    require(len({font.get_nominal_glyph(cp) for cp in ideographs}) == len(ideographs),
            "Ambiguous Han or radical glyph IDs for PDF extraction")
    full = han.copy()
    codes = set(range(33, 127))
    if family == MAIN:
        # The unified block and Extension A must be contiguous. Bopomofo final
        # letters have narrower advances than the other phonetic letters.
        full.update(range(0x3400, 0x4DC0), range(0x4E00, 0xA000), range(0xFF01, 0xFF5F))
        full.update(map(ord, "　、。〇〈〉《》「」『』【】〔〕"))
        full.update(BOPOMOFO - set(map(ord, "ㆴㆵㆶㆷㆻ")))
        codes.update(required, BOPOMOFO, map(ord, TONES))
        for cp in font.face.unicodes:
            partner = chr(cp).swapcase()
            if len(partner) == 1 and partner != chr(cp):
                codes.add(ord(partner))
    elif min(han) < 0x20000:
        raise ValueError("Expected only supplementary-plane ideographs in Sora TC Ext")
    for cp in sorted(codes | full):
        gid = font.get_nominal_glyph(cp)
        if not gid:
            raise ValueError(f"Missing U+{cp:04X} {chr(cp)}")
        width = font.get_glyph_h_advance(gid)
        if cp in full:
            valid = width == 1000
        elif unicodedata.combining(chr(cp)):
            valid = width == 0
        else:
            valid = width > 0
        if not valid:
            raise ValueError(f"Unexpected advance {width} for U+{cp:04X} {chr(cp)}")
        box = font.get_glyph_extents(gid)
        if cp != 0x3000 and (not box or not box.width or not box.height):
            raise ValueError(f"Blank outline for U+{cp:04X} {chr(cp)}")
    return han


def shape(font, text, *, language="zh-Hant", vertical=False, **features):
    """Shape a run of em-width glyphs and check each horizontal or vertical step."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = language
    if vertical:
        buf.direction = "ttb"
    hb.shape(font, buf, features)
    ids = [info.codepoint for info in buf.glyph_infos]
    steps = [(pos.x_advance, pos.y_advance) for pos in buf.glyph_positions]
    if not ids or 0 in ids or set(steps) != ({(0, -1000)} if vertical else {(1000, 0)}):
        raise ValueError(f"Unexpected shaping for {text!r} ({language}): {ids}, {steps}")
    return ids


def check_variants(font):
    # Quote marks have proportional/full-width variants. Other punctuation
    # has corner-justified or centered variants.
    for char in "‘’“”、。！，．：；？":
        variants = [font.get_variation_glyph(ord(char), v) for v in (0xFE00, 0xFE01)]
        if not all(variants) or variants[0] == variants[1]:
            raise ValueError(f"Missing or indistinguishable variants for {char}")
    for char in "兀嗀":
        if not font.get_variation_glyph(ord(char), 0xFE00):
            raise ValueError(f"Missing variation sequence for {char}")
    for char in "、。，":
        gid = font.get_nominal_glyph(ord(char))
        box = font.get_glyph_extents(gid)
        if (gid != font.get_variation_glyph(ord(char), 0xFE01)
                or abs(box.x_bearing + box.width / 2 - 500) > 100
                or abs(box.y_bearing + box.height / 2 - 365) > 100):
            raise ValueError(f"Expected centered Traditional Chinese punctuation for {char}")


def check_layout(font):
    tc_spacing.check(font)
    regional = "香骨直返邊茶"
    tw = shape(font, regional, language="zh-TW")
    hk = shape(font, regional, language="zh-HK")
    if tw != shape(font, regional) or tw != shape(font, regional, language="zh-HK", locl=False):
        raise ValueError("Expected Taiwan forms by default")
    if any(a == b for a, b in zip(tw, hk, strict=True)) or hk != shape(font, regional, language="zh-MO"):
        raise ValueError("Missing Hong Kong or Macao localized forms")
    brackets = "「」『』《》"
    horizontal = shape(font, brackets)
    vertical = shape(font, brackets, vertical=True)
    if any(a == b for a, b in zip(horizontal, vertical, strict=True)) or vertical != shape(font, brackets, vrt2=True):
        raise ValueError("Expected rotated brackets in vertical text")
    shape(font, "臺灣繁體中文，香港廣東話。𫬷𭉝", vertical=True)
    side_marks = "ˊˇˋ˪˫ㆴㆵㆶㆷㆻ"
    for text in ("ㄊㄞˊㄨㄢ", "ㄋㄧˇㄏㄠˇ", "˙ㄉㄜ", "ㄓㄨˋㄧㄣ", "ㄗ˪ㄗ˫", "ㄢㆴㄢㆵㄢㆶㄢㆷㄢㆻ"):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        buf.direction = "ttb"
        buf.language = "zh-Hant"
        hb.shape(font, buf)
        for char, pos in zip(text, buf.glyph_positions, strict=True):
            side = char in side_marks
            advance = 0 if side else -500 if char == "˙" else -1000
            if pos.y_advance != advance or (side and (pos.x_offset < 400 or pos.y_offset <= 0)):
                raise ValueError(f"Misplaced vertical Zhuyin {char} in {text}")
        horizontal = [width for _, width in shape_latin(font, text)]
        expected = [600 if c in side_marks else 500 if c == "˙" else 1000 for c in text]
        if horizontal != expected:
            raise ValueError(f"Unexpected horizontal Zhuyin advances in {text}")
    for cp in range(0xFF01, 0xFF5F):
        wide, ascii_char = chr(cp), chr(cp - 0xFEE0)
        if (shape(font, ascii_char, fwid=True) != shape(font, wide)
                or shape_latin(font, wide, hwid=True) != shape_latin(font, ascii_char)):
            raise ValueError(f"Width substitution failed for {ascii_char} and {wide}")
    # Full widths must override ligatures and tabular figures. Narrowing
    # restores those features, including the ordinary AV kerning pair.
    text = "AV office ff fi fl fj ffl ffj 0123456789"
    wide = "".join("　" if c == " " else chr(ord(c) + 0xFEE0) for c in text)
    for features in ({}, {"ss01": True, "tnum": True, "zero": True}):
        if shape(font, text, fwid=True, **features) != shape(font, wide):
            raise ValueError(f"Full-width letters or figures collapsed with {features}")
        if shape_latin(font, wide, hwid=True, **features) != shape_latin(font, text, **features):
            raise ValueError(f"Narrowing did not restore Sora shaping with {features}")
    for char in "Sora123":
        normal = font.get_glyph_extents(font.get_nominal_glyph(ord(char)))
        wide = font.get_glyph_extents(font.get_nominal_glyph(ord(char) + 0xFEE0))
        if abs(normal.width - wide.width) > 2 or abs(normal.height - wide.height) > 2:
            raise ValueError(f"Full-width {char} does not preserve Sora's proportions")


def check_vertical(font):
    for char in "〱〲":
        gid = font.get_nominal_glyph(ord(char))
        require(gid and font.get_glyph_v_advance(gid) == -2000 and
                font.get_glyph_v_origin(gid) == (500, 1365), f"Incorrect double-height {char}")
    for char in ("——", "――"):
        horizontal = shape(font, "漢" + char + "漢")[1:3]
        vertical = shape(font, "漢" + char + "漢", vertical=True)[1:3]
        for gid in horizontal:
            box = font.get_glyph_extents(gid)
            require(box.x_bearing == 0 and box.width == 1000, f"Horizontal gap in {char}")
        for gid in vertical:
            box = font.get_glyph_extents(gid)
            require(box.y_bearing == 865 and box.height == -1000, f"Vertical gap in {char}")


def check_metadata(tt, family, italic):
    """Check installation identity, all named instances and clipping metrics."""
    tc_metadata.check(tt, extension=family == EXT)
    names, os2 = tt["name"], tt["OS/2"]
    prefix = family.replace(" ", "")
    face = style(400, italic)
    ps = f"{prefix}-{face}"
    for key, expected in {
        1: family, 2: face, 3: f"{VERSION};{VENDOR_ID};{ps}", 4: f"{family} {face}",
        5: f"Version {VERSION}", 6: ps, 25: prefix + ("Italic" if italic else ""),
    }.items():
        require(names.getDebugName(key) == expected, f"Expected name {key} to be {expected}")
    require(round(tt["head"].fontRevision, 3) == float(VERSION), "Inconsistent version")
    require(os2.fsType == 0 and os2.usWeightClass == 400, "Incorrect embedding or default weight")
    require(os2.fsSelection == (0x81 if italic else 0xC0) and tt["head"].macStyle == 2 * italic
            and tt["post"].italicAngle == (-9 if italic else 0), "Incorrect style links")
    require(tt["post"].formatType == 2, "Missing PostScript glyph names")
    require(tt["vhea"].caretSlopeRun == 1, "Undefined caret direction in vertical text")
    require(os2.xAvgCharWidth == os2.recalcAvgCharWidth(tt), "Incorrect average advance")
    require((os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap) ==
            (tt["hhea"].ascent, tt["hhea"].descent, tt["hhea"].lineGap) == (970, -290, 0),
            "Inconsistent line spacing")
    require((os2.usWinAscent, os2.usWinDescent) == (1250, 500), "Inconsistent clipping bounds")
    instances = tt["fvar"].instances
    require(len(instances) == len(WEIGHTS), "Incomplete set of named weights")
    for instance, weight in zip(instances, WEIGHTS, strict=True):
        label = style(weight, italic)
        require(instance.coordinates == {"wght": weight}
                and names.getDebugName(instance.subfamilyNameID) == label
                and names.getDebugName(instance.postscriptNameID) == prefix + "-" + label.replace(" ", ""),
                f"Incorrect named instance {label}")
    if family == MAIN:
        cmap, classes = tt.getBestCmap(), tt["GDEF"].table.GlyphClassDef.classDefs
        for cp in (0x302A, 0x302B, 0x302C, 0x302D, 0x3099, 0x309A):
            require(classes.get(cmap[cp]) == 3, f"Unclassified combining mark U+{cp:04X}")
        # In a Core Text PDF a shared regional glyph could make 香港 copy as ⾹港.
        encoded = set(cmap.values())
        for lookup in tt["GSUB"].table.LookupList.Lookup:
            for sub in lookup.SubTable:
                mapping = getattr(getattr(sub, "ExtSubTable", sub), "mapping", {})
                if cmap[ord("香")] not in mapping:
                    continue
                targets = [mapping[g] for cp, g in cmap.items() if cp >= 0x2E80 and g in mapping]
                require(len(targets) == len(set(targets)) and encoded.isdisjoint(targets),
                        "Ambiguous localized Han glyph IDs for PDF extraction")


def sanitized_font(path):
    """Use the same sanitizer for TTF and decompressed WOFF2."""
    with TemporaryDirectory() as temp:
        sfnt = Path(temp) / "sanitized.ttf"
        result = ots.sanitize(str(path), str(sfnt), capture_output=True)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors="replace"))
        return hb.Font(hb.Face(sfnt.read_bytes()))


def check_font(path, required, *, font=None):
    if font is None:
        font = sanitized_font(path)
    axes = [(a.tag, a.min_value, a.default_value, a.max_value) for a in font.face.axis_infos]
    if font.face.upem != 1000 or axes != [("wght", 100, 400, 800)]:
        raise ValueError(f"Unexpected em or axes: {font.face.upem}, {axes}")
    family = font.face.get_name(hb.OTNameIdPredefined.FONT_FAMILY)
    if family not in COUNTS:
        raise ValueError(f"Incorrect family name: {family}")
    with TTFont(BytesIO(font.face.blob.data), lazy=True) as tt:
        italic = (("-Italic" in path.stem) if path.stem.startswith("SoraTC")
                  else tt["name"].getDebugName(2) == "Italic")
        check_metadata(tt, family, italic)
    han = check_outlines(font, family, required)
    if family == MAIN:
        check_variants(font)
        sample = "臺灣漢體龍𫬷𭉝ㄅㆿＳ３𠁔𥰢\U00033446"
        repaired = "𣢇𧬮"
    else:
        sample = "𠀀𤕎𧆑𱩾𪚥𥃀𥃂\U00033472"
        repaired = "𩑹𡘿𥢝𩈛𥁥"
    sample += repaired
    areas = {}
    for weight in (100, 400, 800, 613):
        check_shaping(font, weight)
        if family == MAIN:
            check_layout(font)
            check_vertical(font)
        for gid in range(font.face.glyph_count):
            box = font.get_glyph_extents(gid)
            if box and (box.y_bearing > 1250 or box.y_bearing + box.height < -500):
                raise ValueError(f"Glyph {gid} exceeds clipping bounds at {weight}")
        shape(font, sample)
        if weight == 613:
            continue  # Only compare ink coverage across the three masters.
        for char in sample + "Sora":
            pen = AreaPen()
            font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)), pen)
            area = abs(pen.value)
            # Reversed contours used to make individual components lighter
            # even when the glyph as a whole gained a small amount of ink.
            minimum = (1.55 if weight == 400 else 1.30) if char in repaired else 1
            if area <= minimum * areas.get(char, 0):
                raise ValueError(f"Expected heavier {char} at weight {weight}")
            if char in "𪚥𥃀𥃂" and area > .54 * font.face.upem ** 2:
                raise ValueError(f"Crowded strokes in {char} at weight {weight}")
            areas[char] = area
    return family, han


def check_pair(desktop, web):
    """Check decoded content, allowing WOFF2 to repack the TrueType outlines."""
    a, b = desktop.face, web.face
    require(set(a.table_tags) == set(b.table_tags), "Different desktop and web tables")
    # WOFF2 changes the checksum, head flags, glyph packing and loca offsets.
    # gvar still has to match exactly, so compare the outlines at the default.
    for tag in set(a.table_tags) - {"head", "glyf", "loca"}:
        require(a.reference_table(tag).data == b.reference_table(tag).data,
                f"Desktop and web {tag} tables differ")
    if all(a.reference_table(tag).data == b.reference_table(tag).data for tag in ("glyf", "loca")):
        return
    desktop.set_variations({"wght": 400})
    web.set_variations({"wght": 400})
    for gid in range(a.glyph_count):
        pen1, pen2 = RecordingPen(), RecordingPen()
        desktop.draw_glyph_with_pen(gid, pen1)
        web.draw_glyph_with_pen(gid, pen2)
        if pen1.value != pen2.value:
            raise ValueError(f"Desktop and web outlines differ at glyph {gid}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, nargs="+")
    parser.add_argument("--unihan", type=Path, help="verify both families against a local Unicode 18 Unihan.zip")
    args = parser.parse_args()
    required = traditional_repertoire()
    families = {}
    for path in args.fonts:
        try:
            family, han = check_font(path, required)
            if families.setdefault(family, han) != han:
                raise ValueError(f"Inconsistent {family} Han coverage across files")
        except Exception as error:
            raise RuntimeError(f"{path}: {error}") from error
        print(f"Passed {path.name} ({len(han):,} Han, outlines, metrics, shaping and weights)")
    if families.get(MAIN, set()) & families.get(EXT, set()):
        raise ValueError("Overlapping Han repertoires in Sora TC and Sora TC Ext")
    if args.unihan:
        check_unihan(args.unihan, families)


if __name__ == "__main__":
    main()
