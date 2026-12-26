"""Bengali sentence spacing, in font units at Thin, Regular and ExtraBold."""

from fontTools.otlLib.builder import buildLookup, buildPairPosGlyphs, buildSinglePos
from fontTools.varLib.builder import buildVarData

from .multilingual_pairs import GLYPH_PAIRS
from .multilingual_spacing import _attach, _languages, _value


SCRIPTS = ("beng", "bng2")

# Leave the continuous headline alone. Spaces get wider with weight as the
# white between two words becomes harder to distinguish from a small counter.
# Opening punctuation gains room on its right, closing punctuation on its left.
SPACING = (
    (" \u00a0", False, (36, 62, 96)),
    ("‘“", False, (8, 24, 40)),
    ("’”", True, (8, 18, 52)),
    ("([{", False, (30, 30, 40)),
    ("?", True, (44, 52, 58)),
    ("!", True, (0, 8, 26)),
    ("%", True, (32, 40, 60)),
    (":;", True, (0, 12, 32)),
    ("/", False, (32, 30, 36)),
    ("–—", True, (28, 32, 40)),
)


def _has_space(table, space):
    # Static TrueTypes instantiated from the variable font inherit this lookup.
    features = table.FeatureList.FeatureRecord
    for script, lang in _languages(table):
        if script not in SCRIPTS:
            continue
        for i in lang.FeatureIndex:
            if features[i].FeatureTag != "dist":
                continue
            for index in features[i].Feature.LookupListIndex:
                lookup = table.LookupList.Lookup[index]
                for sub in lookup.SubTable:
                    sub = getattr(sub, "ExtSubTable", sub)
                    if sub.LookupType == 1 and space in sub.Coverage.glyphs:
                        return True
    return False


def apply(font):
    """Add script-local positioning to both editions, including italic."""
    cmap = font.getBestCmap()
    if 0x0995 not in cmap:
        return False
    table = font["GPOS"].table
    if _has_space(table, cmap[32]):
        return False
    weight = None if "fvar" in font else font["OS/2"].usWeightClass
    store = font["GDEF"].table.VarStore if weight is None else None
    offset = len(store.VarData) << 16 if store else 0
    deltas = {}
    glyphs = font.getReverseGlyphMap()
    lookups = table.LookupList.Lookup
    start = len(lookups)

    def value(amounts, move):
        return _value(amounts, weight, move, offset, deltas)

    # The full edition already has these base-letter pairs. Include them in
    # the compact edition too. Never skip marks between base and punctuation.
    if 0x12000 not in cmap:
        pairs = {}
        for script, mark, left, right, amounts in GLYPH_PAIRS:
            if script == "Beng" and not mark and (v := value(amounts, False)):
                for a in left.split():
                    for b in right.split():
                        pairs[a, b] = (v, None)
        if pairs:
            lookups.append(buildLookup(buildPairPosGlyphs(pairs, glyphs)))

    singles = {}
    for chars, move, amounts in SPACING:
        if v := value(amounts, move):
            for char in chars:
                singles[cmap[ord(char)]] = v
    # A slash after Latin text can belong to the preceding script run.
    # Give initial ঐ-কার its own left bearing even in that case. Move the
    # pen with the mark so its join to the following consonant stays fixed.
    for name in glyphs:
        if name.startswith("aiMatrabeng") and name.endswith(".init"):
            singles[name] = value((15, 30, 40), True)
    lookups.append(buildLookup(buildSinglePos(singles, glyphs)))

    # A low vowel can project beyond the headline. Reph can do the same
    # above it. Move the following punctuation and pen together so these
    # marks retain zero advance and their original attachment coordinates.
    pairs = {}
    for name in glyphs:
        low = name.startswith(("uMatrabeng", "uuMatrabeng"))
        if low or name.startswith("rephbeng"):
            for char in ")]}":
                pairs[name, cmap[ord(char)]] = (None, value((96, 108, 116), True))
        if low:
            for char in ",;.":
                pairs[name, cmap[ord(char)]] = (None, value((36, 48, 56), True))
    # The final component of দ্ধ is a zero-width headline extension.
    # Its bowl comes very close to the comma in বৃদ্ধি, especially in bold.
    if v := value((0, 8, 44), True):
        pairs["headlinebeng.130", cmap[ord(",")]] = (None, v)
    lookups.append(buildLookup(buildPairPosGlyphs(pairs, glyphs)))
    _attach(table, SCRIPTS, "dist", list(range(start, len(lookups))))
    table.LookupList.LookupCount = len(lookups)
    if deltas:
        peaks = [region.VarRegionAxis[0].PeakCoord for region in store.VarRegionList.Region]
        store.VarData.append(buildVarData([peaks.index(-1), peaks.index(1)], list(deltas)))
        store.VarDataCount = len(store.VarData)
    return True
