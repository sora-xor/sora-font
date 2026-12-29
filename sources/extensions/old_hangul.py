"""Old Hangul positional forms and OpenType composition for Sora KR.

The leading letter advances one em. Medial and trailing forms draw back
into that em. Only jamo which occur together in a block get these forms.
"""

from copy import copy, deepcopy
from collections import defaultdict
from unicodedata import name, normalize

from fontTools.otlLib.builder import (
    buildCoverage, buildLigatureSubstSubtable, buildLookup, buildMultipleSubstSubtable, buildSinglePosSubtable,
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


def chain(action, current, before=(), after=(), components=()):
    """A substitution guarded by adjacent glyphs, given in reading order."""
    def coverage(group):
        result = ot.Coverage()
        result.glyphs = list(group)
        return result

    rule = ot.ChainContextSubst()
    rule.Format = 3
    rule.BacktrackCoverage = [coverage(group) for group in reversed(before)]
    # A nested ligature must consume only input glyphs. DirectWrite
    # rejects a substitution that crosses into the lookahead.
    rule.InputCoverage = [coverage(group) for group in (current, *components)]
    rule.LookAheadCoverage = [coverage(group) for group in after]
    rule.BacktrackGlyphCount = len(before)
    rule.InputGlyphCount = len(rule.InputCoverage)
    rule.LookAheadGlyphCount = len(after)
    record = ot.SubstLookupRecord()
    record.SequenceIndex = 0
    record.LookupListIndex = action
    rule.SubstLookupRecord = [record]
    rule.SubstCount = 1
    return rule


def move_internal_tones(lookups, cmap):
    """Restore adjacency when DirectWrite puts a tone inside a leading cluster."""
    leads = [g for cp, g in cmap.items() if 0x1100 <= cp <= 0x115F or 0xA960 <= cp <= 0xA97C]
    following = [cmap[cp] for cp in range(0xAC00, 0xD7A4)] + leads
    tones = [cmap[cp] for cp in (0x302E, 0x302F)]
    # L + mark + L(VT) becomes mark + L + L(VT). A second pass
    # handles a three-letter initial. Only consume an internal mark.
    insert, remove = [], []
    for tone in tones:
        insert.append(chain(len(lookups), leads, after=[[tone], following]))
        sub = buildMultipleSubstSubtable({g: [tone, g] for g in leads})
        lookups.append(buildLookup([sub], table="GSUB"))
        remove.append(chain(len(lookups), leads, before=[[tone]], components=[[tone]], after=[following]))
        sub = buildLigatureSubstSubtable({(g, tone): g for g in leads})
        lookups.append(buildLookup([sub], table="GSUB"))
    start = len(lookups)
    for rules in (insert, remove, insert, remove):
        lookups.append(buildLookup(rules, table="GSUB"))
    return list(range(start, len(lookups)))


def native_blocks(lookups, cmap):
    """Complete historical tone placement and modern composition in GSUB."""
    def append(subtables, extension=False):
        lookups.append(buildLookup(subtables, table="GSUB", extension=extension))
        return len(lookups) - 1

    leads = [g for cp, g in cmap.items() if 0x1100 <= cp <= 0x115F or 0xA960 <= cp <= 0xA97C]
    # The modern vowels enter cmap before the U+1160 filler. Coverage
    # tables must follow glyph order, which here is code point order.
    vowels = [cmap[cp] for cp in (*range(0x1160, 0x11A8), *range(0xD7B0, 0xD7C7))]
    finals = [g for cp, g in cmap.items() if 0x11A8 <= cp <= 0x11FF or 0xD7CB <= cp <= 0xD7FB]
    tones = [cmap[0x302E], cmap[0x302F]]
    circle = cmap[0x25CC]
    # DirectWrite supplies (tone, dotted circle) after a decomposed
    # sequence it could not classify. The cluster is now one L, V, T.
    # Match a complete block before moving its tone into the first cell.
    insert, remove = [], []
    for tone in tones:
        prefix = append([buildMultipleSubstSubtable({g: [tone, g] for g in leads})])
        for middle in ([vowels, finals], [vowels]):
            insert.append(chain(prefix, leads, after=[*middle, [tone], [circle]]))
            remove.append(chain(len(lookups), middle[-1], before=[[tone], leads, *middle[:-1]],
                                components=[[tone], [circle]]))
        append([buildLigatureSubstSubtable({(g, tone, circle): g for g in vowels + finals})])
    indices = [append(insert), append(remove)]

    # Some engines pass modern letters through unchanged. Compose only
    # modern syllables, after historical clusters have taken precedence.
    closed = {}
    opened = {}
    for cp in range(0xAC00, 0xD7A4):
        seq = tuple(cmap[ord(ch)] for ch in normalize("NFD", chr(cp)))
        if len(seq) == 3:
            closed[seq] = cmap[cp]
        else:
            opened[seq] = cmap[cp]
    items = list(closed.items())
    indices.append(append([buildLigatureSubstSubtable(dict(items[i:i+3024]))
                           for i in range(0, len(items), 3024)], extension=True))
    # An LV followed by an archaic final still needs all three positional
    # drawings. Skip those open forms using a context with no actions.
    skip = chain(0, leads, after=[vowels, finals])
    skip.SubstLookupRecord = []
    skip.SubstCount = 0
    compose = append([buildLigatureSubstSubtable(opened)])
    indices.append(append([skip, chain(compose, leads, components=[vowels])]))
    return indices


def prepare_clusters(lookups, cmap, clusters):
    """Recover letters hidden by a shaper's early modern Hangul composition."""
    def append(subtables, extension=False):
        lookups.append(buildLookup(subtables, table="GSUB", extension=extension))
        return len(lookups) - 1

    # Index modern blocks by their first and last jamo. A leading pair
    # can straddle L + LVT, a vowel pair LV + V, and a final pair LVT + T.
    # Reopen a block only when its neighbours complete a supported cluster.
    first, last = defaultdict(list), defaultdict(list)
    parts = {}
    for cp in range(0xAC00, 0xD7A4):
        block = cmap[cp]
        seq = [cmap[ord(ch)] for ch in normalize("NFD", chr(cp))]
        first[seq[0]].append(block)
        last[seq[-1]].append(block)
        parts[block] = seq

    # Each MultipleSubst subtable uses 16-bit offsets. Extension subtables
    # keep all the sequences addressable even with 11,172 full syllables.
    blocks = list(parts)
    split = append([buildMultipleSubstSubtable({g: parts[g] for g in blocks[i:i + 4000]})
                    for i in range(0, len(blocks), 4000)], extension=True)
    rules = [chain(split, [cmap[cp] for cp in range(0xAC00, 0xD7A4, 28)],
                   after=[[g for cp, g in cmap.items()
                           if 0x11A8 <= cp <= 0x11FF or 0xD7CB <= cp <= 0xD7FB]])]
    for seq in clusters:
        if seq[-1] in first:
            rules.append(chain(split, first[seq[-1]], before=[[g] for g in seq[:-1]]))
        elif seq[0] in last:
            rules.append(chain(split, last[seq[0]], after=[[g] for g in seq[1:]]))
    reopen = append(rules)

    # HarfBuzz supplies a dotted circle before a tone it has separated
    # from a multi-letter vowel or final. Consume it only in that context,
    # before the cluster ligatures erase the distinction from single jamo.
    circle = cmap[0x25CC]
    tones = [cmap[0x302E], cmap[0x302F]]
    join = append([buildLigatureSubstSubtable({(circle, tone): tone for tone in tones})])
    vowels = {g for cp, g in cmap.items() if 0x1160 <= cp <= 0x11A7 or 0xD7B0 <= cp <= 0xD7C6}
    finals = [g for cp, g in cmap.items() if 0x11A8 <= cp <= 0x11FF or 0xD7CB <= cp <= 0xD7FB]
    rules = []
    for seq, target in clusters.items():
        if target in vowels or target in finals:
            context = [[g] for g in seq]
            rules.append(chain(join, [circle], before=context, after=[tones]))
            if target in vowels:
                rules.append(chain(join, [circle], before=context + [finals], after=[tones]))
    return [reopen, append(rules)]


def position_clusters(lookups, active, filler):
    """Position all parts even if a shaper never assigned a jamo feature mask."""
    # The cluster ligature can inherit the mask of an isolated letter.
    # Run the same positional choices in ccmp. Guard the vowel substitution
    # with the positioned initial so a standalone vowel stays full-width.
    initials = [filler]
    for index in active["ljmo"]:
        rule, = lookups[index].SubTable
        action, = rule.SubstLookupRecord
        sub, = lookups[action.LookupListIndex].SubTable
        initials.extend(sub.mapping.values())
    active["ccmp"].extend(active["ljmo"])
    for index in active["vjmo"]:
        rule, = lookups[index].SubTable
        action, = rule.SubstLookupRecord
        guarded = chain(action.LookupListIndex, rule.InputCoverage[0].glyphs, before=[initials],
                        after=[c.glyphs for c in rule.LookAheadCoverage])
        active["ccmp"].append(len(lookups))
        lookups.append(buildLookup([guarded], table="GSUB"))
    # GSUB runs in LookupList order. Place the final contexts after the
    # guarded medials, reusing the existing substitution actions.
    for index in active["tjmo"]:
        active["ccmp"].append(len(lookups))
        lookups.append(lookups[index])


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
    active = {"ccmp": move_internal_tones(lookups, cmap)}
    active["ccmp"].extend(prepare_clusters(lookups, cmap, clusters))
    active["ccmp"].append(lookup(buildLigatureSubstSubtable(clusters)))
    active["ccmp"].extend(native_blocks(lookups, cmap))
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
    position_clusters(lookups, active, cmap[0x115F])
    # DirectWrite's Hangul path reorders marks to the left and omits
    # GPOS. Supply spacing forms there. Shapers using standard required
    # ligatures and mark positioning keep the logical, zero-width forms.
    spacing = {cmap[cp]: f"uni{cp:04X}.spacing" for cp in (0x302E, 0x302F)}
    active["ccmp"].append(lookup(buildSingleSubstSubtable(spacing)))
    active["rlig"] = [lookup(buildSingleSubstSubtable({v: k for k, v in spacing.items()}))]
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


def spacing_tones(font):
    """Append left-side spacing variants without changing existing glyph IDs."""
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    variations = font["gvar"].variations
    for cp in (0x302E, 0x302F):
        origin, dest = cmap[cp], f"uni{cp:04X}.spacing"
        glyph = deepcopy(glyf[origin])
        glyph.coordinates.translate((1250, 0))
        glyph.recalcBounds(glyf)
        glyf[dest] = glyph
        font["hmtx"][dest] = 250, glyph.xMin
        variations[dest] = deepcopy(variations[origin])
    font.setGlyphOrder(glyf.glyphOrder)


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
                if base not in jamo or not isinstance(dest, str):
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
    spacing_tones(font)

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
