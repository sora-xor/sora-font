"""Check the Sora Latin, Cyrillic and cuneiform desktop and web fonts."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from metadata import VERSION, WEIGHTS, static_name, style, variable_name

ROOT = Path(__file__).resolve().parent.parent
SIGNS = "₺₽₸₮₴₹₩₿"
# Unicode CLDR exemplar letters for ba, including Bashkir Ҡ (distinct from Kazakh Қ).
BASHKIR = "АӘБВГҒДҘЕЁЖЗИЙКҠЛМНҢОӨПРСҪТУҮФХҺЦЧШЩЪЫЬЭЮЯ"
REQUIRED = set(range(0x0400, 0x0460)) | set(range(32, 127)) | set(map(ord,
    "ˇ˘˙˛˝ǻ◌ҐґЄєІіЇїҚқҰұ№ʼŁłẞßĐđØøĩŪūŤťĢģ¡¿ȘșȚțİı" + SIGNS + BASHKIR + BASHKIR.lower()))
DIGITS = "0123456789"
# Unicode 18.0, Scripts.txt. Include all assigned characters of Xsux,
# Pcun, Ugar and Xpeo. Keep this separate from the drawing sources.
CUNEIFORM = tuple(
    "".join(map(chr, range(start, end + 1))) for start, end in (
        (0x12000, 0x12399), (0x12400, 0x12543), (0x12550, 0x12686),
        (0x10380, 0x1039D), (0x1039F, 0x1039F),
        (0x103A0, 0x103C3), (0x103C8, 0x103D5),
    )
)
CUNEIFORM_CODES = {ord(char) for run in CUNEIFORM for char in run}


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


def check_font(path, italic, weight, cmap):
    # Shape the shipped sfnt directly. OTS also unpacks the webfont for
    # HarfBuzz, so checking it needn't recompile outlines or layout tables.
    path = Path(path)
    with TemporaryDirectory() as directory:
        unpacked = Path(directory) / "unpacked.ttf"
        result = ots.sanitize(str(path), str(unpacked), capture_output=True)
        require(result.returncode == 0, result.stderr.decode(errors="replace"))
        sfnt = unpacked if path.suffix == ".woff2" else path
        hb_font = hb.Font(hb.Face(sfnt.read_bytes()))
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
    require(name(5).startswith("Version " + VERSION), name(5))
    require(name(6) == static_name(w, italic), f"PostScript name {name(6)}")
    require((name(16) or name(1), name(17) or name(2)) == ("Sora", style(w, italic)), "style name")
    require(name(1) == ("Sora" if w in (400, 700) else "Sora " + WEIGHTS[w]), "style link")
    require(name(2) == style(700 if w == 700 else 400, italic), "legacy subfamily")
    require(os2.fsType == 0, "embedding must match the OFL release")
    require(os2.usWeightClass == w and bool(os2.fsSelection & 0x80), "OS/2 weight/line spacing")
    require(bool(os2.fsSelection & 1) == italic and bool(os2.fsSelection & 32) == (w == 700), "style flags")
    require(font["head"].macStyle == (2 * italic + (w == 700)), "macStyle")
    require(font["post"].italicAngle == (-9 if italic else 0), "italic angle")
    expected_metrics = (970, -290, 0)
    require((hhea.ascent, hhea.descent, hhea.lineGap) ==
            (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap) == expected_metrics, "line metrics")
    require((os2.usWinAscent, os2.usWinDescent) == (1220, 320), "Windows metrics")
    require(("fvar" in font) == (weight is None), "unexpected variable/static font")
    if weight is None:
        axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes]
        require(axes == [("wght", 100, 400, 800)], f"weight mapping {axes}")
        instances = [(i.coordinates["wght"], name(i.subfamilyNameID)) for i in font["fvar"].instances]
        require(instances == [(k, style(k, italic)) for k in WEIGHTS], f"named instances {instances}")
    has_cuneiform = not CUNEIFORM_CODES.isdisjoint(actual)
    if has_cuneiform:
        check_cuneiform_tables(font)
    stat = font["STAT"].table
    require([a.AxisTag for a in stat.DesignAxisRecord.Axis] == ["wght", "ital"], "STAT axes")
    require([a.Value for a in stat.AxisValueArray.AxisValue if a.AxisIndex == 0] == ([weight] if weight else list(WEIGHTS)), "STAT weights")
    require([a.Value for a in stat.AxisValueArray.AxisValue if a.AxisIndex == 1] == [int(italic)], "STAT italic")
    if "glyf" in font and weight:
        require("fpgm" in font and "prep" in font, "missing autohinting")
        require(os2.usWeightClass == w and font["head"].flags & 8, "hinting flags")
    font.close()
    for test_weight in [None] if weight else [*WEIGHTS, 375, 625]:
        check_shaping(hb_font, test_weight)
        if has_cuneiform:
            check_cuneiform(hb_font)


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
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--cuneiform", action="store_true", help="require the full Unicode 18 cuneiform repertoire")
    args = parser.parse_args()
    paths = list(files(args.variable_only))
    with TTFont(args.fonts / paths[0][0], lazy=True) as font:
        cmap = set(font.getBestCmap())
    if args.cuneiform:
        require(CUNEIFORM_CODES <= cmap, "Incomplete or missing Unicode 18 cuneiform coverage")
    for rel, italic, weight in paths:
        try:
            check_font(args.fonts / rel, italic, weight, cmap)
            if args.fonts.resolve() == ROOT / "fonts" and weight is None and rel.suffix == ".woff2":
                require((ROOT / "docs/fonts" / rel.name).read_bytes() == (args.fonts / rel).read_bytes(),
                        "specimen font out of date")
        except Exception as error:
            raise RuntimeError(f"{rel}: {error}") from error
    print(f"Passed OTS, metadata, coverage and shaping checks for {len(paths)} fonts ({len(cmap)} codepoints each).")


if __name__ == "__main__":
    main()
