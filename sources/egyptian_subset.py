"""Make an installable Sora Egyptian subset for an entire document or short inscription."""

import argparse
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

SIGNS = frozenset(range(0x13000, 0x13430)) | frozenset(range(0x13460, 0x143FB))
LIMIT = 1024 * 1024


def coretext_probes(codes):
    """Return the UTF-16 lead units used by the retained Egyptian repertoire."""
    return {0xD800 + ((cp - 0x10000) >> 10) for cp in codes if 0x13000 <= cp <= 0x143FA}


def add_coretext_probes(font):
    """Keep CoreText from falling back at a split UTF-16 surrogate pair."""
    # At the end of a 64-unit buffer CoreText can query the lead unit
    # alone before resolving the complete sign. Answer only in the full
    # desktop cmap, with the same empty, zero-advance placeholder as U+25CC.
    cmap = font["cmap"].getcmap(3, 10).cmap
    cmap.update(dict.fromkeys(coretext_probes(cmap), cmap[0x25CC]))


def remove_coretext_probes(font):
    """Keep the native font-selection entries out of web character maps."""
    cmap = font["cmap"].getcmap(3, 10).cmap
    for unit in coretext_probes(cmap):
        del cmap[unit]


def select(text):
    """Read both Egyptian blocks and reject unsupported signs in the reserved gaps."""
    codes = set(map(ord, text))
    unknown = {cp for cp in codes if 0x13000 <= cp <= 0x143FF and
               cp not in SIGNS and not 0x13430 <= cp <= 0x13455}
    if unknown:
        raise ValueError(f"Unsupported Egyptian character U+{min(unknown):05X}")
    wanted = codes & SIGNS
    if not wanted:
        raise ValueError("Expected at least one Egyptian sign")
    return wanted


def sequences(font, signs):
    """A surviving sign keeps every registered rotation, including the lost signs."""
    return {(cp, vs) for table in font["cmap"].tables if table.format == 14
            for vs, entries in table.uvsDict.items() for cp, _ in entries
            if cp in signs or cp not in SIGNS}


def build(source, signs, *, label="Text"):
    """Keep all other scripts and layout, including the original glyph names."""
    data = source.read_bytes()
    with TTFont(BytesIO(data), lazy=True) as full:
        family = "Sora Egyptian" if "fvar" in full else "Sora Egyptian Cover"
        codes = set(full.getBestCmap())
        if full["name"].getDebugName(1) != family or not SIGNS <= codes or full.flavor:
            raise ValueError("Use a full Sora Egyptian desktop TTF")
        # Pass only scalar values to the subsetter. Recreate the native
        # lookups from the actual retained signs and format controls.
        wanted = (codes - SIGNS - coretext_probes(codes)) | signs
        variants = sequences(full, signs)
    # Keep all scripts, lookups, names and metadata. Restrict only the
    # initial repertoire and let HarfBuzz close it over substitutions.
    request = hb.SubsetInput()
    request.keep_everything()
    request.flags |= (hb.SubsetFlags.NOTDEF_OUTLINE | hb.SubsetFlags.GLYPH_NAMES
                      | hb.SubsetFlags.PASSTHROUGH_UNRECOGNIZED)
    request.unicode_set.clear()
    request.glyph_set.clear()
    request.unicode_set.update(wanted | {vs for _, vs in variants})
    face = hb.subset(hb.Face(data), request)
    with TTFont(BytesIO(face.blob.data), recalcTimestamp=False, recalcBBoxes=False) as font:
        # Subsetting retains the original rounded component bounds. Recompute
        # the global extrema only, avoiding a second rounding of half-units.
        font["maxp"].recalc(font)
        font["hhea"].recalc(font)
        font["OS/2"].recalcAvgCharWidth(font)
        # Distinct family, instance, unique and PostScript names let readers
        # keep the full desktop fonts installed alongside this edition.
        for record in font["name"].names:
            if record.nameID in (1, 4, 16):
                record.string = record.toUnicode().replace(family, family + " " + label)
            elif record.nameID in (3, 6, 25) or record.nameID >= 256:
                ps = family.replace(" ", "")
                record.string = record.toUnicode().replace(ps, ps + label)
        add_coretext_probes(font)
        data = BytesIO()
        font.save(data)
    if data.tell() > LIMIT:
        raise ValueError(f"{len(signs)} signs need {data.tell():,} bytes. "
                         "Use the full font or supply a shorter document.")
    with TTFont(data) as result:
        if (set(result.getBestCmap()) != wanted | coretext_probes(wanted)
                or sequences(result, SIGNS) != variants
                or result["post"].formatType != 2 or result["name"].getDebugName(1) != family + " " + label):
            raise ValueError("Incomplete text subset")
    return data.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path, help="Full upright, italic or cover TTF")
    parser.add_argument("text", type=Path, help="Entire UTF-8 document, including all grouped signs")
    parser.add_argument("-o", "--output", required=True, type=Path, help="New .ttf file")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".ttf":
        parser.error("Choose a new .ttf file")
    try:
        signs = select(args.text.read_text(encoding="utf-8"))
        data = build(args.font, signs)
        with args.output.open("xb") as file:
            file.write(data)
        print(f"Wrote {len(signs)} signs in {len(data):,} bytes to {args.output}")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
