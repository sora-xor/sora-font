"""Build the Sora JP variable fonts from Sora and the Japanese CJK masters."""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

from fontTools.ttLib import TTFont

from extensions import japanese

ROOT = Path(__file__).resolve().parent.parent
REVISION = "f8d157532fbfaeda587e826d4cd5b21a49186f7c"
SOURCE = "NotoSansCJKjp-VF.ttf"
URL = f"https://raw.githubusercontent.com/notofonts/noto-cjk/{REVISION}/Sans/Variable/TTF/{SOURCE}"
DIGEST = "240c9b83bf7b386edbae39995ae7e068ed4583f484d92e4a74c34158b5f27b1a"


def japanese_source():
    path = ROOT / ".build" / "jp" / SOURCE
    if path.exists():
        data = path.read_bytes()
    else:
        print(f"Fetching {SOURCE} from notofonts/noto-cjk", flush=True)
        with urlopen(URL, timeout=90) as response:
            data = response.read()
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError(f"Expected Noto Sans CJK JP 2.004, check {path} and {URL}")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return path


def name_family(font, source):
    names = font["name"]
    for record in names.names:
        if record.nameID in (1, 4, 16):
            record.string = record.toUnicode().replace("Sora", "Sora JP")
        elif record.nameID in (3, 6, 25) or record.nameID >= 256:
            record.string = record.toUnicode().replace("Sora", "SoraJP")
    for key, text in {
        0: names.getDebugName(0) + "\n" + source["name"].getDebugName(0),
        9: names.getDebugName(9) + ", Adobe (Japanese source outlines)",
        10: "Sora JP combines Sora with original hiragana and katakana, and kanji adapted from Noto Sans CJK JP.",
    }.items():
        names.setName(text, key, 3, 1, 0x409)


def build_font(base, source_path, italic):
    # Reopen the completed Sora binary so adding tens of thousands of glyphs
    # cannot alter the core family or its static builds.
    font = TTFont(base, recalcTimestamp=False)
    font["meta"].data = {"dlng": "Jpan, Latn, Cyrl", "slng": "Jpan, Hani, Hira, Kana, Latn, Cyrl"}
    with TTFont(source_path, lazy=True) as source:
        name_family(font, source)
        japanese.extend(font, source, italic)
    return font


def main():
    import argparse
    from jp_metadata import variable_name

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "fonts")
    args = parser.parse_args()
    source = japanese_source()
    for folder in ("variable", "woff2"):
        (args.output / folder).mkdir(parents=True, exist_ok=True)
    for italic in (False, True):
        base = ROOT / "sources/core" / (variable_name(italic) + ".ttf")
        name = variable_name(italic, japanese=True)
        desktop = args.output / "variable" / (name + ".ttf")
        with build_font(base, source, italic) as font:
            font.save(desktop)
        with TTFont(desktop, recalcTimestamp=False) as font:
            font.flavor = "woff2"
            font.save(args.output / "woff2" / (name + ".woff2"))
        print(f"Built {name}", flush=True)


if __name__ == "__main__":
    main()
