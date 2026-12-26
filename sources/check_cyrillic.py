"""Check Cyrillic stress, soft dots and below marks in every shipped Sora format."""

import argparse
from math import radians, tan
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import normalize

import ots
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from check import ROOT, files, glyph_positions, require


# Lock the repertoire independently of the generator, and include any new letters.
EXTENDED = "ѢѣѪѫҐґҒғҔҕҖҗҘҙҚқҜҝҠҡҢңҤҥҪҫҮүҰұҲҳҶҷҸҹҺһӀӉӊӏӐӑӔӕӖӗӘәӜӝӞӟӢӣӤӥӦӧӨөӮӯӰӱӲӳӴӵ"
REQUIRED = set(range(0x400, 0x460)) | set(map(ord, EXTENDED))
ACUTE, GRAVE, COMMA = "\u0301", "\u0300", "\u0326"
SAMPLES = {
    "ru": "молоко́ за́мок замо́к сло́во ещё́ Я́БЛОКО",
    "uk": "І́гор Ки́їв Украї́на Ґа́нок Ґі́лка УКРАЇ́НА",
    "be": "Мо́ва Белару́сь", "bg": "мо́ре И́во", "sr": "р́ђа Ђа́к",
    "tg": "рӯ́з дӯстӣ́", "mn": "Ө́дөр Ү́үл", "kk": "Ә́ке Ү́й",
    "ba": "Башҡо́рт кө́н", "mk": "ѓавол ќерка",
}


def run(font, text, language=None):
    return [(info.codepoint, pos.x_advance, pos.x_offset, pos.y_offset)
            for info, pos in glyph_positions(font, text, language=language)]


def check_words(font):
    for language, sample in SAMPLES.items():
        for word in sample.split():
            marked = run(font, word, language)
            plain = run(font, word.replace(ACUTE, ""), language)
            require(all(g[0] for g in marked), f"missing glyph in {word}")
            require([g[1] for g in marked if g[1]] == [g[1] for g in plain if g[1]],
                    f"accent changes spacing in {word}")
            require(marked == run(font, normalize("NFD", word), language),
                    f"decomposed form differs for {word}")


def check_marks(font, letters, ascent, skew):
    for char in letters:
        plain = run(font, char)
        for accent in (ACUTE, GRAVE, COMMA):
            text = char + accent
            glyphs = run(font, text)
            require(all(g[0] for g in glyphs), f"missing glyph in {text!r}")
            # Г + acute, for instance, should resolve to Ѓ, with no second accent.
            nfc = normalize("NFC", text)
            if len(nfc) == 1:
                require(glyphs == run(font, nfc) and len(glyphs) == 1, f"bad composition of {text!r}")
                continue
            require(len(glyphs) == 2, f"expected two glyphs for {text!r}")
            (base, width, _, by), (mark, advance, dx, dy) = glyphs
            require(advance == 0 and dx < 0, f"unattached mark on {text!r}")
            require(width == plain[0][1], f"changed advance of {text!r}")
            if char in "іј":
                require((base == plain[0][0]) == (accent == COMMA), f"wrong dot in {text!r}")
            nfd = normalize("NFD", text)
            if nfd != text:
                require(glyphs == run(font, nfd), f"decomposed form differs for {text!r}")
            b = font.get_glyph_extents(base)
            m = font.get_glyph_extents(mark)
            require(b and m, f"missing ink in {text!r}")
            top = dy + m.y_bearing
            bottom = top + m.height
            if accent != COMMA:
                require(top <= ascent, f"accent exceeds Windows ascent in {text!r}")
                gap = bottom - by - b.y_bearing
                require(gap > 0, f"accent touches {text!r} (gap {gap})")
                if accent == ACUTE:
                    # Project the mark's centre down the italic axis to mid-stem.
                    mid = 365 if char.isupper() else 267
                    centre = width + dx + m.x_bearing + m.width / 2
                    centre -= skew * ((top + bottom) / 2 - mid)
                    require(0 < centre < width, f"accent falls outside {text!r}")
            elif char in "ЏџуфђјўҔҕҖҗҘҙҪҫүұӉӊӯӱӳ":
                # Other descenders sit to one side, leaving room at the baseline.
                require(top < by + b.y_bearing + b.height, f"comma touches descender in {text!r}")


def check_file(path, weight):
    with TTFont(path, lazy=True) as tt:
        codes = set(tt.getBestCmap())
        require(REQUIRED <= codes, "missing Cyrillic letters " + "".join(map(chr, sorted(REQUIRED - codes))))
        letters = [chr(c) for c in sorted(codes) if 0x400 <= c < 0x530 and chr(c).isalpha()]
        ascent = tt["OS/2"].usWinAscent
        skew = tan(radians(-tt["post"].italicAngle))
    if path.suffix == ".woff2":
        with TemporaryDirectory() as tmp:
            unpacked = Path(tmp) / "font.ttf"
            result = ots.sanitize(str(path), str(unpacked), capture_output=True)
            require(result.returncode == 0, result.stderr.decode(errors="replace"))
            data = unpacked.read_bytes()
    else:
        data = path.read_bytes()
    font = hb.Font(hb.Face(data))
    weights = [weight] if weight else range(100, 801, 10)
    for w in weights:
        if not weight:
            font.set_variations({"wght": w})
        try:
            check_marks(font, letters, ascent, skew)
            check_words(font)
        except ValueError as error:
            raise ValueError(f"{path} at {w}: {error}") from error
    return len(letters) * len(weights) * 3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    faces = list(files(args.variable_only))
    count = sum(check_file(args.fonts / rel, weight) for rel, _, weight in faces)
    print(f"Passed {count:,} Cyrillic accent and comma checks across {len(faces)} files.")


if __name__ == "__main__":
    main()
