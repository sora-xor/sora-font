"""Check compiled Sora Latin coverage, tone shaping and joins at each named weight."""

import argparse
from io import BytesIO
from pathlib import Path
from unicodedata import normalize

import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont

VIETNAMESE = "ĂăÂâĐđÊêÔôƠơƯư" + "".join(map(chr, range(0x1EA0, 0x1EFA)))
CARONS = "ǏǐǑǒ"
AFRICAN = "ƁƆƊƐƘƙƝƟƳƴǸǹɓɔɗɛɲɵḾḿṄṅṢṣẸẹỊịỌọỤụŊŋ" + CARONS
MARKS = "\u0300\u0301\u0302\u0303\u0306\u0307\u0309\u030c\u031b\u0323\u0329"
REQUIRED = set(map(ord, VIETNAMESE + AFRICAN + MARKS + "ƏəĤĥ"))
SAMPLES = {
    "vi": "Tiếng Việt · Đường phố · Nguyễn Thị Hương · Ở ĐÂY",
    "az": "Azərbaycan dili · Əli · ıİ · Çç Ğğ Öö Şş Üü",
    "ha": "Ƙasar Hausa · Ɓangare · ɗaya · ƴaƴa",
    "yo": "Èdè Yorùbá · Ẹ káàárọ̀ · ṣé · wọn · ǐ Ǐ ǒ Ǒ ǒ̩ Ǒ̩",
    "ig": "Asụsụ Igbo · Ụlọ · ị́ · ṅ · Ɵ ɵ",
    "eo": "Ĉĉ Ĝĝ Ĥĥ Ĵĵ Ŝŝ Ŭŭ",
}


def _shape(font, text, language=None, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    if language:
        buf.language = language
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)]


def check_latin_more(font):
    """Run normalization and positioning checks on one HarfBuzz font instance."""
    for lang, text in SAMPLES.items():
        row = _shape(font, text, lang)
        if not all(gid for gid, *_ in row) or row != _shape(font, normalize("NFD", text), lang):
            raise ValueError(f"Missing glyph or inconsistent decomposed shaping for {lang}: {text}")
    for char in dict.fromkeys(VIETNAMESE + AFRICAN + "Ĥĥ"):
        normalized = normalize("NFD", char)
        glyphs = _shape(font, normalized)
        if len(glyphs) != 1 or glyphs[0][0] != font.get_nominal_glyph(ord(char)):
            raise ValueError(f"Expected a single precomposed letter for {char}")
        if normalized[0] in "Iu" and len(normalized) > 1:
            alt = _shape(font, char, salt=True)
            if alt == glyphs or alt != _shape(font, normalized, ss01=True):
                raise ValueError(f"Missing stylistic alternate for {char}")

    for text in ("ǒ̩", "Ǒ̩", "Ɵ́", "ɵ̀", "Ɵ̣", "ɵ̣",
                 "Ẹ́", "ẹ̀", "ọ́", "Ọ̀", "ị́", "Ị̀", "Ụ̃", "ụ̀", "ɛ́", "Ɔ̀", "ɓ́",
                 "Ɓ́", "Ɗ́", "Ƙ́", "ɲ́", "Ə́", "ə́", "M̩", "m̩", "n̩", "N̩", "m̉", "ṃ"):
        row = _shape(font, text)
        if len(row) != 2:
            raise ValueError(f"Expected a letter and combining mark for {text}")
        (base, advance, bx, by), (mark, width, dx, dy) = row
        if not (base and mark and width == 0 and dx < 0):
            raise ValueError(f"Unattached mark for {text}")
        if text[0] == "ị" and base == font.get_nominal_glyph(ord("ị")):
            raise ValueError("Retained the dot above in ị with another tone")
        letter = font.get_glyph_extents(base)
        accent = font.get_glyph_extents(mark)
        center = advance + dx + accent.x_bearing + accent.width / 2
        if not min(0, bx + letter.x_bearing) < center < max(advance, bx + letter.x_bearing + letter.width):
            raise ValueError(f"Off-centre mark for {text}")
        if text[-1] in "\u0329\u0323":
            gap = by + letter.y_bearing + letter.height - dy - accent.y_bearing
        else:
            gap = dy + accent.y_bearing + accent.height - by - letter.y_bearing
        if gap < 14:
            raise ValueError(f"Insufficient accent clearance for {text}: {gap}")


def _outlines(tt, cmap, weight):
    """Measure connected ink after merging overlaps, for both TTF and CFF."""
    contours = _ink(tt, cmap, weight)
    for ch in "ƏəƁƊƘƙƝɲƳƴɓɗƆɔƐɛƟɵ":
        count = 3 if ch in "ƁƟɵ" else 2 if ch in "ƏəƊɓɗ" else 1
        if len(contours(ch)) != count:
            raise ValueError(f"Broken hook, closed counter or detached stroke on {ch}")
    _accents(contours, VIETNAMESE + CARONS)


def _ink(tt, cmap, weight):
    glyphs = tt.getGlyphSet(location={"wght": weight} if "fvar" in tt else None)

    def contours(char):
        path = pathops.Path()
        glyphs[cmap[ord(char)]].draw(path.getPen(glyphs))
        path.simplify()
        # Ignore only rounding specks smaller than the area of a design unit.
        return [part for part in path.contours if part.area > 1]

    return contours


def _accents(contours, letters):
    for char in letters:
        base, *marks = normalize("NFD", char)
        if not marks:
            continue
        # Horn joins the bowl/stem. Other marks remain disjoint. An above
        # accent on lowercase i replaces its dot, while a dot below keeps it.
        model = "ı" if base == "i" and marks != ["\u0323"] else base
        expected = len(contours(model)) + len(marks) - marks.count("\u031b")
        parts = contours(char)
        if len(parts) != expected:
            raise ValueError(f"Collision or disconnected horn on {char}")
        if char in CARONS:
            accent = max(parts, key=lambda c: c.bounds[3])
            if accent.bounds[1] - max(c.bounds[3] for c in contours(model)) < 28:
                raise ValueError(f"Insufficient caron clearance on {char}")
        if len(marks) == 2 and marks[0] in "\u0302\u0306":
            low, high = sorted((c.bounds for c in parts), key=lambda box: box[3])[-2:]
            if high[1] - low[3] < 28:
                raise ValueError(f"Insufficient space between stacked accents on {char}")


def check(path):
    with TTFont(path) as tt:
        cmap = tt.getBestCmap()
        missing = REQUIRED.difference(cmap)
        if missing:
            raise ValueError(f"{path}: missing {''.join(map(chr, sorted(missing)))}")
        classes = tt["GDEF"].table.GlyphClassDef.classDefs
        for mark in MARKS:
            name = cmap[ord(mark)]
            if tt["hmtx"][name][0] or classes.get(name) != 3:
                raise ValueError(f"{path}: U+{ord(mark):04X} must be a zero-width mark")
        if tt.flavor:
            tt.flavor = None
            stream = BytesIO()
            tt.save(stream)
            data = stream.getvalue()
        else:
            data = path.read_bytes()
        font = hb.Font(hb.Face(data))
        weights = range(100, 801, 100) if "fvar" in tt else (tt["OS/2"].usWeightClass,)
        for weight in weights:
            if "fvar" in tt:
                font.set_variations({"wght": weight})
            try:
                check_latin_more(font)
                _outlines(tt, cmap, weight)
            except ValueError as exc:
                raise ValueError(f"{path.name} at {weight}: {exc}") from exc
        print(f"{path.name}: passed Latin checks at {len(weights)} weight(s)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", nargs="+", type=Path)
    for filename in parser.parse_args().fonts:
        check(filename)
