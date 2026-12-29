"""Fit Japanese outlines to Sora's 1000-unit grid and three weight masters."""

from copy import copy
from math import radians, tan
from unicodedata import normalize

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation

from . import sora_kana
from .japanese_layout import add_features

WEIGHTS = (100, 400, 800)
SLANT = tan(radians(9))
# Normalized positions on the source's single Thin-to-Black outline axis.
HAN = (0, .40, .84)
REGIONS = ({"wght": (-1, -1, 0)}, {"wght": (0, 1, 1)})
LIST_SYMBOLS = frozenset(range(0x2460, 0x2474)) | frozenset(map(ord, "←↑→↓○●◎△▲▽▼□■◇◆★☆‥≠∞"))


def japanese_codepoint(c):
    return (0x2E80 <= c <= 0x30FF or 0x31F0 <= c <= 0x9FFF
            or 0xF900 <= c <= 0xFAFF or 0xFF01 <= c <= 0xFF9F
            or 0xFFE0 <= c <= 0xFFE6 or 0x20000 <= c <= 0x323AF
            or c in (0x2015, 0x2016, 0x203B, 0x2103, 0x2116, 0x2121))


def japanese_repertoire(source, *, expanded=False):
    """Retain the Japanese cmap, including variation sequences used in names."""
    cmap = {c: g for c, g in source.getBestCmap().items()
            if japanese_codepoint(c) or (expanded and c in LIST_SYMBOLS)}
    selectors = next(t.uvsDict for t in source["cmap"].tables if t.format == 14)
    uvs = [(c, sel, g) for sel, rows in selectors.items() for c, g in rows if c in cmap]
    # Adobe-Japan1 CID 19130 gained its own code point in Unicode 15.
    # https://www.unicode.org/ivd/data/2022-09-13/IVD_Sequences.txt
    cmap[0x31350] = dict(selectors[0xE0100])[0x793A]
    uvs.append((0x31350, 0xE0100, None))
    return cmap, uvs


def source_layout(source, names):
    """Extract kana combinations, vertical forms and Japanese historical forms."""
    table = source["GSUB"].table
    ccmp = {}
    singles = {tag: {} for tag in ("vrt2", "jp78", "jp83", "jp90")}
    for tag in ("ccmp", *singles):
        feature = next(r.Feature for r in table.FeatureList.FeatureRecord if r.FeatureTag == tag)
        for index in feature.LookupListIndex:
            for sub in table.LookupList.Lookup[index].SubTable:
                if tag == "ccmp":
                    for first, ligs in getattr(sub, "ligatures", {}).items():
                        for lig in ligs:
                            parts = (first, *lig.Component)
                            if names.issuperset(parts):
                                ccmp[parts] = lig.LigGlyph
                else:
                    singles[tag].update((a, b) for a, b in sub.mapping.items() if a in names and a != b)
    return ccmp, singles.pop("vrt2"), singles


def variations(glyph, thin, bold):
    """Two relative outline deltas around Regular, with fixed phantom points."""
    regular = glyph.coordinates[:]
    result = []
    for region, points in zip(REGIONS, (thin, bold)):
        delta = [(x - a, y - b) for (x, y), (a, b) in zip(points, regular, strict=True)]
        result.append(TupleVariation(region, delta + [(0, 0)] * 4))
    return result


def kana_masters(char, skew, *, half=False, vertical=False):
    outlines = [sora_kana.draw(char, weight, half=half, vertical=vertical) for weight in WEIGHTS]
    for glyph in outlines:
        if glyph.endPtsOfContours != outlines[1].endPtsOfContours or glyph.flags != outlines[1].flags:
            raise ValueError(f"Incompatible kana masters for {char}")
        if skew:
            glyph.coordinates = GlyphCoordinates((round(x + skew * (y - 365)), y)
                                                 for x, y in glyph.coordinates)
    thin, regular, bold = outlines
    return regular, variations(regular, thin.coordinates, bold.coordinates)


def fit(source, name, width, skew, *, positions=HAN, scale=(.97, .925)):
    """Rebase a two-master CJK drawing onto Sora's centered weight axis."""
    glyph = copy(source["glyf"][name])
    if glyph.numberOfContours == 0:
        return glyph, []
    if glyph.isComposite():
        raise ValueError(f"Expected a simple CJK outline for {name}")
    points = glyph.coordinates[:]
    tuples = source["gvar"].variations[name]
    if tuples:
        if len(tuples) != 1 or tuples[0].axes != REGIONS[1]:
            raise ValueError(f"Unexpected CJK variation model for {name}")
        var = tuples[0]
        # Recover omitted deltas before transforming. The four extra entries
        # are metric points, which do not affect contour interpolation.
        var.calcInferredDeltas(points + [(0, 0)] * 4, glyph.endPtsOfContours)
        deltas = var.coordinates[:-4]
    else:
        deltas = [(0, 0)] * len(points)

    # Keep the counters wide, shorten the body slightly, and put the optical
    # center on the midline of Sora's capitals. Marks sit on the preceding em.
    center = width / 2 if width else -500
    sx, sy = scale
    x_shift = center * (1 - sx)

    def master(position):
        out = []
        for (x, y), (dx, dy) in zip(points, deltas, strict=True):
            v = (y + position * dy - 380) * sy
            out.append((round((x + position * dx) * sx + x_shift + skew * v), round(365 + v)))
        return out

    glyph.coordinates = GlyphCoordinates(master(positions[1]))
    changes = variations(glyph, master(positions[0]), master(positions[2])) if tuples else []
    return glyph, changes


def full_alphanumeric(sets, name):
    """Center Sora's own letters, figures and punctuation on the ideographic grid."""
    masters = []
    for glyphs in sets:
        # A colon or semicolon can be made of components. Resolve them at
        # this weight before centering or constructing point deltas.
        drawing = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(drawing)
        pen = TTGlyphPen(glyphs)
        drawing.replay(pen)
        glyph = pen.glyph()
        glyph.coordinates.translate((round((1000 - glyphs[name].width) / 2), 0))
        masters.append(glyph)
    thin, regular, bold = masters
    return regular, variations(regular, thin.coordinates, bold.coordinates)


def width_maps(cmap, combinations):
    full, pairs = {}, {}
    # Isolated voicing marks expand to spacing marks. When a pair has a
    # precomposed form (e.g. ｶﾞ), substitute that glyph as a unit instead.
    spacing = {"ﾞ": "゛", "ﾟ": "゜"}
    for c in range(0xFF61, 0xFFA0):
        base = chr(c)
        full[cmap[c]] = cmap[ord(spacing.get(base, normalize("NFKC", base)))]
        for mark in "ﾞﾟ":
            combined = normalize("NFKC", base + mark)
            if len(combined) == 1:
                pairs[cmap[c], cmap[ord(mark)]] = cmap[ord(combined)]
            else:
                # JIS also has pairs without an NFC code point, e.g. ｶﾟ.
                # ccmp precedes fwid, so explicitly use its single-cell result.
                parts = tuple(cmap[ord(ch)] for ch in combined)
                if parts in combinations:
                    pairs[cmap[c], cmap[ord(mark)]] = combinations[parts]
    return full, pairs


def full_width_ligatures(font, full):
    """Expand earlier Latin ligatures to individual full-em cells in fwid."""
    table = font["GSUB"].table
    expansions = {}
    for feature in table.FeatureList.FeatureRecord:
        if feature.FeatureTag not in ("liga", "dlig"):
            continue
        for index in feature.Feature.LookupListIndex:
            for sub in table.LookupList.Lookup[index].SubTable:
                for first, ligatures in getattr(sub, "ligatures", {}).items():
                    for lig in ligatures:
                        parts = (first, *lig.Component)
                        if all(g in full for g in parts):
                            expansions[lig.LigGlyph] = [full[g] for g in parts]
    return expansions


def extend(font, source, italic, *, expanded=False):
    """Add the Japanese repertoire to a freshly built Sora variable TTF."""
    if font["head"].unitsPerEm != 1000 or source["head"].unitsPerEm != 1000:
        raise ValueError("Expected 1000 units per em")
    skew = SLANT if italic else 0
    fb = FontBuilder(font=font)
    latin = font.getBestCmap()
    sets = [font.getGlyphSet(location={"wght": weight}) for weight in WEIGHTS]
    cmap, uvs = japanese_repertoire(source, expanded=expanded)
    names = set(cmap.values())
    ccmp, vertical, history = source_layout(source, names)
    # The horizontal two- and three-em dash ligatures have no vertical
    # alternates. Keep each dash individually rotatable in vertical text.
    ccmp = {seq: out for seq, out in ccmp.items() if seq[0] != cmap[0x2015]}
    chars = {g: chr(c) for c, g in cmap.items()}
    # Use the same original drawings for the unencoded JIS combinations
    # (such as か + handakuten) and for vertical glyphs selected by GSUB.
    drawings = {name: char for name, char in chars.items() if sora_kana.is_kana(char)}
    for parts, name in ccmp.items():
        if parts[0] in drawings:
            drawings[name] = "".join(chars[g] for g in parts)
    upright = {out: drawings[g] for g, out in vertical.items() if g in drawings}
    # Include the unencoded alternates reachable from the cmap and layout.
    names.update(g for _, _, g in uvs if g)
    names.update(ccmp.values(), vertical.values(), *(m.values() for m in history.values()))
    order = sorted(names, key=source.getGlyphID)
    # These supplementary letters have no corresponding glyph ID in the
    # kanji source. Add the Sora outlines directly in code-point order.
    for char in sora_kana.SUPPLEMENT:
        name = f"u{ord(char):X}"
        cmap[ord(char)] = name
        drawings[name] = char
        order.append(name)
        if char in sora_kana.SMALL:
            vertical[name] = name + ".vert"
            upright[vertical[name]] = char
            order.append(vertical[name])
    rename = {g: "jp." + g for g in order}
    glyf, hmtx = font["glyf"], font["hmtx"]
    gvar = font["gvar"].variations
    # TrueType carries the original variable advances in gvar's phantom
    # points. Dropping the optional HVAR avoids extrapolating its final entry
    # onto appended, fixed-pitch Japanese glyphs.
    if "HVAR" in font:
        del font["HVAR"]
    for i, name in enumerate(order):
        if i % 5000 == 0:
            print(f"Drawing {i:,} / {len(order):,}", flush=True)
        char = chars.get(name)
        width = source["hmtx"][name][0] if name in names else 1000
        if name in drawings:
            glyph, changes = kana_masters(drawings[name], skew)
        elif name in upright:
            glyph, changes = kana_masters(upright[name], skew, vertical=True)
        elif char and "０" <= char <= "ｚ" and char.isalnum():
            glyph, changes = full_alphanumeric(sets, latin[ord(char) - 0xFEE0])
        else:
            glyph, changes = fit(source, name, width, skew)
        new = rename[name]
        glyph.recalcBounds(glyf)
        glyf[new] = glyph
        hmtx[new] = width, glyph.xMin
        gvar[new] = changes

    def remap(mapping):
        return {rename[key]: rename[value] for key, value in mapping.items()}

    kana = {cp: rename[g] for cp, g in cmap.items()}
    combinations = {tuple(rename[g] for g in seq): rename[out] for seq, out in ccmp.items()}
    full, pairs = width_maps(kana, combinations)
    half = {value: key for key, value in full.items()}
    full[latin[0x20]] = kana[0x3000]
    full.update((latin[c], kana[c + 0xFEE0]) for c in range(33, 127) if c in latin)
    # Unicode encodes only the legacy half-width subset. Supply a half-em
    # drawing for each remaining kana. Ideographs share the full-width
    # outlines and deltas, preserving the 9 degree slope at half width.
    narrow = {rename[name]: char for name, char in drawings.items()}
    compact = {g for cp, g in kana.items() if (0x3000 <= cp <= 0x30FF or 0x31F0 <= cp <= 0x31FF
               or 0x3400 <= cp <= 0x9FFF or 0xF900 <= cp <= 0xFAFF or cp >= 0x20000)}
    compact.update(rename[g] for g in ccmp.values())
    compact.update(rename[g] for _, _, g in uvs if g)
    compact.update(narrow)
    for name in list(glyf.glyphOrder):
        if name not in compact or name in half or hmtx[name][0] != 1000:
            continue
        if name in narrow:
            glyph, changes = kana_masters(narrow[name], skew, half=True)
        else:
            pen = TTGlyphPen(glyf)
            pen.addComponent(name, (.5, 0, skew / 2, 1, -round(365 * skew / 2), 0))
            glyph, changes = pen.glyph(), []
        new = name + ".hw"
        glyph.recalcBounds(glyf)
        glyf[new] = glyph
        hmtx[new] = 500, glyph.xMin
        gvar[new] = changes
        half[name] = new

    # In vertical text the width substitution runs before vert/vrt2.
    # Register the destination of hwid, including the encoded narrow forms.
    vert = remap(vertical)
    for char in ("ー", "゠", "。", "、", "「", "」", *sora_kana.SMALL):
        name = half[kana[ord(char)]]
        new = name + ".vert"
        glyph, changes = kana_masters(char, skew, half=True, vertical=True)
        glyph.recalcBounds(glyf)
        glyf[new] = glyph
        hmtx[new] = 500, glyph.xMin
        gvar[new] = changes
        vert[name] = new

    font.setGlyphOrder(glyf.glyphOrder)
    if len(glyf.glyphOrder) > 65535:
        raise ValueError(f"Too many glyphs for TrueType: {len(glyf.glyphOrder)}")
    font["post"].formatType = 3.0
    fb.setupCharacterMap(kana | latin, [(c, s, rename.get(g)) for c, s, g in uvs])
    # Preserve the Latin mark classes and identify the new nonspacing
    # tone and voicing marks for layout engines that consult GDEF.
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    for cp in (*range(0x302A, 0x302E), 0x3099, 0x309A):
        classes[kana[cp]] = 3
    # The long iteration signs span two cells, including the ccmp results
    # of 〳 + 〵 and 〴 + 〵. Center the drawing in that two-em column.
    double = {kana[ord(char)] for char in "〱〲"}
    double.update(half[name] for name in tuple(double))
    metrics = {}
    for name in font.getGlyphOrder():
        height = 2000 if name in double else 1000
        metrics[name] = height, 365 + height // 2 - getattr(glyf[name], "yMax", 0)
    fb.setupVerticalMetrics(metrics)
    fb.setupVerticalHeader(ascent=500, descent=-500, caretSlopeRise=0, caretSlopeRun=1)
    add_features(font, ccmp=combinations, vert=vert, half=half, full=full, pairs=pairs,
                 expansions=full_width_ligatures(font, full),
                 historical={tag: remap(m) for tag, m in history.items()})
    os2 = font["OS/2"]
    # ExtraBold 〱 and 〲 reach +1246 / -496. Leave the Sora line spacing
    # alone while allowing legacy Windows renderers to paint those signs.
    os2.usWinAscent, os2.usWinDescent = 1260, 510
    os2.recalcAvgCharWidth(font)
    os2.recalcUnicodeRanges(font)
    os2.recalcCodePageRanges(font)
    os2.usLastCharIndex = 0xFFFF
