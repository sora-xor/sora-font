"""Check GDEF, advances and invisible glyphs in Sora's multilingual fonts."""

import argparse
from functools import cache
from pathlib import Path

import uharfbuzz as hb
from fontTools import unicodedata
from fontTools.ttLib import TTFont

from extensions.script_sources import SCRIPTS, source

ROOT = Path(__file__).resolve().parent.parent
# Check the encoded glyphs. Mongolian contextual substitutions can consume
# selectors, or display a diagnostic glyph when the sequence is invalid.
# Some other Cf characters, such as U+0600, are visible Arabic annotations.
INVISIBLE = {
    0x061C, *range(0x180B, 0x1810), *range(0x200B, 0x2010),
    *range(0x202A, 0x202F), 0x2060, *range(0x2066, 0x206A),
    *range(0xFE00, 0xFE10), 0xFEFF,
}


def check_circle(tt, cmap, marks):
    """Check encoded attaching marks against the actual base anchor slots."""
    circle = cmap[0x25CC]
    attaching, anchored = set(), set()
    for lookup in tt["GPOS"].table.LookupList.Lookup:
        for subtable in lookup.SubTable:
            if lookup.LookupType == 9:
                subtable = subtable.ExtSubTable
            if not hasattr(subtable, "BaseCoverage"):
                continue
            records = zip(subtable.MarkCoverage.glyphs, subtable.MarkArray.MarkRecord, strict=True)
            classes = {name: record.Class for name, record in records if name in marks}
            attaching.update(classes)
            bases = subtable.BaseCoverage.glyphs
            if circle in bases:
                anchors = subtable.BaseArray.BaseRecord[bases.index(circle)].BaseAnchor
                anchored.update(name for name, index in classes.items() if anchors[index] is not None)
    for cp, glyph in cmap.items():
        if glyph in attaching and glyph not in anchored:
            yield f"U+{cp:04X} {glyph} has no dotted circle anchor"


@cache
def reference(italic):
    """Read the class and zero width of each character in the pinned Noto sources."""
    result = {}
    for tag, (suffix, *_) in SCRIPTS.items():
        font = source("-Italic" if tag == "Grek" and italic else suffix)
        classes = font["GDEF"].table.GlyphClassDef.classDefs
        result[tag] = {cp: (classes.get(name) == 3, font["hmtx"][name][0] == 0)
                       for cp, name in font.getBestCmap().items()}
    return result


def check_adapted(tt, cmap, marks, upstream):
    """Keep the mark behavior of the ten Noto scripts exactly as their designers set it.

    Their shaping rules depend on wide marks and on spacing vowel signs in the
    mark class, so the general rules for Sora's own scripts do not apply.
    """
    for cp, name in cmap.items():
        tag = name.split(".")[0]
        if tag in SCRIPTS:
            actual = name in marks, tt["hmtx"][name][0] == 0
            if actual != upstream[tag].get(cp):
                yield f"U+{cp:04X} {name} differs from Noto Sans in GDEF class or zero width"


def check_font(path, dotted_circle):
    with TTFont(path, lazy=True) as tt:
        cmap = tt.getBestCmap()
        everything = cmap
        classes = tt["GDEF"].table.GlyphClassDef.classDefs
        marks = {g for g, c in classes.items() if c == 3}
        errors = set()
        adapted = {name for name in tt.getGlyphOrder() if name.split(".")[0] in SCRIPTS}
        if adapted:
            errors.update(check_adapted(tt, cmap, marks, reference("Italic" in path.name)))
        cmap = {cp: name for cp, name in cmap.items() if name not in adapted}
        marks -= adapted
        blanks, spacing = set(), set()
        zero = marks | {cmap[cp] for cp in INVISIBLE.intersection(cmap)}
        for cp, name in cmap.items():
            category = unicodedata.category(chr(cp))
            if category in ("Mn", "Me"):
                zero.add(name)
                if name not in marks:
                    errors.add(f"U+{cp:04X} {name} missing from GDEF marks")
            elif not category.startswith("C"):
                if name in marks:
                    errors.add(f"U+{cp:04X} {name} is {category} but classified as a GDEF mark")
                if category not in ("Zl", "Zp"):
                    spacing.add(name)
            if (cp in INVISIBLE or category == "Cc" or
                    (category.startswith("Z") and cp != 0x1680)):
                blanks.add(name)

        if dotted_circle:
            errors.update(check_circle(tt, cmap, marks.intersection(cmap.values())))

        for name in zero:
            if tt["hmtx"][name][0]:
                errors.add(f"{name} has nonzero advance in hmtx")

        font = hb.Font(hb.Face(path.read_bytes()))
        gids = {name: tt.getGlyphID(name) for name in zero | blanks | spacing}
        weights = range(100, 801, 100) if "fvar" in tt else [tt["OS/2"].usWeightClass]
        for weight in weights:
            if "fvar" in tt:
                font.set_variations({"wght": weight})
            for name in zero:
                if font.get_glyph_h_advance(gids[name]) != 0:
                    errors.add(f"{name} has nonzero advance at {weight}")
            for name in spacing:
                if font.get_glyph_h_advance(gids[name]) <= 0:
                    errors.add(f"{name} has no advance at {weight}")
            for name in blanks:
                box = font.get_glyph_extents(gids[name])
                if box and (box.width or box.height):
                    errors.add(f"{name} has ink at {weight}")
            space = font.get_glyph_h_advance(gids[cmap[0x20]])
            if space != font.get_glyph_h_advance(gids[cmap[0xA0]]):
                errors.add(f"Space and no-break space have different advances at {weight}")

        if errors:
            raise ValueError(f"{path}\n" + "\n".join(sorted(errors)))
        checks = f"{len(marks)} GDEF marks and {len(blanks)} blank glyphs"
        if adapted:
            checks += f", {len(everything) - len(cmap)} adapted characters matching Noto Sans"
        if dotted_circle:
            checks += " plus dotted circle anchors"
        print(f"{path.name} passed for {checks} at {len(weights)} weight{'s' if len(weights) > 1 else ''}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--static", action="store_true", help="also check the static TTFs and OTFs")
    parser.add_argument("--dotted-circle", action="store_true", help="also check mark-to-base GPOS anchors")
    args = parser.parse_args()
    paths = [args.fonts / "variable" / name for name in ("Sora[wght].ttf", "Sora-Italic[wght].ttf")]
    if args.static:
        for ext in ("ttf", "otf"):
            files = sorted((args.fonts / ext).glob(f"Sora-*.{ext}"))
            if not files:
                parser.error(f"No static fonts in {args.fonts / ext}")
            paths.extend(files)
    for path in paths:
        check_font(path, args.dotted_circle)


if __name__ == "__main__":
    main()
