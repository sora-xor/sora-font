"""Validate the actual Sora SC desktop and web fonts, including rare Hanzi."""

import argparse
from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import normalize
from zipfile import ZipFile

import ots
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from check import check_shaping
from check_spacing import check_weight
from extensions import rare_hanzi
from metadata import VENDOR_ID, VERSION, WEIGHTS, style


def repertoire():
    # Check against the reverse mapping, independently of the builder's
    # kSimplifiedVariant targets. Read kTGH by index across all three tiers.
    sources = {url: digest for url, digest in rare_hanzi.SOURCES.items() if url.endswith("Unihan.zip")}
    path, = rare_hanzi.source_paths(sources)
    with ZipFile(path) as db:
        table = db.read("Unihan_OtherMappings.txt").decode().splitlines()
        records = db.read("Unihan_Variants.txt").decode().splitlines()
    general = {}
    for line in table:
        if "\tkTGH\t2013:" in line:
            code, _, index = line.split("\t")
            general[int(index[5:])] = int(code[2:], 16)
    variants = {int(line[2:line.index("\t")], 16) for line in records if "\tkTraditionalVariant\t" in line}
    if general.keys() != set(range(1, 8106)) or len(set(general.values())) != 8105 or len(variants) != 6840:
        raise ValueError("Unexpected Unihan reference data")
    required = set(general.values()) | variants | {0x2B515, 0x2B37E}
    required.update(range(0x3400, 0x4DC0))
    required.update(range(0x4E00, 0xA000))
    for codec, expected in (("gb2312", 7445), ("gbk", 21791)):
        characters = set()
        for lead, trail in product(range(0x81, 0xFF), range(0x40, 0xFF)):
            try:
                characters.add(ord(bytes((lead, trail)).decode(codec)))
            except UnicodeDecodeError:
                continue
        if len(characters) != expected:
            raise ValueError(f"Unexpected {codec} repertoire of {len(characters)} characters")
        required.update(characters)
    return required


def shape(font, text, *, vertical=False, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = "zh-CN"
    if vertical:
        buf.direction = "ttb"
    hb.shape(font, buf, features)
    run = [(i.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
           for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    if not run or any(not row[0] for row in run):
        raise ValueError(f"Missing glyph in {text!r}")
    return run


def check_pinyin(font):
    for char, mark in product("aeiouüêmnAEIOUÜÊMN", "\u0304\u0301\u030c\u0300"):
        text = char + mark
        run = shape(font, normalize("NFC", text))
        if run != shape(font, normalize("NFD", text)) or sum(row[1] for row in run) != shape(font, char)[0][1]:
            raise ValueError(f"Incorrect Pinyin shaping for {text}")
        if char not in "mnMN" and len(run) != 1:
            raise ValueError(f"Uncomposed Pinyin vowel {text}")
        if len(run) > 1:
            # An unattached mark has the correct zero advance but appears
            # over the next letter. Check both placement and clearance.
            base, accent = run
            if char in "mMnN" and accent[0] != font.get_nominal_glyph(ord(mark)):
                raise ValueError(f"Tone would lose its Unicode mapping in a PDF: {text}")
            box = font.get_glyph_extents(accent[0])
            center = base[1] + accent[3] + box.x_bearing + box.width / 2
            bottom = accent[4] + box.y_bearing + box.height
            if (accent[1] or not .25 * base[1] < center < .75 * base[1]
                    or bottom <= font.get_glyph_extents(base[0]).y_bearing):
                raise ValueError(f"Misplaced tone mark on {text}")
        if shape(font, "中" + text + "文")[1:-1] != run:
            raise ValueError(f"Pinyin changed in a Chinese run: {text}")
        for gid, _, _, _, dy in run:
            if font.get_glyph_extents(gid).y_bearing + dy > 1220:
                raise ValueError(f"Clipped tone mark on {text}")


def check_layout(font):
    # Include punctuation shared with Latin, which is full-width only in Han runs.
    text = "汉字“蓝天”‘云’·……——《早上好》！你好，世界。"
    if any(row[1] != 1000 for row in shape(font, text)):
        raise ValueError("Unexpected Chinese punctuation advances")
    # A reverse cmap lookup by a PDF exporter must distinguish these
    # identical-looking characters, without inserting an extra word space.
    dots = shape(font, "中文……⋯⋯")[2:]
    if any(gid != font.get_nominal_glyph(ord(ch)) or (advance, dx, dy) != (1000, 0, 0)
           for ch, (gid, advance, _, dx, dy) in zip("……⋯⋯", dots, strict=True)):
        raise ValueError("Chinese and mathematical ellipses must keep their encoded glyphs")
    if dots[0][0] == dots[2][0]:
        raise ValueError("Chinese and mathematical ellipses share a PDF character code")
    latin_gid, width, _, dx, dy = shape(font, "A…B")[1]
    box = font.get_glyph_extents(latin_gid)
    if (not 750 <= width <= 875 or abs(box.y_bearing + box.height + dy) > 2
            or abs(box.x_bearing + box.width / 2 + dx - width / 2) > 2):
        raise ValueError("Lost the proportional baseline ellipsis in Latin text")
    if shape(font, "中文…", vertical=True)[-1][0] != font.get_nominal_glyph(0xFE19):
        raise ValueError("Missing vertical Chinese ellipsis")
    if shape(font, "AV", kern=True) == shape(font, "AV", kern=False):
        raise ValueError("Lost Latin kerning")
    for cp in range(32, 127):
        wide = "　" if cp == 32 else chr(cp + 0xFEE0)
        if (shape(font, chr(cp), fwid=True) != shape(font, wide)
                or shape(font, wide, hwid=True) != shape(font, chr(cp))):
            raise ValueError(f"Width substitution failed for {chr(cp)!r}")
    text = "AV Sora office fi fl ff ffl 0123456789"
    wide = "".join("　" if c == " " else chr(ord(c) + 0xFEE0) for c in text)
    for features in ({}, {"ss01": True, "tnum": True, "zero": True}):
        if shape(font, text, fwid=True, **features) != shape(font, wide):
            raise ValueError("Sora full-width forms do not match")
        if shape(font, wide, hwid=True, **features) != shape(font, text, **features):
            raise ValueError("Failed to restore proportional Sora forms")
    vertical = shape(font, "中文，。《》", vertical=True)
    if any(row[2] != -1000 for row in vertical) or vertical[2][0] == font.get_nominal_glyph(ord("，")):
        raise ValueError("Incorrect vertical forms or spacing")
    if any(row[2:] != (-2000, -500, -1365) for row in shape(font, "〱〲", vertical=True)):
        raise ValueError("Long vertical repeat signs must span two cells")
    for char in "‘’“”、。！，．：；？":
        ids = [font.get_variation_glyph(ord(char), v) for v in (0xFE00, 0xFE01)]
        if not all(ids) or ids[0] == ids[1]:
            raise ValueError(f"Expected both punctuation variants for {char}")
    for char in "兀凉嗀秊裏隣礼蘒郎":
        if not font.get_variation_glyph(ord(char), 0xFE00):
            raise ValueError(f"Missing standardized variant for {char}")
    for char in "，。":
        box = font.get_glyph_extents(font.get_nominal_glyph(ord(char)))
        if box.x_bearing + box.width/2 > 350 or box.y_bearing + box.height/2 > 220:
            raise ValueError(f"Expected low, left-aligned mainland Chinese {char}")


def check_metadata(path, italic):
    with TTFont(path, lazy=True, checkChecksums=2) as font:
        if path.suffix == ".ttf":
            # Force checksum verification on every table, even when the
            # sanitizer would silently discard one.
            for tag in font.reader.keys():
                font.reader[tag]
        names = font["name"]
        ps = "SoraSC-" + style(400, italic)
        expected = {3: f"{VERSION};{VENDOR_ID};{ps}", 4: "Sora SC " + style(400, italic),
                    5: "Version " + VERSION, 6: ps, 25: "SoraSCItalic" if italic else "SoraSC"}
        if any(names.getDebugName(k) != v for k, v in expected.items()):
            raise ValueError(f"Inconsistent names or version in {path}")
        if any(names.getDebugName(instance.postscriptNameID)
               != "SoraSC-" + style(w, italic).replace(" ", "")
               for w, instance in zip(WEIGHTS, font["fvar"].instances, strict=True)):
            raise ValueError(f"Incorrect PostScript instance names in {path}")
        os2 = font["OS/2"]
        if (font["head"].macStyle != (2 if italic else 0)
                or font["post"].italicAngle != (-9 if italic else 0)
                or os2.fsSelection != (0x81 if italic else 0xC0)
                or os2.usWeightClass != 400 or os2.fsType):
            raise ValueError(f"Incorrect style linking or embedding flags in {path}")
        if not os2.ulCodePageRange1 & (1 << 18) or "Hans" not in font["meta"].data["dlng"]:
            raise ValueError(f"Missing Simplified Chinese language metadata in {path}")
        return os2.usWinAscent, os2.usWinDescent


def fingerprint(font):
    # WOFF2 transforms the outline encoding and changes the head checksum.
    # Compare the actual default drawings and all the variation deltas.
    font.set_variations({"wght": 400})
    face = font.face
    digest = sha256()
    for tag in sorted(set(face.table_tags) - {"head", "loca", "glyf"}):
        digest.update(tag.encode())
        digest.update(face.reference_table(tag).data)
    for gid in range(face.glyph_count):
        pen = RecordingPen()
        font.draw_glyph_with_pen(gid, pen)
        digest.update(repr(pen.value).encode())
    return digest.digest()


def check_font(path, required):
    italic = "Italic" in path.name
    ascent, descent = check_metadata(path, italic)
    with TemporaryDirectory() as temp:
        sfnt = Path(temp) / "sanitized.ttf"
        result = ots.sanitize(str(path), str(sfnt), capture_output=True)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors="replace"))
        font = hb.Font(hb.Face(sfnt.read_bytes()))
    face = font.face
    if face.get_name(1) != "Sora SC" or face.get_name(2) != style(400, italic):
        raise ValueError("Incorrect family or style")
    axes = [(a.tag, a.min_value, a.default_value, a.max_value) for a in face.axis_infos]
    instances = [(i.design_coords, face.get_name(i.subfamily_name_id)) for i in face.named_instances]
    if face.upem != 1000 or axes != [("wght", 100, 400, 800)]:
        raise ValueError("Incorrect em or weight axis")
    if instances != [([w], style(w, italic)) for w in WEIGHTS]:
        raise ValueError("Unexpected style names or weights")
    if font.get_font_extents("ltr") != (970, -290, 0):
        raise ValueError("Line metrics differ from Sora")
    # Explicit ranges include recent extensions absent from Python 3.12's UCD.
    han = {c for c in face.unicodes if 0x3400 <= c <= 0x4DBF or 0x4E00 <= c <= 0x9FFF
           or 0xF900 <= c <= 0xFAFF or 0x20000 <= c < 0x34000}
    if len(han) < 34184:
        raise ValueError(f"Unexpectedly few Han characters ({len(han):,})")
    radical_ids = {font.get_nominal_glyph(cp) for cp in range(0x2E80, 0x3000)}
    if any(font.get_nominal_glyph(cp) in radical_ids for cp in han if not 0xF900 <= cp <= 0xFAFF):
        raise ValueError("A unified ideograph shares a glyph ID with a radical")
    fixed = han | set(range(0xFF01, 0xFF5F)) | set(map(ord, "　，。、〇《》"))
    weighted = han | set(map(ord, "SＡ１２：；ǚ"))
    areas = {}
    for weight in range(100, 801, 25):
        font.set_variations({"wght": weight})
        check_weight(font, ("Tǐyù", "Yǐhòu", "Xī’ān", "fǐ", "Vǐ", "Wǐ", "íǐì", "ÍǏÌ"),
                     f"{path.name} at {weight}")
    for weight in sorted({*WEIGHTS, 275, 550}):
        check_shaping(font, weight)
        check_pinyin(font)
        check_layout(font)
        if weight not in (100, 400, 800):
            continue
        for gid in range(face.glyph_count):
            box = font.get_glyph_extents(gid)
            if box and (box.y_bearing > ascent or box.y_bearing + box.height < -descent):
                raise ValueError(f"Glyph {gid} outside Windows clipping bounds at {weight}")
        for c in sorted(required | fixed | weighted):
            gid = font.get_nominal_glyph(c)
            if not gid:
                raise ValueError(f"Missing U+{c:X} {chr(c)}")
            advance = font.get_glyph_h_advance(gid)
            if advance <= 0 or (c in fixed and advance != 1000):
                raise ValueError(f"Unexpected advance {advance} for U+{c:X} {chr(c)}")
            box = font.get_glyph_extents(gid)
            if c != 0x3000 and (not box or not box.width or not box.height):
                raise ValueError(f"Empty U+{c:X} {chr(c)} at {weight}")
            if c in han and (box.y_bearing > 970 or box.y_bearing + box.height < -290):
                raise ValueError(f"Outside Sora's line metrics U+{c:X} {chr(c)} at {weight}")
            if c in weighted:
                # A non-empty bounding box can still hide a frozen weight axis.
                pen = AreaPen()
                font.draw_glyph_with_pen(gid, pen)
                if abs(pen.value) <= areas.get(c, 0):
                    raise ValueError(f"Expected heavier U+{c:X} {chr(c)} at {weight}")
                # ExtraBold used to fill the gaps between these horizontal bars.
                if chr(c) in "𰪣𬦀𬬇𬞘" and abs(pen.value) > .52 * face.upem ** 2:
                    raise ValueError(f"Crowded strokes for U+{c:X} {chr(c)} at {weight}")
                areas[c] = abs(pen.value)
    print(f"Passed {path.name} ({len(han):,} Han, 8,105 standard characters, GBK, variants, Pinyin and weights)")
    return fingerprint(font)


def check_files(paths):
    required = repertoire()
    results = {}
    for path in paths:
        digest = check_font(path, required)
        if results.setdefault(path.stem, digest) != digest:
            raise ValueError(f"Desktop and web fonts differ for {path.stem}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, nargs="+")
    args = parser.parse_args()
    check_files(args.fonts)


if __name__ == "__main__":
    main()
