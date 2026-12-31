"""Check Vietnamese and attached accents in the Latin and Cyrillic core edition."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unicodedata import normalize

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from check_latin_more import VIETNAMESE, _accents, _ink, _shape

# Letters with a macron below in Achuar, Bongo, Chickasaw, Fur, Nuer, Otomi,
# Secoya, Siona, Tyap, Uduk and Berber text, then Aleut and other accents
# that have no precomposed character.
MACRON_BELOW = ("A Á Â Ǎ B C D E É Ë I Í Ï K L N O Ó P R T U Ú Ü W X Z "
                "a á â ǎ b c d e é ë h i í ï k l n o ó p r t u ú ü w x z").split()
ABOVE = "x̂ X̂ x̌ v̂ V̂ p̃ P̃ q̃ m̂ M̂ B̂ F̂ ạ́ ẹ́ ị́ ọ́ ụ́ ẽ̱".split()
SAMPLES = {"vi": "Tiếng Việt · Đường phố · Nguyễn Thị Hương · Ở ĐÂY · 250.000 ₫", "ale": "x̂adax̂ Ĝĝ X̂"}


def check_shaping(font):
    for lang, text in SAMPLES.items():
        row = _shape(font, text, lang)
        if not all(gid for gid, *_ in row) or row != _shape(font, normalize("NFD", text), lang):
            raise ValueError(f"Missing glyph or inconsistent decomposed shaping for {lang}")
    for char in VIETNAMESE:
        row = _shape(font, normalize("NFD", char))
        if len(row) != 1 or row[0][0] != font.get_nominal_glyph(ord(char)):
            raise ValueError(f"Expected a single precomposed letter for {char}")
    for text in [letter + "\u0331" for letter in MACRON_BELOW] + ABOVE:
        row = _shape(font, normalize("NFD", text))
        if row != _shape(font, normalize("NFC", text)):
            raise ValueError(f"Composed and decomposed {text} differ")
        base, advance, bx, by = row[0]
        letter = font.get_glyph_extents(base)
        if len(row) < 2 or not base:
            raise ValueError(f"Expected a letter and combining mark for {text}")
        for mark, width, dx, dy in row[1:]:
            accent = font.get_glyph_extents(mark)
            center = advance + dx + accent.x_bearing + accent.width / 2
            if not mark or width or not dx or not 0 < center < advance:
                raise ValueError(f"Unattached or off-centre mark for {text}")
            if dy + accent.y_bearing <= 0:
                gap = by + letter.y_bearing + letter.height - dy - accent.y_bearing
            else:
                gap = dy + accent.y_bearing + accent.height - by - letter.y_bearing
            if gap < 14:
                raise ValueError(f"Insufficient accent clearance for {text}: {gap}")


def check(path):
    with TTFont(path) as tt:
        cmap = tt.getBestCmap()
        missing = set(map(ord, VIETNAMESE + "₫\u0302\u0309\u031b\u0323\u0329\u0331")) - set(cmap)
        if missing:
            raise ValueError(f"{path}: missing {' '.join(f'U+{cp:04X}' for cp in sorted(missing))}")
        font = hb.Font(hb.Face(path.read_bytes()))
        weights = range(100, 801, 100) if "fvar" in tt else (tt["OS/2"].usWeightClass,)
        for weight in weights:
            if "fvar" in tt:
                font.set_variations({"wght": weight})
            try:
                check_shaping(font)
                _accents(_ink(tt, cmap, weight), VIETNAMESE)
            except ValueError as error:
                raise ValueError(f"{path.name} at {weight}: {error}") from error
    return f"{path.name}: passed Vietnamese and accent checks at {len(weights)} weight(s)"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", nargs="+", type=Path)
    with ProcessPoolExecutor(max_workers=2) as pool:
        for line in pool.map(check, parser.parse_args().fonts):
            print(line)
