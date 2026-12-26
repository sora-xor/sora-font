"""Make compact Dzongkha variable fonts from the complete Tibetan-script build."""

import argparse
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import uharfbuzz as hb
from fontTools import subset
from fontTools.ttLib import TTFont

from check_dzongkha import check_file
from extensions.dzongkha import STACKS, letters, local_forms
from metadata import variable_name

# Additional conjuncts and long vowels in CLDR locale strings, personal
# names, district names, transliterations and common prayers.
EXTRA = """
ཀཱ ཁཱ གཱ གཱུ གྷུ ངྒ ཅཱ ཇཱ ཊཱ ཊྲ ཌཱ ཎཱ ཏཱ ཐཱ དཱ ནཱ ནྜ ཕཱ ཕྲཱ བཱ
བྱཱ བྲཱ བྷཱ བྷུ བྷྲ བྷྲུ མཱ ཛཱ ཝཱ ཡཱ རཱ ལཱ ཤཱ ཤྲཱ སཱ སཱུ སྭཱ ཧཱ ཨཱ ◌ོཾ
དྨ ཌྲ ཨྱ ཛྲ དྡྷ ཧཱུ
""".split()

# The Tibetan blws lookups combine the short lower tier before adding the
# leading letter. These intermediate forms are required even when they never
# appear individually in shaped output. Dotted circles are for readability.
LOWER = """
◌ཱུ ◌ྐུ ◌ྐྱ ◌ྐྱུ ◌ྐྲ ◌ྐྲུ ◌ྒུ ◌ྒྱ ◌ྒྱུ ◌ྒྲ ◌ྒྲུ ◌ྔུ ◌ྕུ ◌ྗུ ◌ྙཱ ◌ྙུ ◌ྙྱ ◌ྙྲ ◌ྟུ ◌ྠྭ ◌ྡུ
◌ྣུ ◌ྤུ ◌ྤྱ ◌ྤྱུ ◌ྤྲ ◌ྤྲུ ◌ྦུ ◌ྦྱ ◌ྦྱུ ◌ྦྲ ◌ྦྲུ ◌ྨུ ◌ྨྱ ◌ྨྱུ ◌ྨྲ ◌ྨྲུ ◌ྩུ ◌ྩྭ ◌ྫུ ◌ླུ ◌ྷུ
""".split()


def production(text):
    return "uni" + "".join(f"{ord(c):04X}" for c in text.removeprefix("◌"))


def compact(font):
    order = set(font.getGlyphOrder())
    if "fvar" not in font or "uni0F40.dz" not in order or "uni0F400F90" not in order:
        raise ValueError("Start with a complete --dzongkha variable font")
    # Keep all single characters, their short variants and all non-Tibetan
    # features. Only the inventory of unencoded precomposed stacks changes.
    keep = {g for g in order if not re.match(r"uni0F[0-9A-F]{2}0F", g) or g.endswith(".dz")}
    # Only extended contextual rules use the source's empty placeholder.
    keep.discard("dummyMark")
    keep.update(production(s) for s in (*local_forms(), *EXTRA))
    keep.update(production(s) + ".2" for s in LOWER)
    keep.add(production("◌ཱུ") + ".3")
    # The source names the da-wa-u conjunct as an alternate of da-wa-aa.
    keep.add("uni0F510FAD0F71.001")
    if keep - order:
        raise ValueError(f"Missing required stack forms {sorted(keep - order)}")
    cmap = font.getBestCmap().copy()
    options = subset.Options()
    options.layout_closure = False
    options.layout_features = ["*"]
    options.glyph_names = True
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.name_legacy = True
    options.notdef_outline = True
    options.recommended_glyphs = True
    options.passthrough_tables = True
    options.no_subset_tables += ["meta"]
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(glyphs=keep, unicodes=cmap)
    subsetter.subset(font)
    if font.getBestCmap() != cmap:
        raise ValueError("Compact font changed the encoded repertoire")
    font["OS/2"].recalcAvgCharWidth(font)


def check_equivalence(original, reduced):
    """Compare glyph names, advances and placement after glyph IDs change."""
    faces = [hb.Font(hb.Face(path.read_bytes())) for path in (original, reduced)]
    words = set(local_forms()) | {"པདྨ་དགའ་ཚལ་", "ཨྱོན", "ཨེན་ཌྲོའིཌ", "རྫོང་ཁ།"}
    words.update(s + vowel for s in (*letters.LETTERS, *STACKS) for vowel in "ིེོུ")
    words.update(s for s in EXTRA if not s.startswith("◌"))

    def run(face, word, language):
        buf = hb.Buffer()
        buf.add_str(word)
        buf.direction, buf.script, buf.language = "ltr", "Tibt", language
        hb.shape(face, buf)
        return [(face.glyph_to_string(i.codepoint), i.cluster, p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    for weight in (100, 400, 555, 800):
        for face in faces:
            face.set_variations({"wght": weight})
        for lang in ("dz", "dz-BT", "bo"):
            for word in sorted(words):
                if run(faces[0], word, lang) != run(faces[1], word, lang):
                    raise ValueError(f"Compact font changes {word!r} in {lang} at weight {weight}")


def build(source, dest):
    if source.resolve() == dest.resolve():
        raise ValueError("Keep the compact and extended builds in separate folders")
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest) as directory:
        staging = Path(directory)
        for italic in (False, True):
            stem = variable_name(italic)
            ttf = staging / (stem + ".ttf")
            woff = staging / (stem + ".woff2")
            with TTFont(source / "variable" / ttf.name, lazy=True, recalcTimestamp=False) as font:
                compact(font)
                font.save(ttf)
            check_equivalence(source / "variable" / ttf.name, ttf)
            with TTFont(ttf, recalcTimestamp=False) as web:
                web.flavor = "woff2"
                web.save(woff)
            for path in (ttf, woff):
                if path.stat().st_size > 1024 * 1024:
                    raise ValueError(f"Compact font exceeds 1 MiB at {path.name}")
                check_file(path, extended=True)
        for path in staging.iterdir():
            folder = dest / ("variable" if path.suffix == ".ttf" else "woff2")
            folder.mkdir(exist_ok=True)
            path.replace(folder / path.name)
            print(f"Built {folder / path.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.fonts, args.output)
