"""Build Sora TC and the rare-character fallback from one Sora core."""

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from extensions import rare_hanzi, traditional_chinese
from metadata import rename_companion

ROOT = Path(__file__).resolve().parent.parent
REVISION = "a4f7cf94edfb9d7ffbdfc4841de276358bd7e0f2"
URL = f"https://raw.githubusercontent.com/adobe-fonts/source-han-sans/{REVISION}/Variable/TTF/SourceHanSansTC-VF.ttf"
SOURCES = {
    URL: "1a273a56aa47250c7af95e461ee0c8236c60d7141e14a37bd18baccb1e851b19",
    "https://www.unicode.org/Public/18.0.0/ucd/Unihan.zip":
        "4c93ea9c1f636451729a840978f1667a53886af37ba854fdcce109721c63d43e",
    **{url: digest for url, digest in rare_hanzi.SOURCES.items() if url.endswith(".ttf")},
}


def traditional_chinese_source():
    return rare_hanzi.source_paths(SOURCES, ROOT / ".build" / "tc")


def repertoires(archive, source):
    """Place the entire traditional variant inventory in the primary face.

    The combined inventory exceeds 65,535 glyphs. The companion covers only
    the remaining Taiwan source references, so ordinary text needs one face.
    """
    with ZipFile(archive) as z:
        variants = z.read("Unihan_Variants.txt").decode().splitlines()
        main = {int(value[2:], 16) for line in variants if "\tkTraditionalVariant\t" in line
                for value in line.split("\t")[2].split()}
        if len(main) != 7291:
            raise ValueError("Unexpected Unicode 18 traditional variant count")
        taiwan = set()
        for line in z.read("Unihan_IRGSources.txt").decode().splitlines():
            if "\tkIRG_TSource\t" in line:
                code, _, reference = line.split("\t")
                cp = int(code[2:], 16)
                taiwan.add(cp)
                if reference.startswith(("T1-", "T2-", "T3-", "T4-")):
                    main.add(cp)
            elif "\tkIRG_HSource\t" in line or "\tkIRG_MSource\t" in line:
                main.add(int(line.split("\t")[0][2:], 16))
        for line in z.read("Unihan_OtherMappings.txt").decode().splitlines():
            if "\tkTaiwanTelegraph\t" in line:
                main.add(int(line.split("\t")[0][2:], 16))
    main -= source.getBestCmap().keys()
    extra = taiwan - source.getBestCmap().keys() - main
    if (len(main), len(extra)) != (4540, 31046):
        raise ValueError(f"Unexpected supplementary counts {len(main)}, {len(extra)}")
    return main, extra


def build_font(base, paths, italic, *, extension=False):
    path, archive, *rare = paths
    font = TTFont(base, recalcTimestamp=False)
    font["meta"].data = {"dlng": "Hant, Latn, Cyrl", "slng": "Hant, Hani, Latn, Cyrl" if extension
                         else "Hant, Hani, Bopo, Latn, Cyrl"}
    family = "Sora TC Ext" if extension else "Sora TC"
    names = font["name"]
    rename_companion(names, family)
    with TTFont(BytesIO(path.read_bytes()), lazy=True) as source:
        main, extra = repertoires(archive, source)
        notices = [names.getDebugName(0)]
        if not extension:
            notices.append(source["name"].getDebugName(0))
        with TTFont(rare[0], lazy=True) as supplement:
            notices.append(supplement["name"].getDebugName(0))
        for key, value in {
            0: "\n".join(notices),
            9: names.getDebugName(9) + ("" if extension else ", Adobe") + ", Plangothic Project",
            10: ("Rare Taiwan ideographs for use alongside Sora TC." if extension else
                 "Sora with Traditional Chinese forms adapted from Source Han Sans TC and Plangothic."),
        }.items():
            names.setName(value, key, 3, 1, 0x409)
        if extension:
            traditional_chinese.extend_rare(font, rare, extra, italic)
        else:
            traditional_chinese.extend(font, source, rare, main, italic)
    return font
