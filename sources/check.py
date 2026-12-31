"""Regression checks against the actual binary files users install."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from check_amharic import REQUIRED as AMHARIC, check_amharic, check_amharic_variation
from check_arabic import check_arabic, check_arabic_variation, check_vertical_limits
from check_armenian import REQUIRED as ARMENIAN, check_armenian, check_armenian_variation
from check_bengali import REQUIRED as BENGALI, check_bengali, check_bengali_variation
from check_burmese import MYANMAR, check_burmese
from check_devanagari import REQUIRED as DEVANAGARI, check_devanagari, check_devanagari_variation
from check_dzongkha import DZONGKHA, check_dzongkha, check_dzongkha_variation
from check_georgian import GEORGIAN, check_georgian, check_georgian_variation
from check_khmer import check_khmer, check_khmer_variation
from check_manchu import check_manchu
from check_mongolian import check_mongolian, check_mongolian_variation, has_dagalga_anchors
from check_thaana import check_thaana
from check_thai import REQUIRED as THAI, check_thai, check_thai_variation
from check_tibetan import REQUIRED as TIBETAN, check_tibetan, check_tibetan_variation
from check_urdu import check_urdu, check_urdu_edges, check_urdu_variation, shape as shape_urdu
from metadata import (CORE_VERSION, EXPANDED_VERSIONS, MULTILINGUAL_VERSIONS, URDU_ASCENT, URDU_DESCENT, URDU_VERSION, VENDOR_ID, VERSION,
                      WEIGHTS, is_core, is_multilingual, multilingual_version, static_name, style, variable_name)

ROOT = Path(__file__).resolve().parent.parent
SIGNS = "₺₽₸₮₴₹₩₿"
# Unicode CLDR exemplar letters for ba, including Bashkir Ҡ (distinct from Kazakh Қ).
BASHKIR = "АӘБВГҒДҘЕЁЖЗИЙКҠЛМНҢОӨПРСҪТУҮФХҺЦЧШЩЪЫЬЭЮЯ"
REQUIRED = set(range(0x0400, 0x0460)) | set(range(32, 127)) | set(map(ord,
    "ˇ˘˙˛˝ǻ◌ҐґЄєІіЇїҚқҰұ№ʼŁłẞßĐđØøĩŪūŤťĢģ¡¿ȘșȚțİı" + SIGNS + BASHKIR + BASHKIR.lower()))
DIGITS = "0123456789"
HEBREW_LETTERS = "אבגדהוזחטיךכלםמןנסעףפץצקרשת"
# Include Unicode 18 points U+05C8–05C9, even on older Python Unicode databases.
HEBREW = set(range(0x0591, 0x05CA)) | set(range(0x05EF, 0x05F5)) | set(map(ord, HEBREW_LETTERS + "₪"))
HEBREW_MARKS = set(range(0x0591, 0x05CA)) - {0x05BE, 0x05C0, 0x05C3, 0x05C6}
# Unicode 18.0, Scripts.txt. Include all assigned characters of Xsux,
# Pcun, Ugar and Xpeo. Keep this separate from the drawing sources.
CUNEIFORM = tuple(
    "".join(map(chr, range(start, end + 1))) for start, end in (
        (0x12000, 0x12399), (0x12400, 0x12543), (0x12550, 0x12686),
        (0x10380, 0x1039D), (0x1039F, 0x1039F),
        (0x103A0, 0x103C3), (0x103C8, 0x103D5),
    )
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def glyph_positions(font, text, *, language=None, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    if language:
        buf.language = language
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    return zip(buf.glyph_infos, buf.glyph_positions)


def shape(font, text, **features):
    return [(i.codepoint, p.x_advance) for i, p in glyph_positions(font, text, **features)]


def check_bashkir(font):
    letters = BASHKIR + BASHKIR.lower()
    glyphs = shape(font, letters, language="ba")
    require(len(glyphs) == len(letters), "unexpected Bashkir substitution")
    bounds = {}
    for char, (gid, advance) in zip(letters, glyphs):
        box = font.get_glyph_extents(gid)
        require(gid and advance > 0 and box and box.width > 0 and box.height < 0,
                f"missing or blank Bashkir {char} U+{ord(char):04X}")
        bounds[char] = box
    require(len({gid for gid, _ in glyphs}) == len(letters), "expected distinct Bashkir letters")
    for char, base in zip("Ҡҡ", "Кк"):
        arm, plain = bounds[char], bounds[base]
        require(arm.width > plain.width and arm.height == plain.height and arm.y_bearing == plain.y_bearing,
                f"expected a top arm and no descender on Bashkir {char}")
    for char, base in zip("ҘҙҪҫ", "ЗзСс"):
        hook, plain = bounds[char], bounds[base]
        require(-290 <= hook.y_bearing + hook.height < plain.y_bearing + plain.height,
                f"incorrect descender on {char}")
    words = "Башҡорт теле, йондоҙ, ҡыҫҡа"
    require(all(gid for gid, _ in shape(font, words, language="ba")), f"missing glyph in {words!r}")


def check_currency(font):
    """Check the normal and tabular drawings in the current weight."""
    seen = set()
    for tabular in (False, True):
        signs = shape(font, SIGNS, tnum=tabular)
        require(len(signs) == len(SIGNS), f"unexpected currency substitution with tnum={tabular}")
        for char, (gid, advance) in zip(SIGNS, signs):
            label = f"{char} U+{ord(char):04X} with tnum={tabular}"
            require(gid and gid not in seen, f"missing or duplicate currency glyph for {label}")
            seen.add(gid)
            box = font.get_glyph_extents(gid)
            require(box and box.width > 0 and box.height < 0, f"blank currency glyph for {label}")
            require(advance == 676 if tabular else advance > 0, f"incorrect advance {advance} for {label}")
        require(shape(font, SIGNS, tnum=tabular, zero=True) == signs,
                f"slashed zero changes currency signs with tnum={tabular}")


def check_accents(font):
    # These sequences must go through mark positioning, not just precomposed letters.
    for text in ("а́", "є́", "ї́", "і́", "ј́", "ю̀", "я̂", "m̃", "į́", "ĳ́"):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf)
        require(len(buf.glyph_infos) == 2 and all(info.codepoint for info in buf.glyph_infos),
                f"missing base or accent in {text}")
        mark = buf.glyph_positions[-1]
        require(mark.x_advance == 0 and mark.x_offset < 0, f"unattached mark in {text}")
        if text[0] in "іјįĳ":
            require(buf.glyph_infos[0].codepoint != font.get_nominal_glyph(ord(text[0])),
                    f"dot left in place under accent in {text}")
    # A comma below leaves the dot alone and must not block a following acute.
    for letter in "іј":
        require(shape(font, letter + "\u0326")[0] == shape(font, letter)[0],
                f"dot lost before a below mark in {letter}")
        require(shape(font, letter + "\u0326\u0301")[0] == shape(font, letter + "\u0301")[0],
                f"dot retained after mark reordering in {letter}")


def check_main_latin(font):
    """Probe mark attachment and Latin language systems in the full family."""
    # HarfBuzz can fall back between MOL and ROM. DWriteCore uses ROM for
    # legacy mo, so ordinary shaping tests alone can hide a missing record.
    latin = font.face.get_table_script_tags("GSUB").index("latn")
    languages = font.face.get_script_language_tags("GSUB", latin)
    for tag in ("CRT ", "TRK ", "MOL ", "ROM "):
        require(tag in languages, f"missing Latin language system {tag.strip()}")
        features = font.face.get_language_feature_tags("GSUB", latin, languages.index(tag))
        require("locl" in features, f"missing Latin locl for {tag.strip()}")

    for letter in "BFMPVXbfpqvxÆæ":
        for accent in ("\u0307", "\u0301"):
            text = letter + accent
            run = list(glyph_positions(font, text, language="ga"))
            if len(run) == 1:
                require(run[0][0].codepoint, f"missing composed glyph for {text!r}")
                continue
            require(len(run) == 2, f"unexpected shaping for {text!r}")
            (base, pen), (mark, pos) = run
            a = font.get_glyph_extents(base.codepoint)
            b = font.get_glyph_extents(mark.codepoint)
            center = pen.x_advance + pos.x_offset + b.x_bearing + b.width / 2
            left = pen.x_offset + a.x_bearing
            require(mark.codepoint and pos.x_advance == 0 and left < center < left + a.width,
                    f"unattached Latin accent in {text!r}")
    romanian = shape(font, "ȘșȚț", language="ro")
    for lang in ("ro", "ro-MD", "mo"):
        require(shape(font, "ŞşŢţ", language=lang) == romanian,
                f"missing comma-below substitutions for {lang}")
    turkish = shape(font, "fi", language="tr")
    require(len(turkish) == 2, "missing Turkish dotted i")
    default_i = font.get_nominal_glyph(ord("i"))
    dotted_i = turkish[1][0]
    require(dotted_i and dotted_i != default_i, "fi split without the localized dotted i")
    for lang, expected in (("crh", dotted_i), ("tr", dotted_i), ("mo", default_i),
                           ("ro-MD", default_i), ("und", default_i), ("en", default_i)):
        require([gid for gid, _ in shape(font, "i", language=lang)] == [expected],
                f"incorrect standalone i for {lang}")
    for lang in ("az", "crh", "kk", "tt"):
        require(shape(font, "fi", language=lang) == turkish,
                f"missing dotted i substitution for {lang}")
    # These same strings need opposite treatments in Crimean Tatar and
    # Moldavian. A default locl rule can pass the positive checks above
    # while silently changing the other language or untagged Latin text.
    cedillas = [font.get_nominal_glyph(ord(c)) for c in "Şş"]
    for lang in ("und", "en", "crh", "tr", "az", "kk", "tt"):
        require([gid for gid, _ in shape(font, "Şş", language=lang)] == cedillas,
                f"unexpected comma below instead of cedilla for {lang}")
    for lang in ("und", "en", "mo", "ro", "ro-MD"):
        require([gid for gid, _ in shape(font, "fi", language=lang)] ==
                [font.get_nominal_glyph(0xFB01)], f"unexpected change to fi for {lang}")
    # Applications often enable fractions for an entire paragraph. Check
    # both sides of the fraction and an ordinary slash outside its span.
    def ids(text, **features):
        return [gid for gid, _ in shape(font, text, **features)]

    for tabular in (False, True):
        expected = (ids("2026 ", tnum=tabular) + ids("12", numr=True)
                    + ids("⁄") + ids("345", dnom=True) + ids(" A/2", tnum=tabular))
        require(ids("2026 12/345 A/2", frac=True, tnum=tabular) == expected,
                f"fraction shaping changed adjacent text with tnum={tabular}")
        for style in ("ss01", "salt"):
            options = {"tnum": tabular, style: True}
            expected = (ids("77 ", **options) + ids("71", numr=True)
                        + ids("⁄") + ids("77", dnom=True) + ids(" /7", **options))
            require(ids("77 71/77 /7", frac=True, **options) == expected,
                    f"alternate seven in fractions with {options}")


def check_shaping(font, weight):
    if weight:
        font.set_variations({"wght": weight})
    check_bashkir(font)
    check_currency(font)
    for text in ("Київ • Ґанок", "Қазақ тілі", "Съешь ещё", "Çağrı", "№ 42 " + SIGNS):
        require(all(gid for gid, _ in shape(font, text)), f"missing glyph in {text!r}")
    for pair in ("AV", "To", "WA", "Yo", "ГА", "То"):
        require(shape(font, pair, kern=True) != shape(font, pair, kern=False), f"missing kerning for {pair}")
    check_accents(font)
    require(len(shape(font, "fi", liga=True)) == 1, "fi ligature missing")
    require(shape(font, "IJ7", ss01=True) != shape(font, "IJ7", ss01=False), "ss01 missing")
    require(shape(font, "*", ss01=True) != shape(font, "*", ss01=False), "split asterisk missing")
    sharp_s = shape(font, "ẞ")
    require(len(sharp_s) == 1 and sharp_s[0][0] and sharp_s[0][1] < sum(
        adv for _, adv in shape(font, "SS")), "capital sharp S must have its own advance")
    require(shape(font, "1/2", frac=True) != shape(font, "1/2", frac=False), "fractions missing")
    require(shape(font, "(A–Z)", case=True) != shape(font, "(A–Z)", case=False), "case forms missing")
    for tab in (False, True):
        plain = shape(font, "0", tnum=tab, zero=False)
        slash = shape(font, "0", tnum=tab, zero=True)
        require(plain[0][0] != slash[0][0] and plain[0][1] == slash[0][1],
                f"slashed zero failed with tnum={tab}")
    for slash in (False, True):
        figures = shape(font, DIGITS + SIGNS, tnum=True, zero=slash)
        require({width for _, width in figures} == {676}, f"unequal tabular widths {figures}")


def check_hebrew(font):
    for cp in HEBREW:
        gid = font.get_nominal_glyph(cp)
        box = font.get_glyph_extents(gid)
        require(gid and box and box.width > 0 and box.height < 0, f"blank U+{cp:04X}")
        advance = font.get_glyph_h_advance(gid)
        require(advance == 0 if cp in HEBREW_MARKS else advance > 0,
                f"unexpected advance {advance} for U+{cp:04X}")

    text = "שָׁלוֹם"
    pointed = shape(font, text, language="he")
    visual = [font.get_nominal_glyph(ord(c)) for c in reversed("שלום")]
    require([gid for gid, width in pointed if width] == visual and len(pointed) == len(text),
            "incorrect RTL order or niqqud advances")
    require(shape(font, "₪", tnum=True)[0][1] == 676, "unequal tabular shekel width")

    def mark_center(pair):
        # In visual order the zero-width mark shares its following base's origin.
        (mark, pos), (_, base) = glyph_positions(font, pair, language="he")
        box = font.get_glyph_extents(mark.codepoint)
        x = pos.x_offset + box.x_bearing + box.width / 2
        y = pos.y_offset + box.y_bearing + box.height / 2
        return x / base.x_advance, y

    x, y = mark_center("בּ")
    require(0 < x < 1 and 0 < y < 500, "dagesh outside bet")
    x, y = mark_center("שָ")
    require(0 < x < 1 and y < 0, "qamats misplaced under shin")
    x, y = mark_center("ךָ")
    require(0 < x < .5 and 0 < y < 300, "qamats outside final kaf")
    right, shin = mark_center("שׁ")
    left, sin = mark_center("שׂ")
    require(left < .5 < right and min(shin, sin, mark_center("וֹ")[1]) > 550,
            "misplaced shin or sin dot or holam")
    # The below-base accent must move to the left of an accompanying vowel.
    marks = {i.codepoint: p.x_offset for i, p in glyph_positions(font, "בָּ֣", language="he")
             if not p.x_advance}
    require(marks[font.get_nominal_glyph(0x05A3)] < marks[font.get_nominal_glyph(0x05B8)],
            "munah and qamats overlap")


CUNEIFORM_CODES = {ord(char) for run in CUNEIFORM for char in run}


def check_cuneiform_tables(font):
    names = font.getBestCmap()
    missing = CUNEIFORM_CODES - names.keys()
    require(not missing, f"missing cuneiform signs {sorted(missing)}")
    scripts = {tag.strip() for tag in font["meta"].data["slng"].split(",")}
    require({"Xsux", "Pcun", "Ugar", "Xpeo"} <= scripts, "missing cuneiform script metadata")
    require("The Noto Project Authors" in font["name"].getDebugName(0), "missing cuneiform credits")
    if "CFF " in font:
        require("The Noto Project Authors" in font["CFF "].cff.topDictIndex[0].Copyright,
                "missing CFF cuneiform credits")
        charstrings = font["CFF "].cff[0].CharStrings
        for code in CUNEIFORM_CODES:
            drawing = RecordingPen()
            charstrings[names[code]].draw(drawing)
            points = set()
            for op, coords in drawing.value:
                if op == "closePath":
                    require(len(points) >= 3, f"collapsed CFF contour in U+{code:05X}")
                    points.clear()
                else:
                    points.update(coords)
            require(not points, f"unclosed CFF path in U+{code:05X}")
        return
    if "fvar" in font:
        variations = font["gvar"].variations
        for code in CUNEIFORM_CODES:
            require(variations.get(names[code]), f"no weight variation for U+{code:05X}")
        return
    # Interpolation and overlap removal can leave a collapsed contour in
    # an otherwise visible sign. Check the final hinted outlines, too.
    glyf = font["glyf"]
    for code in CUNEIFORM_CODES:
        points, ends, flags = glyf[names[code]].getCoordinates(glyf)
        start = 0
        for end in ends:
            require(len(set(points[start:end + 1])) >= 3, f"collapsed contour in U+{code:05X}")
            for i in range(start, end + 1):
                prev = end if i == start else i - 1
                if flags[i] & flags[prev] & 1 and points[i] == points[prev]:
                    raise ValueError(f"coincident on-curve points in U+{code:05X}")
            start = end + 1


def check_cuneiform(font):
    seen = set()
    for run in CUNEIFORM:
        glyphs = shape(font, run)
        require(len(glyphs) == len(run), "unexpected cuneiform substitution")
        for char, (gid, advance) in zip(run, glyphs):
            bounds = font.get_glyph_extents(gid)
            require(gid and advance > 0 and bounds and bounds.width > 0 and bounds.height < 0,
                    f"missing or blank U+{ord(char):05X}")
            require(bounds.y_bearing <= 970 and bounds.y_bearing + bounds.height >= -290,
                    f"U+{ord(char):05X} exceeds line metrics")
            seen.add(gid)
    require(len(seen) == 1638, "expected a distinct glyph for each cuneiform character")


def load_font(path):
    # Shape the shipped sfnt directly. OTS also unpacks the webfont for
    # HarfBuzz, so checking it needn't recompile outlines or layout tables.
    path = Path(path)
    with TemporaryDirectory() as directory:
        unpacked = Path(directory) / "unpacked.ttf"
        result = ots.sanitize(str(path), str(unpacked), capture_output=True)
        require(result.returncode == 0, result.stderr.decode(errors="replace"))
        sfnt = unpacked if path.suffix == ".woff2" else path
        return hb.Font(hb.Face(sfnt.read_bytes()))


def check_font(path, italic, weight, cmap, *, desktop_forms=False, expected_revision=None):
    hb_font = load_font(path)
    font = TTFont(path, recalcTimestamp=False, lazy=True)
    name = font["name"].getDebugName
    actual = set(font.getBestCmap())
    missing = REQUIRED - actual
    if missing:
        raise ValueError("missing characters " + ", ".join(f"{chr(cp)} U+{cp:04X}" for cp in sorted(missing)))
    if actual != cmap:
        raise ValueError(f"different cmap ({len(cmap - actual)} missing, {len(actual - cmap)} extra). "
                         "Rebuild the static and variable fonts together.")
    w = weight or 400
    os2, hhea = font["OS/2"], font["hhea"]
    armenian = not ARMENIAN.isdisjoint(actual)
    if armenian:
        require(ARMENIAN <= actual, f"missing Armenian characters {sorted(ARMENIAN - actual)}")
        require("Armn" in font["meta"].data["slng"] and 10 in os2.getUnicodeRanges(), "missing Armenian metadata")
    amharic = not AMHARIC.isdisjoint(actual)
    if amharic:
        require(AMHARIC <= actual, "incomplete Ethiopic coverage")
        require("Ethi" in font["meta"].data["slng"] and 75 in os2.getUnicodeRanges(), "missing Ethiopic metadata")
        require(name(0).count("notofonts/ethiopic") == 1, "incorrect Ethiopic copyright notice")
        if weight is None:
            names = font.getBestCmap()
            for cp in sorted(AMHARIC):
                require(font["gvar"].variations.get(names[cp]), f"no weight variation for U+{cp:04X}")
    georgian = not GEORGIAN.isdisjoint(actual)
    if georgian:
        require(GEORGIAN <= actual, f"missing Georgian characters {sorted(GEORGIAN - actual)}")
        require("Geor" in font["meta"].data["slng"] and 26 in os2.getUnicodeRanges(), "missing Georgian metadata")
    arabic = 0x0627 in actual  # Arabic-Indic digits are also used in Divehi.
    if arabic:
        require("Arab" in font["meta"].data["slng"] and 13 in os2.getUnicodeRanges()
                and 6 in os2.getCodePageRanges(), "missing Arabic metadata")
    thaana = 0x0780 in actual
    if thaana:
        require("Thaa" in font["meta"].data["slng"] and 72 in os2.getUnicodeRanges(), "missing Thaana metadata")
        if weight is None:
            names = font.getBestCmap()
            for cp in range(0x0780, 0x07B2):
                require(font["gvar"].variations.get(names.get(cp)), f"no weight variation for U+{cp:04X}")
    devanagari = 0x0915 in actual  # The danda is also used by other scripts.
    if devanagari:
        require(DEVANAGARI <= actual, f"missing Devanagari characters {sorted(DEVANAGARI - actual)}")
        require("Deva" in font["meta"].data["slng"] and 15 in os2.getUnicodeRanges(), "missing Devanagari metadata")
        require(name(0).count("notofonts/devanagari") == 1, "incorrect Devanagari copyright notice")
    thai = not THAI.isdisjoint(actual)
    if thai:
        require(THAI <= actual, f"missing Thai characters {sorted(THAI - actual)}")
        require("Thai" in font["meta"].data["slng"] and 24 in os2.getUnicodeRanges()
                and 16 in os2.getCodePageRanges(), "missing Thai metadata")
        require(name(0).count("notofonts/thai") == 1, "incorrect Thai copyright notice")
    tibetan = not TIBETAN.isdisjoint(actual)
    if tibetan:
        require("Tibt" in font["meta"].data["slng"] and 70 in os2.getUnicodeRanges(), "missing Tibetan metadata")
        require(name(0).count("notofonts/tibetan") == 1, "incorrect Tibetan copyright notice")
    bengali = 0x0995 in actual
    if bengali:
        require(BENGALI <= actual, f"missing Bengali characters {sorted(BENGALI - actual)}")
        require("Beng" in font["meta"].data["slng"] and 16 in os2.getUnicodeRanges(), "missing Bengali metadata")
        require(name(0).count("notofonts/bengali") == 1, "incorrect Bengali copyright notice")
    burmese = 0x1000 in actual
    if burmese:
        require("Mymr" in font["meta"].data["slng"] and 74 in os2.getUnicodeRanges(), "missing Myanmar metadata")
        require("notofonts/myanmar" in name(0), "missing Myanmar credits")
        if weight is None:
            names = font.getBestCmap()
            for cp in sorted(MYANMAR):
                require(font["gvar"].variations.get(names.get(cp)), f"no weight variation for U+{cp:04X}")
    mongolian = 0x1820 in actual
    if mongolian:
        require("Mong" in font["meta"].data["slng"] and 81 in os2.getUnicodeRanges(), "missing Mongolian metadata")
        require(name(0).count("notofonts/mongolian") == 1, "incorrect Mongolian copyright notice")
    khmer = 0x1780 in actual  # The core already includes the riel sign.
    if khmer:
        require("Khmr" in font["meta"].data["slng"] and 80 in os2.getUnicodeRanges(), "missing Khmer metadata")
        require(name(0).count("notofonts/khmer") == 1, "incorrect Khmer copyright notice")
    if 0x05D0 in actual:
        require(HEBREW <= actual, f"missing Hebrew characters {sorted(HEBREW - actual)}")
        require("Hebr" in font["meta"].data["slng"] and 11 in os2.getUnicodeRanges()
                and 5 in os2.getCodePageRanges(), "missing Hebrew metadata")
        names = font.getBestCmap()
        classes = font["GDEF"].table.GlyphClassDef.classDefs
        require(all(classes.get(names[cp]) == 3 for cp in HEBREW_MARKS), "unclassified Hebrew mark")
        gpos = font["GPOS"].table
        script = next((s.Script for s in gpos.ScriptList.ScriptRecord if s.ScriptTag == "hebr"), None)
        require(script and script.DefaultLangSys and {"mark", "mkmk"} <= {
            gpos.FeatureList.FeatureRecord[i].FeatureTag for i in script.DefaultLangSys.FeatureIndex
        }, "missing Hebrew mark positioning")
        if weight is None:
            for char in HEBREW_LETTERS + "₪":
                require(font["gvar"].variations.get(names[ord(char)]), f"no weight variation for {char}")
    family_name = "Sora Urdu" if (name(16) or name(1)) == "Sora Urdu" else "Sora"
    version = URDU_VERSION if family_name == "Sora Urdu" else VERSION
    if 0x2080 in actual and name(5).removeprefix("Version ") in EXPANDED_VERSIONS:
        version = name(5).removeprefix("Version ")
    if is_core(actual):
        version = CORE_VERSION
    if is_multilingual(actual):
        version = expected_revision or multilingual_version(font)
        require(name(5) == "Version " + version and f"{font['head'].fontRevision:.3f}" == version,
                f"Incorrect font revision in {path}")
        if "CFF " in font:
            require(font["CFF "].cff.topDictIndex[0].version == version, f"Incorrect CFF version in {path}")
    require(name(5).startswith("Version " + version), name(5))
    require(os2.achVendID == VENDOR_ID, f"Incorrect OS/2 vendor ID in {path}")
    require(name(3) == f"{version};{VENDOR_ID};{name(6)}", f"Inconsistent unique font ID in {path}")
    if amharic and 0x12000 not in actual:
        family_name = "Sora Amharic"
    if armenian and 0x12000 not in actual:
        family_name = "Sora Armenian"
    if bengali and 0x12000 not in actual:
        family_name = "Sora Bengali"
    if burmese and 0x12000 not in actual:
        family_name = "Sora Burmese"
    if devanagari and 0x12000 not in actual:
        family_name = "Sora Devanagari"
    if georgian and 0x12000 not in actual:
        family_name = "Sora Georgian"
    if family_name == "Sora Urdu":
        require(0x0679 in actual and 0x12000 not in actual, "unexpected Sora Urdu repertoire")
    require(name(6) == static_name(w, italic, family_name), f"PostScript name {name(6)}")
    require((name(16) or name(1), name(17) or name(2)) == (family_name, style(w, italic)), "style name")
    require(name(1) == (family_name if w in (400, 700) else family_name + " " + WEIGHTS[w]), "style link")
    require(name(2) == style(700 if w == 700 else 400, italic), "legacy subfamily")
    require(os2.fsType == 0, "embedding must match the OFL release")
    require(os2.usWeightClass == w and bool(os2.fsSelection & 0x80), "OS/2 weight/line spacing")
    require(bool(os2.fsSelection & 1) == italic and bool(os2.fsSelection & 32) == (w == 700), "style flags")
    require(font["head"].macStyle == (2 * italic + (w == 700)), "macStyle")
    require(font["post"].italicAngle == (-9 if italic else 0), "italic angle")
    expected_metrics = (1060, -480, 0) if thai else (970, -290, 0)
    if bengali or burmese or tibetan:
        expected_metrics = (1060, -640, 0)
    if family_name == "Sora Devanagari":
        expected_metrics = (1130, -570, 0)
    deep_tibetan = tibetan and 0x12000 not in actual and os2.sTypoDescender == -1640
    if deep_tibetan:
        expected_metrics = (2180, -1640, 0)
    elif tibetan and 0x12000 not in actual:
        expected_metrics = (1160, -640, 0)
    if tibetan and 0x12000 in actual:
        expected_metrics = (1200, -640, 0)
        require(os2.xAvgCharWidth == os2.recalcAvgCharWidth(font), "stale average advance")
    if family_name == "Sora Urdu":
        expected_metrics = (URDU_ASCENT, -URDU_DESCENT, 0)
        require(round(font["head"].fontRevision, 3) == float(version), "Urdu revision")
        require(font["head"].yMax >= URDU_ASCENT and font["head"].yMin <= -URDU_DESCENT,
                "Android font padding clips Urdu vowels")
        if "CFF " in font:
            bbox = font["CFF "].cff.topDictIndex[0].FontBBox
            require(bbox[3] >= URDU_ASCENT and bbox[1] <= -URDU_DESCENT, "Urdu CFF bounds")
    require((hhea.ascent, hhea.descent, hhea.lineGap) ==
            (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap) == expected_metrics, "line metrics")
    windows = (1220, 480 if thai else 320)
    if mongolian and has_dagalga_anchors(font):
        windows = (1220, 530)
    if deep_tibetan:
        windows = (2180, 1640)
    elif tibetan:
        windows = (1280, 960)
    elif bengali or khmer or burmese:
        windows = (1220, 640)
    if devanagari:
        windows = (max(windows[0], 1440), max(windows[1], 640))
    if 0x0679 in actual:
        windows = (max(windows[0], 1760), max(windows[1], 640))
    if 0x0695 in actual:
        windows = (windows[0], max(windows[1], 800))
    if family_name == "Sora Urdu":
        windows = (URDU_ASCENT, URDU_DESCENT)
    require((os2.usWinAscent, os2.usWinDescent) == windows, "Windows metrics")
    require(("fvar" in font) == (weight is None), "unexpected variable/static font")
    stat_tags = ["wght", "ital"]
    if weight is None:
        if family_name == "Sora Urdu":
            # Android 8 gives incorrect intermediate weights with identity
            # avar, and needs HVAR for advances of glyphs without contours.
            require("avar" not in font and "HVAR" in font and "gvar" in font,
                    "Sora Urdu needs a linear weight axis and variable horizontal metrics")
            for glyph, variations in font["gvar"].variations.items():
                require(all(None not in var.coordinates for var in variations),
                        f"Sparse gvar deltas can double the advance adjustment on Android 8: {glyph}")
        axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes]
        expected = [("wght", 100, 400, 800)]
        if mongolian and len(axes) > 1:
            expected.append(("opsz", 3, 14, 14))
            stat_tags.insert(1, "opsz")
            require(all(i.coordinates["opsz"] == 14 for i in font["fvar"].instances),
                    "named instances should use the default optical size")
        require(axes == expected, f"weight mapping {axes}")
        instances = [(i.coordinates["wght"], name(i.subfamilyNameID)) for i in font["fvar"].instances]
        require(instances == [(k, style(k, italic)) for k in WEIGHTS], f"named instances {instances}")
    if CUNEIFORM_CODES & actual:
        check_cuneiform_tables(font)
    stat = font["STAT"].table
    require([a.AxisTag for a in stat.DesignAxisRecord.Axis] == stat_tags, "STAT axes")
    require([a.Value for a in stat.AxisValueArray.AxisValue if a.AxisIndex == 0] == ([weight] if weight else list(WEIGHTS)), "STAT weights")
    if "opsz" in stat_tags:
        require([a.Value for a in stat.AxisValueArray.AxisValue if a.AxisIndex == 1] == [3, 5, 7, 10, 14], "STAT optical sizes")
    require([a.Value for a in stat.AxisValueArray.AxisValue if a.AxisIndex == stat_tags.index("ital")] == [int(italic)], "STAT italic")
    if "glyf" in font and weight:
        require("fpgm" in font and "prep" in font, "missing autohinting")
        require(os2.usWeightClass == w and font["head"].flags & 8, "hinting flags")
    font.close()
    urdu = 0x0679 in actual  # Urdu tteh
    for test_weight in [None] if weight else [*WEIGHTS, 375, 625]:
        check_shaping(hb_font, test_weight)
        if {0x12000, 0x1000, 0x1780, 0x0915} <= actual:
            check_main_latin(hb_font)
        if armenian:
            check_armenian(hb_font)
        if arabic:
            check_arabic(hb_font)
            check_vertical_limits(hb_font, os2.usWinAscent, os2.usWinDescent)
        if bengali:
            check_bengali(hb_font)
        if burmese:
            check_burmese(hb_font)
        if devanagari:
            check_devanagari(hb_font, desktop_forms=desktop_forms)
        if amharic:
            check_amharic(hb_font)
        if georgian:
            check_georgian(hb_font)
        if 0x12000 in actual:
            check_cuneiform(hb_font)
        if 0x05D0 in actual:
            check_hebrew(hb_font)
        if khmer:
            check_khmer(hb_font)
        if mongolian:
            check_mongolian(hb_font)
            check_manchu(hb_font)
        if thaana:
            check_thaana(hb_font)
        if thai:
            check_thai(hb_font)
        if tibetan:
            check_tibetan(hb_font)
            check_dzongkha(hb_font)
        if urdu:
            check_urdu(hb_font)
            if family_name == "Sora Urdu":
                check_urdu_edges(hb_font)
                require(shape_urdu(hb_font, "مسلسل", language="und") == shape_urdu(hb_font, "مسلسل"),
                        "compact edition must use Urdu joins without a language tag")
    if armenian and weight is None:
        check_armenian_variation(hb_font)
    if bengali and weight is None:
        check_bengali_variation(hb_font)
    if amharic and weight is None:
        check_amharic_variation(hb_font)
    if arabic and weight is None:
        check_arabic_variation(hb_font)
    if devanagari and weight is None:
        check_devanagari_variation(hb_font)
    if georgian and weight is None:
        check_georgian_variation(hb_font)
    if urdu and weight is None:
        check_urdu_variation(hb_font)
    if khmer and weight is None:
        check_khmer_variation(hb_font)
    if mongolian and weight is None:
        check_mongolian_variation(hb_font)
    if thai and weight is None:
        check_thai_variation(hb_font)
    if tibetan and weight is None:
        check_tibetan_variation(hb_font)
        check_dzongkha_variation(hb_font)


def files(variable_only=False):
    for italic in (False, True):
        for fmt in ("variable", "woff2"):
            ext = "ttf" if fmt == "variable" else fmt
            yield Path(fmt) / (variable_name(italic) + "." + ext), italic, None
        if not variable_only:
            for weight in WEIGHTS:
                for fmt in ("ttf", "otf", "woff2"):
                    yield Path(fmt) / (static_name(weight, italic) + "." + fmt), italic, weight


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--multilingual-version", choices=MULTILINGUAL_VERSIONS,
                        help="Require this revision on every full multilingual file")
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--amharic", action="store_true", help="require Ethiopic coverage and Amharic shaping")
    parser.add_argument("--arabic", action="store_true", help="require Arabic coverage and shaping")
    parser.add_argument("--armenian", action="store_true", help="require Armenian coverage and shaping")
    parser.add_argument("--bengali", action="store_true", help="require Bengali coverage and shaping")
    parser.add_argument("--burmese", action="store_true", help="require Burmese coverage and shaping")
    parser.add_argument("--cuneiform", action="store_true", help="require the full Unicode 18 cuneiform repertoire")
    parser.add_argument("--devanagari", action="store_true", help="require Devanagari coverage and shaping")
    parser.add_argument("--dzongkha", action="store_true", help="require Dzongkha coverage and localized forms")
    parser.add_argument("--georgian", action="store_true", help="require Mkhedruli, Mtavruli and the lari sign")
    parser.add_argument("--hebrew", action="store_true", help="require Hebrew coverage and shaping")
    parser.add_argument("--khmer", action="store_true", help="require Khmer and Khmer Symbols coverage and shaping")
    parser.add_argument("--mongolian", "--manchu", action="store_true",
                        help="require traditional Mongolian and Manchu coverage and shaping")
    parser.add_argument("--thaana", action="store_true", help="require Divehi coverage and Thaana mark positioning")
    parser.add_argument("--thai", action="store_true", help="require Thai coverage, mark positioning and figures")
    parser.add_argument("--tibetan", action="store_true", help="require Tibetan coverage, stacks and vowel placement")
    parser.add_argument("--urdu", action="store_true", help="require Urdu coverage and shaping")
    args = parser.parse_args()
    paths = list(files(args.variable_only))
    with TTFont(args.fonts / paths[0][0], lazy=True) as first:
        cmap = set(first.getBestCmap())
        if args.multilingual_version is None and is_multilingual(cmap):
            args.multilingual_version = multilingual_version(first)
    if args.amharic:
        require(AMHARIC <= cmap, "Incomplete or missing Ethiopic coverage")
    if args.arabic:
        require(0x0627 in cmap, "Arabic missing from this build")
    if args.armenian:
        require(ARMENIAN <= cmap, "Incomplete or missing Armenian coverage")
    if args.bengali:
        require(BENGALI <= cmap, "Bengali missing from this build")
    if args.burmese:
        require(0x1000 in cmap, "Burmese missing from this build")
    if args.cuneiform:
        require(0x12000 in cmap, "cuneiform missing from this build")
    if args.devanagari:
        require(DEVANAGARI <= cmap, "Incomplete or missing Devanagari coverage")
    if args.dzongkha:
        require(set(map(ord, DZONGKHA)) <= cmap, "Incomplete or missing Dzongkha coverage")
    if args.georgian:
        require(GEORGIAN <= cmap, "Incomplete or missing Georgian coverage")
    if args.hebrew:
        require(0x05D0 in cmap, "Hebrew missing from this build")
    if args.khmer:
        require(0x1780 in cmap, "Khmer missing from this build")
    if args.mongolian:
        require(0x1820 in cmap, "Mongolian missing from this build")
    if args.thaana:
        require(0x0780 in cmap, "Thaana missing from this build")
    if args.thai:
        require(THAI <= cmap, "Incomplete or missing Thai coverage")
    if args.tibetan:
        require(TIBETAN <= cmap, "Incomplete or missing Tibetan coverage")
    if args.urdu:
        require(0x0679 in cmap, "Urdu missing from this build")
    for rel, italic, weight in paths:
        try:
            check_font(args.fonts / rel, italic, weight, cmap, expected_revision=args.multilingual_version)
            if args.fonts.resolve() == ROOT / "fonts" and weight is None and rel.suffix == ".woff2":
                require((ROOT / "docs/fonts" / rel.name).read_bytes() == (args.fonts / rel).read_bytes(),
                        "specimen font out of date")
        except Exception as error:
            raise RuntimeError(f"{rel}: {error}") from error
    print(f"Passed OTS, metadata, coverage and shaping checks for {len(paths)} fonts ({len(cmap)} codepoints each).")


if __name__ == "__main__":
    main()
