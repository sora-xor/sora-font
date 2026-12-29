"""Check the Japanese repertoire and shaping of Sora JP variable TTF and WOFF2 files."""

import argparse
import unicodedata
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib import TTFont

from jp_checks import check_bashkir, check_currency
from extensions.japanese import SLANT, kana_masters
from jp_metadata import VERSION, WEIGHTS, style
from metadata import EXPANDED_VERSIONS

SUPPLEMENT = ({0x1B000, 0x1B001, 0x1B132, 0x1B155} | set(range(0x1B11F, 0x1B129))
              | set(range(0x1B150, 0x1B153)) | set(range(0x1B164, 0x1B168)))
KANA = set(range(0x3041, 0x3097)) | set(range(0x309B, 0x3100)) | set(range(0x31F0, 0x3200)) | SUPPLEMENT
COMBINATIONS = {base + mark for bases, mark in (
    ("あいえおんアイエオン", "\u3099"), ("かきくけこカキクケコセツトㇷ", "\u309A")
) for base in bases}


def jis_kanji():
    # EUC-JP selects JIS X 0212 with the 8F prefix. Shift_JIS-2004 includes
    # both planes of JIS X 0213, including supplementary-plane characters.
    grid = range(0xA1, 0xFF)
    kanji = set()
    for codec, prefix, leads, trails, count in (
        ("euc_jp", b"", grid, grid, 6356),
        ("euc_jp", b"\x8f", grid, grid, 5801),
        ("shift_jis_2004", b"", range(0x81, 0xFD), range(0x40, 0xFD), 10051),
    ):
        chars = set()
        for lead, trail in product(leads, trails):
            try:
                text = (prefix + bytes((lead, trail))).decode(codec)
            except UnicodeDecodeError:
                continue
            if len(text) == 1 and unicodedata.name(text, "").startswith(
                    ("CJK UNIFIED IDEOGRAPH-", "CJK COMPATIBILITY IDEOGRAPH-")):
                chars.add(ord(text))
        if len(chars) != count:
            raise ValueError(f"Unexpected {codec} {prefix!r} repertoire of {len(chars)} kanji")
        kanji.update(chars)
    return kanji


def check_metrics(font, codes, width):
    for cp in sorted(codes):
        gid = font.get_nominal_glyph(cp)
        if not gid or font.get_glyph_h_advance(gid) != width:
            raise ValueError(f"Expected U+{cp:04X} {chr(cp)} with advance {width}")
        box = font.get_glyph_extents(gid)
        if cp != 0x3000 and (not box or not box.width or not box.height):
            raise ValueError(f"Empty outline U+{cp:04X} {chr(cp)}")


def shape(font, text, advance, *, vertical=False, **features):
    """Verify the horizontal run width or the height of each vertical cell."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = "ja"
    if vertical:
        buf.direction = "ttb"
    hb.shape(font, buf, features)
    ids = [info.codepoint for info in buf.glyph_infos]
    if not ids or 0 in ids:
        raise ValueError(f"Missing glyph in {text!r} {features}")
    if vertical:
        # Sora's optical center is 365 units above the baseline. Each glyph
        # is centered in its column, including half-width and two-em signs.
        for gid, pos in zip(ids, buf.glyph_positions):
            height = -pos.y_advance
            origin = (font.get_glyph_h_advance(gid) // 2, 365 + height // 2)
            if (pos.x_advance or height != advance
                    or (-pos.x_offset, -pos.y_offset) != origin):
                raise ValueError(f"Incorrect vertical spacing or origin for {text!r} {features}")
        return ids
    advances = [pos.x_advance for pos in buf.glyph_positions]
    if sum(advances) != advance:
        raise ValueError(f"Unexpected glyphs or advances for {text!r} {features}: {ids}, {advances}")
    return ids


def check_widths(font):
    # The Latin ligature in "office" must expand to individual cells too.
    for plain, wide in (("Sora 123", "Ｓｏｒａ　１２３"), ("office", "ｏｆｆｉｃｅ")):
        advance = 1000 * len(plain)
        if shape(font, plain, advance, fwid=True) != shape(font, wide, advance):
            raise ValueError(f"Incorrect full-width expansion of {plain!r}")
    # Check every encoded narrow form in both directions. Isolated voicing
    # marks expand to spacing characters, while pairs form a single glyph.
    for cp in range(0xFF61, 0xFFA0):
        char = chr(cp)
        full = {"ﾞ": "゛", "ﾟ": "゜"}.get(char, unicodedata.normalize("NFKC", char))
        if (shape(font, full, 500, hwid=True) != shape(font, char, 500)
                or shape(font, char, 1000, fwid=True) != shape(font, full, 1000)):
            raise ValueError(f"Incorrect width conversion for {char} ↔ {full}")
        for mark in "ﾞﾟ":
            pair = char + mark
            combined = unicodedata.normalize("NFKC", pair)
            if len(combined) != 1 and combined not in COMBINATIONS:
                continue
            if (shape(font, pair, 1000) != [font.get_nominal_glyph(ord(c)) for c in pair]
                    or shape(font, pair, 1000, fwid=True) != shape(font, combined, 1000)):
                raise ValueError(f"Incorrect voiced kana pair {pair} → {combined}")


def check_vertical(font):
    for narrow in (False, True):
        # Exercise HarfBuzz's automatic vertical layout and both GSUB tags.
        text = "「」、。ー゠"
        ids = shape(font, text, 1000, vertical=True, hwid=narrow)
        for tag in ("vert", "vrt2"):
            if ids != shape(font, text, len(text) * (500 if narrow else 1000), hwid=narrow, **{tag: True}):
                raise ValueError(f"Incorrect {tag} substitutions for {text!r}")
        if narrow and ids[:5] != shape(font, "｢｣､｡ｰ", 1000, vertical=True):
            raise ValueError("Half-width vertical punctuation disagrees with hwid")
        opening, closing, comma, stop, bar, hyphen = map(font.get_glyph_extents, ids)
        if opening.y_bearing >= 365 or closing.y_bearing + closing.height <= 365:
            raise ValueError("Vertical corner brackets must hug their enclosed text")
        if any(box.y_bearing + box.height / 2 <= 365 for box in (comma, stop)):
            raise ValueError("Expected high punctuation in vertical text")
        if any(-box.height <= box.width for box in (bar, hyphen)):
            raise ValueError("Expected vertical strokes for the long vowel and double hyphen")
        for char, pair in (("〱", "〳〵"), ("〲", "〴〵")):
            direct = shape(font, char, 2000, vertical=True, hwid=narrow)
            if direct != shape(font, pair, 2000, vertical=True, hwid=narrow):
                raise ValueError(f"Incorrect vertical iteration mark {pair}")
    for text in ("――", "―――"):
        ids = shape(font, text, 1000, vertical=True)
        if len(ids) != len(text) or any(-box.height <= box.width for box in map(font.get_glyph_extents, ids)):
            raise ValueError(f"Incorrect vertical bars for {text}")
        shape(font, text, len(text) * 1000)


def check_variants(font, han):
    """Check that shaping preserves every selected form, including in names."""
    count = 0
    for selector in font.face.variation_selectors:
        for base in font.face.variation_unicodes(selector):
            text = chr(base) + chr(selector)
            gid = font.get_variation_glyph(base, selector)
            if not gid or shape(font, text, 1000) != [gid]:
                raise ValueError(f"Incorrect variant U+{base:04X} U+{selector:04X}")
            if base in han:
                narrow, = shape(font, text, 500, hwid=True)
                for glyph in (gid, narrow):
                    box = font.get_glyph_extents(glyph)
                    if not box or not box.width or not box.height:
                        raise ValueError(f"Empty variant U+{base:04X} U+{selector:04X}")
            count += 1
    if count < 14788:
        raise ValueError(f"Missing Japanese variation sequences ({count} found)")


def check_kana_drawings(font, sfnt):
    """Verify actual GSUB results against the drawings, including both deltas.

    This catches a half-width component that merely squashes the full-width
    glyph, or a vertical substitution that quietly reintroduces a source kana.
    """
    with TTFont(sfnt, lazy=True) as tt:
        skew = SLANT if tt["post"].italicAngle else 0
        glyf, gvar = tt["glyf"], tt["gvar"].variations

        def check(gid, char, **style):
            name = tt.getGlyphName(gid)
            glyph = glyf[name]
            expected, changes = kana_masters(char, skew, **style)
            if (glyph.isComposite() or glyph.endPtsOfContours != expected.endPtsOfContours
                    or glyph.coordinates != expected.coordinates):
                raise ValueError(f"Unexpected kana drawing for {char} {style}")
            for actual, target in zip(gvar[name], changes, strict=True):
                if actual.axes != target.axes or actual.coordinates != target.coordinates:
                    raise ValueError(f"Unexpected kana weight deltas for {char} {style}")

        seen = set()
        for cp in sorted(KANA | set(map(ord, "、「」。"))):
            char = chr(cp)
            gid, = shape(font, char, 1000)
            check(gid, char)
            narrow, = shape(font, char, 500, hwid=True)
            check(narrow, char, half=True)
            if gid in seen or narrow in seen:
                raise ValueError(f"Duplicate full- or half-width kana for {char}")
            seen.update((gid, narrow))
            vertical, = shape(font, char, 1000, vertical=True)
            if vertical != gid:
                check(vertical, char, vertical=True)
            if "SMALL" in unicodedata.name(char, ""):
                raised, = shape(font, char, 1000, vertical=True, hwid=True)
                if vertical == gid or raised == narrow:
                    raise ValueError(f"Missing raised small kana for {char}")
                check(raised, char, half=True, vertical=True)
            if char != unicodedata.normalize("NFD", char):
                if [gid] != shape(font, unicodedata.normalize("NFD", char), 1000):
                    raise ValueError(f"Decomposed {char} shaped differently")
        for cp in [0x3099, 0x309A, *range(0xFF61, 0xFFA0)]:
            check(font.get_nominal_glyph(cp), chr(cp))
        for pair in sorted(COMBINATIONS):
            gid, = shape(font, pair, 1000)
            check(gid, pair)
            narrow, = shape(font, pair, 500, hwid=True)
            check(narrow, pair, half=True)


def check_metadata(sfnt, italic):
    """Check the family and style names a desktop font menu will expose."""
    with TTFont(sfnt, lazy=True) as tt:
        names = tt["name"]
        prefix = "SoraJP-"
        version = next((v for v in EXPANDED_VERSIONS if round(tt["head"].fontRevision, 3) == float(v)), VERSION)
        expected = {1: "Sora JP", 2: style(400, italic), 5: "Version " + version,
                    6: prefix + style(400, italic)}
        for key, value in expected.items():
            if names.getDebugName(key) != value:
                raise ValueError(f"Unexpected name ID {key}, expected {value}")
        if not all(s in names.getDebugName(0) for s in ("Sora Project Authors", "Adobe")):
            raise ValueError("Missing source credits")
        instances = tt["fvar"].instances
        if [i.coordinates["wght"] for i in instances] != list(WEIGHTS):
            raise ValueError("Missing named weight instances")
        for instance in instances:
            label = style(instance.coordinates["wght"], italic)
            if (names.getDebugName(instance.subfamilyNameID) != label
                    or names.getDebugName(instance.postscriptNameID) != prefix + label.replace(" ", "")):
                raise ValueError(f"Incorrect family or style for {label}")
        os2 = tt["OS/2"]
        if (tt["post"].italicAngle != (-9 if italic else 0) or bool(os2.fsSelection & 1) != italic
                or bool(tt["head"].macStyle & 2) != italic or os2.fsType != 0):
            raise ValueError("Inconsistent style flags, slant or embedding permissions")
        if os2.xAvgCharWidth != os2.recalcAvgCharWidth(tt):
            raise ValueError("Average character width does not include the Japanese glyphs")
        if (tt["vhea"].caretSlopeRise, tt["vhea"].caretSlopeRun) != (0, 1):
            raise ValueError("Incorrect vertical caret")
        classes = tt["GDEF"].table.GlyphClassDef.classDefs
        cmap = tt.getBestCmap()
        for cp in (*range(0x302A, 0x302E), 0x3099, 0x309A):
            if classes.get(cmap[cp]) != 3:
                raise ValueError(f"Expected GDEF mark class for U+{cp:04X}")
        return os2.usWinAscent, os2.usWinDescent


def check_font(path, kanji):
    # OTS also decompresses WOFF2. Check the sanitized font a browser sees.
    with TemporaryDirectory() as temp:
        sfnt = Path(temp) / "sanitized.ttf"
        result = ots.sanitize(str(path), str(sfnt), capture_output=True)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors="replace"))
        font = hb.Font(hb.Face(sfnt.read_bytes()))
        top, bottom = check_metadata(sfnt, "Italic" in path.stem)
        check_kana_drawings(font, sfnt)
    check_widths(font)
    axes = [(a.tag, a.min_value, a.default_value, a.max_value) for a in font.face.axis_infos]
    if font.face.upem != 1000 or axes != [("wght", 100, 400, 800)]:
        raise ValueError(f"Unexpected em or axes: {font.face.upem}, {axes}")
    if font.face.get_name(hb.OTNameIdPredefined.FONT_FAMILY) != "Sora JP":
        raise ValueError("Incorrect family name")
    han = {cp for cp in font.face.unicodes if unicodedata.name(chr(cp), "").startswith(
        ("CJK UNIFIED IDEOGRAPH-", "CJK COMPATIBILITY IDEOGRAPH-"))}
    if len(han) < 30290:
        raise ValueError(f"Unexpectedly few Han characters ({len(han)})")
    check_variants(font, han)
    lists = set()
    if any(font.face.get_name(5) == "Version " + v for v in EXPANDED_VERSIONS):
        lists = set(range(0x2460, 0x2474)) | set(map(ord, "←↑→↓○●◎△▲▽▼□■◇◆★☆‥≠∞"))
    check_metrics(font, han | kanji | KANA | lists | set(map(ord, "　、。「」々𠮷髙﨑𱍐")), 1000)
    check_metrics(font, [0x3099, 0x309A], 0)
    check_metrics(font, range(0xFF61, 0xFFA0), 500)
    for cp in han | KANA:
        gid, = shape(font, chr(cp), 500, hwid=True)
        box = font.get_glyph_extents(gid)
        if not box or not box.width or not box.height:
            raise ValueError(f"Empty half-width outline U+{cp:04X} {chr(cp)}")

    areas = {}
    for weight in (100, 400, 800):
        font.set_variations({"wght": weight})
        for gid in range(font.face.glyph_count):
            box = font.get_glyph_extents(gid)
            if box and (box.y_bearing > top or box.y_bearing + box.height < -bottom):
                raise ValueError(f"Glyph {gid} may clip on Windows at weight {weight}")
        check_bashkir(font)
        check_currency(font)
        shape(font, "𠮷", 1000)
        check_vertical(font)
        variants = [font.get_variation_glyph(ord("葛"), vs) for vs in (0xE0100, 0xE0101)]
        if not all(variants) or len(set(variants)) != 2 or variants != shape(
                font, "葛\U000E0100葛\U000E0101", 2000):
            raise ValueError("Missing or indistinguishable 葛 ideographic variants")
        shape(font, "ひらがなカタカナ日本語", 5500, hwid=True)
        if shape(font, "ｶﾞﾊﾟｿﾗ", 4000, fwid=True) != shape(font, "ガパソラ", 4000):
            raise ValueError("Half-width katakana did not expand correctly")
        if len(shape(font, "か\u309Aㇷ\u309A", 2000)) != 2:
            raise ValueError("Missing JIS X 0213 kana combinations")
        # Ink area catches a frozen or reversed weight axis even for fixed advances.
        for char in "漢あアｱソﾗＡ":
            pen = AreaPen()
            font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)), pen)
            if abs(pen.value) <= areas.get(char, 0):
                raise ValueError(f"Expected heavier {char} at weight {weight}")
            areas[char] = abs(pen.value)
    font.set_variations({"wght": 400})
    return font


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, nargs="+")
    args = parser.parse_args()
    kanji = jis_kanji()
    for path in args.fonts:
        try:
            check_font(path, kanji)
        except Exception as error:
            raise RuntimeError(f"{path}: {error}") from error
        print(f"Passed {path.name} ({len(kanji):,} JIS kanji, custom kana, widths, vertical layout, variants and weights)")


if __name__ == "__main__":
    main()
