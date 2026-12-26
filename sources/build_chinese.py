"""Build Sora SC with mainland glyph forms and Sora's own Pinyin letters."""

from io import BytesIO

from fontTools.ttLib import TTFont

from extensions import rare_hanzi, simplified_chinese
from metadata import rename_companion

REVISION = "6c709ca72d3d7c46ab42ebecc1a26e7d69595a37"
SOURCE = "SourceHanSansSC-VF.ttf"
URL = f"https://raw.githubusercontent.com/adobe-fonts/source-han-sans/{REVISION}/Variable/TTF/{SOURCE}"
DIGEST = "68f866374d8ff04d2103c5b2907f1cab2dbec91ac0fb6ad0b801c6db0c1faa80"


def chinese_source():
    path, = rare_hanzi.source_paths({URL: DIGEST})
    return path, rare_hanzi.source_paths()


def name_family(font, source):
    names = font["name"]
    rename_companion(names, "Sora SC")
    for key, value in {
        0: names.getDebugName(0) + "\n" + source["name"].getDebugName(0)
           + "\nCopyright (c) 2024 by Fitzgerald P. Köeingsegg. All rights reserved.",
        9: names.getDebugName(9) + ", Adobe and the Plangothic Project (Chinese source outlines)",
        10: "Sora SC combines Sora and original Hanzi with forms adapted from Source Han Sans SC and Plangothic.",
    }.items():
        names.setName(value, key, 3, 1, 0x409)
    font["meta"].data = {"dlng": "Hans, Latn, Cyrl", "slng": "Hans, Hani, Bopo, Latn, Cyrl"}


def build_font(base, paths, italic):
    path, rare = paths
    font = TTFont(base, recalcTimestamp=False)
    with TTFont(BytesIO(path.read_bytes()), lazy=True) as source:
        name_family(font, source)
        simplified_chinese.extend(font, source, rare, italic)
    return font
