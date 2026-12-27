"""Limit Sora's frac feature to the two digit runs adjoining a fraction bar."""

from fontTools.otlLib.builder import buildCoverage, buildLookup
from fontTools.ttLib.tables import otTables as ot


def _reverse(mapping, gids, *, before=(), after=()):
    # GSUB 8 visits the input from right to left. This lets a numerator
    # propagate to its preceding digit without imposing a length limit.
    sub = ot.ReverseChainSingleSubst()
    sub.Format = 1
    sub.Coverage = buildCoverage(mapping, gids)
    sub.Substitute = [mapping[g] for g in sub.Coverage.glyphs]
    sub.GlyphCount = len(sub.Substitute)
    sub.BacktrackCoverage = [buildCoverage(names, gids) for names in before]
    sub.LookAheadCoverage = [buildCoverage(names, gids) for names in after]
    sub.BacktrackGlyphCount = len(before)
    sub.LookAheadGlyphCount = len(after)
    return buildLookup([sub], table="GSUB")


def apply(font):
    """Use the existing Sora figure lookups and keep all language systems intact."""
    table = font["GSUB"].table
    lookups = table.LookupList.Lookup
    features = {r.FeatureTag: r.Feature.LookupListIndex for r in table.FeatureList.FeatureRecord}
    bar, upper, lower = features["frac"]
    contextual = lookups[bar].LookupType == 8 and lookups[upper].LookupType == 8
    cmap = font.getBestCmap()
    digits = [cmap[ord(c)] for c in "0123456789"]
    slash, fraction = cmap[0x2F], cmap[0x2044]
    gids = font.getReverseGlyphMap()

    def subtables(i):
        return [getattr(sub, "ExtSubTable", sub) for sub in lookups[i].SubTable]

    def replacements(tag):
        return {src: dst for i in features[tag] for sub in subtables(i) if hasattr(sub, "mapping")
                for src, dst in sub.mapping.items()}

    numerators = replacements("numr")
    denominators = replacements("dnom")
    # salt/ss01 can select an alternate seven before tnum and frac run.
    # Follow each enabled combination to its actual input glyph. Sora has
    # one set of small figures, shared by all full-size digit variants.
    variants = [replacements(tag) for tag in ("salt", "ss01", "tnum")]
    up, down = {}, {}
    for digit in digits:
        forms = {digit}
        for mapping in variants:
            forms |= {mapping[g] for g in forms if g in mapping}
        for variant in forms:
            up[variant] = numerators[digit]
            down[variant] = denominators[digit]

    # In the original feature the final lookup follows a fraction slash
    # or an already converted denominator and calls one private SingleSubst.
    contexts = subtables(lower)
    targets = {s.SubstLookupRecord[0].LookupListIndex for s in contexts}
    if (len(targets) != 1 or len(contexts) != 2
            or (not contextual and subtables(bar)[0].mapping != {slash: fraction})
            or any(s.Format != 3 or len(s.InputCoverage) != 1 for s in contexts)):
        raise ValueError("Unexpected Sora fraction lookup structure")
    target, = targets
    if any(target in indices for indices in features.values()):
        raise ValueError("The denominator helper is no longer private")

    # Keep ordinary slashes (URLs, dates without adjacent digits, etc.).
    lookups[bar] = _reverse({slash: fraction}, gids, before=[up], after=[up])
    lookups[upper] = _reverse(up, gids, after=[{fraction, *up.values()}])
    for context in contexts:
        context.InputCoverage = [buildCoverage(down, gids)]
    single, = subtables(target)
    single.mapping = down
