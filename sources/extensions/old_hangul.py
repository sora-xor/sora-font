"""Old Hangul positional forms and OpenType composition for Sora KR.

The leading letter advances one em. Medial and trailing forms draw back
into that em. Only jamo which occur together in a block get these forms.
"""

from copy import copy, deepcopy
from unicodedata import name

from fontTools.otlLib.builder import (
    buildCoverage, buildLigatureSubstSubtable, buildLookup, buildSinglePosSubtable,
    buildSingleSubstSubtable, buildValue,
)
from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.featureVars import sortFeatureList

from .hangul import Drawing, FINALS, INITIALS
from .japanese import fit, variations

# Source outlines for conjoining letters use a 920-unit cell. These weights
# match the ink of positional jamo to the modern syllables at the same size.
SCALE = (1.03, .96)
POSITIONS = (.015, .535, .96)
CONSONANTS = {**dict(enumerate(INITIALS, 0x1100)), **dict(enumerate(FINALS, 0x11A8))}
ARCHAIC = {0x1140: "ㅿ", 0x11EB: "ㅿ", 0x114C: "ㆁ", 0x11F0: "ㆁ", 0x1159: "ㆆ", 0x11F9: "ㆆ"}
ARCHAIC.update({ord(c): c for c in "ㅿㆁㆆ"})


def archaic(d, ch, l, b, r, t):
    """Bansiot, yesieung and yeorinhieuh in their assigned part of the em."""
    c, w, h = (l + r) / 2, r - l, t - b
    if ch == "ㅿ":
        # A clipped apex and broad, flat base recalling Sora's A. Limit
        # both the diagonal and the bar to preserve a triangular counter.
        cap = min(.087 * w, d.s * .4)
        bar = min(.234 * h, d.h)
        inset = min(.291 * w, d.s + .43 * bar + cap / 2)
        top = t - min(.45 * h, 2 * inset * h / w)
        d.path((l, b), (c - cap, t), (c + cap, t), (r, b))
        d.path((l + inset, b + bar), (r - inset, b + bar), (c, top))
    else:
        if ch == "ㆁ":
            # The short stem touches the bowl of the historical ieung.
            s = min(d.s, .285 * w)
            d.rect(c - s / 2, t - .208 * h - min(d.h, .2 * h) / 2, c + s / 2, t)
            t -= .208 * h
        else:
            bar = min(d.h, .202 * h)
            d.rect(l, t - bar, r, t)
            l, r = l + .067 * w, r - .067 * w
            t -= bar + min(70, .112 * h)
        d.ring(l, b, r, t, d.s, min(d.h, .327 * (t - b)))


def redraw(cp, d, points, ends, sweep):
    """Keep each contextual slot, replacing the drawing within it."""
    def bounds(part):
        xs, ys = zip(*part)
        return min(xs), min(ys), max(xs), max(ys)

    if cp in CONSONANTS:
        d.consonant(CONSONANTS[cp], *bounds(points), sweep=sweep)
    elif cp in ARCHAIC:
        archaic(d, ARCHAIC[cp], *bounds(points))
    else:
        # Araea (including doubled and compound vowels). Square the dots
        # like Sora's period, leaving the adjacent stems at their full length.
        start = 0
        for end in ends:
            l, b, r, t = bounds(points[start:end + 1])
            d.rect(l, b, r, t)
            start = end + 1


def place(points, skew, *, right=1000, bottom=-200, top=1000, floor=-100):
    """Keep a letter clear of the adjacent jamo in its positional class."""
    xs, ys = zip(*points)
    l, b, r, t = min(xs), min(ys), max(xs), max(ys)
    # Spend available sidebearing and overshoot before compressing the
    # drawing. Keep the untouched axis and the interior proportions intact.
    right = min(r, right)
    left = l - min(r - right, max(0, l - 60))
    low, high = max(b, bottom), min(t, top)
    if b < low:
        high += min(low - b, max(0, 800 - t))
    elif t > high:
        low -= min(t - high, max(0, b - floor))
    sx = (right - left) / (r - l)
    sy = (high - low) / (t - b)
    result = GlyphCoordinates()
    for u, v in points:
        y = low + (v - b) * sy
        result.append((round(left + (u - l) * sx + skew * (y - 365)), round(y)))
    return result


def fitted(source, glyph_name, cp, skew, bowls, *, sweep=False, slot=None):
    advance = source["hmtx"][glyph_name][0]
    if advance not in (0, 920):
        raise ValueError(f"Unexpected jamo width {advance} for {glyph_name}")
    width = 1000 if advance else 0
    custom = cp in CONSONANTS or cp in ARCHAIC or "ARAEA" in name(chr(cp))
    glyph, deltas = fit(source, glyph_name, width, 0 if custom or slot else skew,
                        positions=POSITIONS, scale=SCALE)
    if not glyph.numberOfContours:
        return glyph, deltas, width
    # Share a center at +500 or -500, depending on the glyph's advance.
    glyph.coordinates.translate((round((40 if width else -40) * SCALE[0]), 0))
    if not custom and not slot:
        return glyph, deltas, width

    masters = []
    for (weight, bowl), delta in zip(bowls.items(), (deltas[0], None, deltas[1]), strict=True):
        points = glyph.coordinates[:]
        if delta:
            points = [(x + dx, y + dy) for (x, y), (dx, dy)
                      in zip(points, delta.coordinates[:-4], strict=True)]
        if custom:
            d = Drawing(weight, bowl)
            redraw(cp, d, points, glyph.endPtsOfContours, sweep)
            master = d.glyph(0 if slot else skew)
            points = master.coordinates
        else:
            master = copy(glyph)
        if slot:
            master.coordinates = place(points, skew, **slot)
        masters.append(master)
    thin, regular, bold = masters
    return regular, variations(regular, thin.coordinates, bold.coordinates), width


def tone_mark(cp, skew, bowls):
    # Draw within a quarter-em cell. The final layout step sets the origin.
    masters = []
    for weight, bowl in bowls.items():
        d = Drawing(weight, bowl)
        r = d.opt(35, 60, 83)
        for y in ((365,) if cp == 0x302E else (254, 476)):
            d.rect(125 - r, y - r, 125 + r, y + r)
        masters.append(d.glyph(skew))
    thin, regular, bold = masters
    return regular, variations(regular, thin.coordinates, bold.coordinates), 250


def repertoire(cp):
    return (0x1100 <= cp <= 0x11FF or 0xA960 <= cp <= 0xA97C
            or 0xD7B0 <= cp <= 0xD7C6 or 0xD7CB <= cp <= 0xD7FB)


def extend(font, source, cmap, add, skew, bowls):
    src = source.getBestCmap()
    jamo = {g: cp for cp, g in src.items() if repertoire(cp)}
    for cp in (0x302E, 0x302F):
        cmap[cp] = add(f"kr.tone{cp:04X}", *tone_mark(cp, skew, bowls))
    for cp in (*jamo.values(), *range(0x3165, 0x318F)):
        if cp in cmap:
            # The modern leading, trailing and compatibility forms can share
            # ink, but must have distinct IDs for contextual substitutions.
            pen = TTGlyphPen(font["glyf"])
            pen.addComponent(cmap[cp], (1, 0, 0, 1, 0, 0))
            cmap[cp] = add(f"kr.j{cp:04X}", pen.glyph(), [])
        else:
            cmap[cp] = add(f"kr.j{cp:04X}", *fitted(source, src[cp], cp, skew, bowls))

    # Read the positional classes from the pinned Korean font. Keep Sora's
    # modern syllables, never importing the source's whole-block ligatures.
    original = source["GSUB"].table
    language = next(r.Script.DefaultLangSys for r in original.ScriptList.ScriptRecord if r.ScriptTag == "hang")
    records = [original.FeatureList.FeatureRecord[i] for i in language.FeatureIndex]
    features = {r.FeatureTag: r.Feature.LookupListIndex for r in records}
    source_lookups = original.LookupList.Lookup
    table = font["GSUB"].table
    lookups = table.LookupList.Lookup
    base = {g: cmap[cp] for g, cp in jamo.items()}
    forms = {}

    def lookup(subtable):
        lookups.append(buildLookup([subtable], table="GSUB"))
        return len(lookups) - 1

    # Compose sequences of two or three elemental jamo into a cluster,
    # e.g. two trailing nieuns into U+11FF, before selecting its shape.
    clusters = {}
    for i in features["ccmp"]:
        for sub in source_lookups[i].SubTable:
            for first, ligatures in getattr(sub, "ligatures", {}).items():
                for lig in ligatures:
                    if lig.LigGlyph in base:
                        sequence = (first, *lig.Component)
                        clusters[tuple(base[g] for g in sequence)] = base[lig.LigGlyph]
    active = {"ccmp": [lookup(buildLigatureSubstSubtable(clusters))]}
    horizontal = set()
    closed_o = None
    for tag in ("ljmo", "vjmo", "tjmo"):
        active[tag] = []
        for i in features[tag]:
            pattern, = source_lookups[i].SubTable
            if pattern.Format != 3:
                raise ValueError(f"Unexpected {tag} context in {i}")
            rule = deepcopy(pattern)
            action, = rule.SubstLookupRecord
            subs, = source_lookups[action.LookupListIndex].SubTable
            # Leave at least 24 units between the consonant and the most
            # expansive vowel in each class. Closed blocks include a final.
            # Giyeok sweeps left only alongside a vertical vowel.
            sweep = False
            slot = None
            if tag == "ljmo":
                vowels = rule.LookAheadCoverage[0].glyphs
                closed = len(rule.LookAheadCoverage) == 2
                sweep = src[0x1161] in vowels
                if sweep:
                    slot = dict(right=530, bottom=268) if closed else dict(right=520)
                elif src[0x1169] in vowels:
                    horizontal.update(vowels)
                    slot = dict(bottom=484 if closed else 380)
                else:
                    slot = dict(right=525, bottom=508 if closed else 426)
            elif tag == "vjmo" and rule.LookAheadCoverage:
                closed_o = subs.mapping[src[0x1169]]
            elif tag == "tjmo":
                slot = dict(top=186 if closed_o in rule.BacktrackCoverage[0].glyphs else 235)
            mapping = {}
            for g, alternate in subs.mapping.items():
                if alternate not in forms:
                    # Fit the tallest horizontal vowels below the initial
                    # without flattening common blocks such as ᄒᆞᆫ.
                    if tag == "vjmo":
                        slot = None
                        if g in horizontal:
                            slot = dict(top=460, floor=211) if rule.LookAheadCoverage else dict(top=356)
                    drawing = fitted(source, alternate, jamo[g], skew, bowls, sweep=sweep, slot=slot)
                    forms[alternate] = add("kr.old." + alternate, *drawing)
                mapping[base[g]] = forms[alternate]
            action.LookupListIndex = lookup(buildSingleSubstSubtable(mapping))
            # The trailing consonant looks back at the substituted vowel.
            # Other classes still refer to the nominal jamo at this stage.
            for coverage in rule.BacktrackCoverage:
                coverage.glyphs = [forms[g] for g in coverage.glyphs]
            for coverage in rule.InputCoverage + rule.LookAheadCoverage:
                coverage.glyphs = [base[g] for g in coverage.glyphs]
            active[tag].append(lookup(rule))
    register(table, active)


def register(table, active):
    """Give the Hangul script its own features and leave Latin layout intact."""
    scripts = table.ScriptList.ScriptRecord
    features = table.FeatureList.FeatureRecord
    script = deepcopy(next(r for r in scripts if r.ScriptTag == "DFLT"))
    script.ScriptTag = "hang"
    lang = script.Script.DefaultLangSys
    for tag, indices in active.items():
        # Preserve the core's combining features in the new script.
        current = [i for i in lang.FeatureIndex if features[i].FeatureTag == tag]
        for i in current:
            indices = features[i].Feature.LookupListIndex + indices
            lang.FeatureIndex.remove(i)
        record = ot.FeatureRecord()
        record.FeatureTag = tag
        record.Feature = ot.Feature()
        record.Feature.FeatureParams = None
        record.Feature.LookupListIndex = indices
        record.Feature.LookupCount = len(indices)
        lang.FeatureIndex.append(len(features))
        features.append(record)
    lang.FeatureCount = len(lang.FeatureIndex)
    scripts.append(script)
    scripts.sort(key=lambda r: r.ScriptTag)
    table.ScriptList.ScriptCount = len(scripts)
    table.FeatureList.FeatureCount = len(features)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    sortFeatureList(table)


def print_layout(font):
    """Preserve logical jamo order and identity in print and PDF output."""
    cmap = font.getBestCmap()
    jamo = {g: cp for cp, g in cmap.items() if repertoire(cp)}
    initials, vowels, finals = {cmap[0x115F]}, {cmap[0x1160]}, set()
    # A PDF writer may infer Unicode from the PostScript name of a glyph
    # that has no cmap entry. The suffix distinguishes positional variants.
    names = font["post"].mapping
    for lookup in font["GSUB"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            for base, dest in getattr(sub, "mapping", {}).items():
                if base not in jamo:
                    continue
                cp = jamo[base]
                names[dest] = f"uni{cp:04X}.kr{font.getGlyphID(dest)}"
                if cp <= 0x115F or 0xA960 <= cp <= 0xA97C:
                    initials.add(dest)
                elif cp <= 0x11A7 or 0xD7B0 <= cp <= 0xD7C6:
                    vowels.add(dest)
                else:
                    finals.add(dest)

    # Spacing marks get reordered before a Hangul block by the shaper.
    # Instead, keep the mark last with zero advance. Like a final, it
    # draws back into the block. A negative offset in GPOS alone can
    # make PDF readers infer a line break in the middle of the cluster.
    tones = {cmap[0x302E], cmap[0x302F]}
    for g in tones:
        glyph = font["glyf"][g]
        glyph.coordinates.translate((-1250, 0))
        glyph.recalcBounds(font["glyf"])
        font["hmtx"][g] = 0, glyph.xMin

    blocks = {cmap[cp] for cp in range(0xAC00, 0xD7A4)}
    table = font["GPOS"].table
    lookups = table.LookupList.Lookup
    glyph_map = font.getReverseGlyphMap()

    def adjust(glyphs, **values):
        record = buildValue(values)
        sub = buildSinglePosSubtable({g: record for g in glyphs}, glyph_map)
        lookups.append(buildLookup([sub], table="GPOS"))
        return len(lookups) - 1

    def sequence(lookup, *pattern):
        rule = ot.ContextPos()
        rule.Format = 3
        rule.Coverage = [buildCoverage(group, glyph_map) for group in pattern]
        rule.GlyphCount = len(pattern)
        action = ot.PosLookupRecord()
        action.SequenceIndex = 0
        action.LookupListIndex = lookup
        rule.PosLookupRecord = [action]
        rule.PosCount = 1
        return rule

    # A match consumes the whole sequence. Apply the standalone placement
    # only when no syllable matched, e.g. a mark after a dotted circle.
    pad = adjust(initials | blocks, XPlacement=250, XAdvance=250)
    standalone = adjust(tones, XPlacement=1250, XAdvance=250)
    rules = [sequence(pad, blocks, tones), sequence(pad, initials, vowels, tones),
             sequence(pad, initials, vowels, finals, tones), sequence(standalone, tones)]
    lookups.append(buildLookup(rules, table="GPOS"))
    register(table, {"mark": [len(lookups) - 1]})
    font["OS/2"].usMaxContext = maxCtxFont(font)
