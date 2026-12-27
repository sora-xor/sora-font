"""Add Egyptian signs and their layout to a Sora TrueType font."""

from copy import copy
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

from egyptian_subset import add_coretext_probes
from extensions import (
    egyptian,
    egyptian_bars,
    egyptian_birds,
    egyptian_cleanup,
    egyptian_controls,
    egyptian_cover,
    egyptian_deltas,
    egyptian_latin,
    egyptian_layout,
    egyptian_signs,
)
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates, flagOverlapSimple
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from metadata import rename_companion

ROOT = Path(__file__).resolve().parent.parent
SOURCE = "UniHieroglyphica.ttf"
REVISION = "9375eba4e2b626658e57e3a526118b8225c0581e"
URL = ("https://raw.githubusercontent.com/thesaurus-linguae-aegyptiae/"
       f"unihieroglyphica/{REVISION}/font_files/{SOURCE}")
DIGEST = "ad60bb2f469697837b556388d47b500a21d866370a49a8be770b206108aaf664"
COPYRIGHT = ('Copyright (c) 2011-2025, Regents of the University of California, '
             'with Reserved Font Name "UniHieroglyphica".')


def egyptian_source():
    path = ROOT / ".build" / "egyptian" / SOURCE
    if path.exists():
        data = path.read_bytes()
    else:
        with urlopen(URL, timeout=90) as response:
            data = response.read()
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError(f"Expected UniHieroglyphica 19.000, check {path} and {URL}")
    if not path.exists():
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
    return path


def finish_desktop(font):
    """Version the Egyptian families independently of their Latin sources."""
    version = "2.101"
    font["head"].fontRevision = float(version)
    for record in font["name"].names:
        if record.nameID == 3:
            record.string = version + ";" + record.toUnicode().split(";", 1)[1]
        elif record.nameID == 5:
            record.string = "Version " + version
    add_coretext_probes(font)


def name_family(font):
    names = font["name"]
    # The cover uses Sora 2.000's Latin metrics. Keep it separately installable
    # alongside the current variable family, including its named Bold instance.
    family = "Sora Egyptian" if "fvar" in font else "Sora Egyptian Cover"
    rename_companion(names, family)
    names.setName(names.getDebugName(0) + "\n" + COPYRIGHT, 0, 3, 1, 0x409)
    names.setName("Sora with original Egyptian signs and outlines adapted from "
                  "UniHieroglyphica by Michel Suignard and contributors.", 10, 3, 1, 0x409)
    if "meta" not in font:
        font["meta"] = newTable("meta")
    scripts = "Egyp, " + font["meta"].data.get("slng", "Latn")
    font["meta"].data.update(dlng=scripts, slng=scripts)


def name_glyphs(font):
    """Keep the Unicode stem of every variant in its PostScript glyph name.

    Compact suffixes distinguish the four sizes, with uppercase for their
    reflected counterparts. AGL readers recover the same character by
    dropping the suffix, even for an unencoded contextual form.
    """
    table = font["post"]
    table.formatType = 2.0
    table.extraNames = []
    table.mapping = {}
    sizes = {"cell": "c", "row": "r", "half": "h", "third": "t"}
    for name in font.getGlyphOrder():
        if not name.startswith("u1") or "." not in name:
            continue
        root, *suffixes = name.split(".")
        if suffixes[-1] in sizes:
            size = sizes[suffixes.pop()]
            if suffixes and suffixes[-1] == "mirror":
                suffixes.pop()
                size = size.upper()
            suffixes.append(size)
        elif suffixes[-1] == "mirror":
            suffixes[-1] = "m"
        table.mapping[name] = ".".join([root, *suffixes])


def original(cp):
    if chr(cp) in "𓅓𓄿𓅱":
        drawings = [egyptian_birds.draw(cp, weight) for weight in egyptian.MASTERS]
    else:
        first = egyptian_signs.Sign(100).glyph(chr(cp))
        if first is None:
            return None
        drawings = [first] + [egyptian_signs.Sign(w).glyph(chr(cp)) for w in (400, 800)]
    regular, width = drawings[1]
    for glyph, advance in drawings:
        if (glyph.endPtsOfContours != regular.endPtsOfContours or glyph.flags != regular.flags
                or advance != width):
            raise ValueError(f"Incompatible masters for U+{cp:X}")
    return regular, [glyph.coordinates for glyph, _ in drawings], width


# Thin counters and cross-hatching that require more explicit weight
# deltas in at least one orientation. Use the same tolerance on both sides.
PRECISE = frozenset({
    0x131B1, 0x131B6, 0x13209, 0x13269, 0x13295, 0x132BC, 0x132C0, 0x13302, 0x1331E,
    0x1334D, 0x13356, 0x1335D, 0x13661, 0x1390F, 0x13A23, 0x13A25, 0x13A26, 0x13A29,
    0x13A2D, 0x13A2E, 0x13B83, 0x13D98, 0x13DAC, 0x13DBD, 0x13E25, 0x13E45, 0x13E5A,
    0x13E7A, 0x13E83, 0x13EB6, 0x13FA6, 0x14015, 0x14027, 0x1407F, 0x14080, 0x14081,
    0x14084, 0x14085, 0x1408A, 0x1408F, 0x140FD, 0x14104, 0x14105, 0x1410A, 0x14126,
    0x14129, 0x14135, 0x14136, 0x14139, 0x14156, 0x1418E, 0x141CA, 0x141CB, 0x141CD,
    0x141CE, 0x141D8, 0x141D9, 0x141DA, 0x141E2, 0x14206, 0x14209, 0x14211, 0x1421F,
    0x14235, 0x14236, 0x14239, 0x1423B, 0x1423E, 0x14240, 0x1428B, 0x142BD, 0x142C3,
    0x142C7, 0x142CF, 0x142D0, 0x142DC, 0x142EE, 0x1431A, 0x14322, 0x1438B,
})


def drawings(source):
    """Read only encoded signs, excluding the reference font's private glyphs and controls."""
    cmap = source.getBestCmap()
    for cp in egyptian.SIGNS:
        drawing = original(cp)
        if drawing is not None:
            yield cp, drawing, True, False
        else:
            glyph = source["glyf"][cmap[cp]]
            masters, advance, compact = egyptian.fit(glyph, cp)
            yield cp, (glyph, masters, advance), False, compact and cp not in PRECISE


def reflected(drawing):
    """Mirror in upright design space and restore the original contour winding."""
    glyph, masters, advance = drawing
    result = copy(glyph)
    order = []
    first = 0
    for end in glyph.endPtsOfContours:
        order.append(first)
        order.extend(range(end, first, -1))
        first = end + 1
    result.flags = bytearray(glyph.flags[i] for i in order)
    reflected_masters = [GlyphCoordinates((advance - coords[i][0], coords[i][1]) for i in order)
                         for coords in masters]
    return result, reflected_masters, advance


def prepare(drawing, italic, hand_drawn, compact, *, codepoint=None):
    """Fit the three masters once in the output orientation."""
    glyph, masters, _ = drawing
    if italic:
        for points in masters:
            points.transform(((1, 0), (egyptian.SKEW, 1)))
            points.translate((-365 * egyptian.SKEW, 0))
            points.toInt()

    # Only the overlapping, hand-drawn components need supersampling. The
    # fitted paths were unioned before weighting. Setting OVERLAP_SIMPLE on
    # these too can exhaust the FreeType 2.12 raster pool at large sizes.
    # Rotations start as shallow copies. Isolate flags before alignment
    # changes a quadratic endpoint on one particular orientation.
    glyph.flags = bytearray(glyph.flags)
    glyph.flags[0] &= ~flagOverlapSimple
    touched = None
    if hand_drawn:
        glyph.flags[0] |= flagOverlapSimple
    else:
        required = egyptian_bars.align(glyph, masters, codepoint=codepoint)
        if compact or len(glyph.flags) > 64:
            # Preserve extra precision on visually sensitive figures. Keep
            # the endpoints of long bars explicit across the weight axis.
            masters, touched = egyptian_deltas.sparsify(
                glyph, masters, 4.2 if compact else 1.5, required=required)
    return egyptian_cleanup.clean(glyph, masters, touched)


def instance(drawing, italic, weight, variable, hand_drawn, compact=True, *, codepoint=None):
    """Generate the same effective master positions for static and variable output."""
    glyph, _, advance = drawing
    masters, touched = prepare(drawing, italic, hand_drawn, compact, codepoint=codepoint)
    thin, regular, bold = masters
    glyph.coordinates = regular
    changes = []
    if variable:
        for peak, other in ((-1, thin), (1, bold)):
            region = {"wght": (min(0, peak), peak, max(0, peak))}
            delta = list(other - regular)
            if touched is None:
                values = delta + [(0, 0)] * 4
            else:
                values = [d if i in touched else None for i, d in enumerate(delta)] + [None] * 4
            changes.append(TupleVariation(region, values))
    elif weight != 400:
        delta = (bold if weight > 400 else thin) - regular
        delta *= (weight - 400) / (400 if weight > 400 else -300)
        glyph.coordinates = regular + delta
        glyph.coordinates.toInt()
    return glyph, advance, changes


def extend(font, source_path, italic):
    if font["head"].unitsPerEm != 1000 or font["name"].getDebugName(1) != "Sora":
        raise ValueError("Expected an unextended Sora font with a 1000-unit em")
    glyf, hmtx = font["glyf"], font["hmtx"]
    gvar = font["gvar"].variations if "gvar" in font else None
    weight = font["OS/2"].usWeightClass
    # The original TrueType phantom points retain Sora's variable advances.
    # Don't extrapolate HVAR's final width adjustment to fixed-width signs.
    if "HVAR" in font:
        del font["HVAR"]
    if "DSIG" in font:
        del font["DSIG"]

    if gvar is None:
        egyptian_cover.normalize(font)
    egyptian_latin.add_transliteration(font)
    cmap = font.getBestCmap().copy()
    uvs = []
    angles = egyptian_controls.alternates()
    envelopes = {}

    def add(cp, glyph, advance, changes, selector=None):
        name = f"u{cp:05X}"
        if selector is not None:
            name += f".vs{selector - 0xFE00 + 1}"
            uvs.append((cp, selector, name))
        else:
            cmap[cp] = name
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        hmtx[name] = advance, glyph.xMin
        if gvar is not None:
            gvar[name] = changes
        return name

    mirrors = {}

    def add_sign(cp, drawing, hand_drawn, compact, selector=None):
        _, masters, advance = drawing
        bounds = [coords.calcBounds() for coords in masters]
        height = 2 * max(max(365 - b[1], b[3] - 365) for b in bounds)
        mirrored = reflected(drawing)
        glyph, _, changes = instance(drawing, italic, weight, gvar is not None, hand_drawn, compact, codepoint=cp)
        name = add(cp, glyph, advance, changes, selector)
        envelopes[name] = height
        mirrors[name] = instance(mirrored, italic, weight, gvar is not None, hand_drawn, compact, codepoint=cp)

    with TTFont(source_path) as source:
        for cp, drawing, hand_drawn, compact in drawings(source):
            # Draw all variants before add_sign modifies the upright master.
            for selector, angle in angles.get(cp, ()):
                add_sign(cp, egyptian_controls.rotated(drawing, angle),
                         hand_drawn, compact, selector)
            add_sign(cp, drawing, hand_drawn, compact)

    for cp in range(0x13430, 0x13456):
        glyph, width = egyptian_controls.control(cp)
        name = add(cp, glyph, width, [])
        if 0x13441 <= cp <= 0x13446:
            envelopes[name] = max(1, glyph.yMax - glyph.yMin)
        if 0x13443 <= cp <= 0x13446:
            glyph, width = egyptian_controls.control(cp, expanded=True)
            name = add(cp, glyph, width, [], 0xFE00)
            envelopes[name] = glyph.yMax - glyph.yMin
    # Keep both ranges contiguous so GSUB can represent the mirrors as
    # a single constant offset. Blanks and lost signs are already symmetric.
    for name in envelopes:
        mirror = name + ".mirror"
        glyph, width, changes = mirrors.pop(name, (glyf[name], hmtx[name][0], []))
        glyph.recalcBounds(glyf)
        glyf[mirror] = glyph
        hmtx[mirror] = width, glyph.xMin
        if gvar is not None:
            gvar[mirror] = changes
    font.setGlyphOrder(glyf.glyphOrder)
    FontBuilder(font=font).setupCharacterMap(cmap, uvs)
    egyptian_layout.add_layout(font, italic, envelopes)
    name_glyphs(font)
    font["OS/2"].recalcUnicodeRanges(font)
    font["OS/2"].recalcAvgCharWidth(font)
    font["OS/2"].usLastCharIndex = 0xFFFF
    name_family(font)
    finish_desktop(font)
    # Each added outline already carries its bounds. Avoid expanding every
    # complex figure another eight times when serializing the composites.
    font["maxp"].recalc(font)
    font["hhea"].recalc(font)
    font.recalcBBoxes = False


def build_cover(output):
    """Regenerate the static cover faces from the exact original Latin revision."""
    from io import BytesIO
    from subprocess import check_output

    revision = "7f9a9c5d0ccd1c099cfac420aa27133df1c5fdc4"
    source = egyptian_source()
    output.mkdir(parents=True, exist_ok=True)
    for name in ("Sora-Regular.ttf", "Sora-Bold.ttf"):
        base = check_output(["git", "show", f"{revision}:fonts/ttf/{name}"], cwd=ROOT)
        with TTFont(BytesIO(base), recalcTimestamp=False) as font:
            extend(font, source, italic=False)
            font.save(output / name)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cover", type=Path, required=True, help="directory for the two static faces")
    build_cover(parser.parse_args().cover)
