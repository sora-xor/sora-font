"""Compose Arabic base-plus-mark input in engines that retain NFD."""

from unicodedata import decomposition

from fontTools.otlLib.builder import buildLigatureSubstSubtable, buildLookup


def compose(font):
    # DirectWrite loses the joining form if these pairs are combined in
    # ccmp. Match the base after init/medi/fina instead, using the same
    # joining lookup to choose the corresponding precomposed glyph.
    table = font["GSUB"].table
    lookups = table.LookupList
    script = next(r.Script for r in table.ScriptList.ScriptRecord if r.ScriptTag == "arab")
    languages = [script.DefaultLangSys] + [r.LangSys for r in script.LangSysRecord]
    indices = {i for language in languages for i in language.FeatureIndex}
    records = [table.FeatureList.FeatureRecord[i] for i in sorted(indices)]
    forms = [{}]  # isolated
    for tag in ("init", "medi", "fina"):
        mapping = {}
        for record in records:
            if record.FeatureTag == tag:
                for i in record.Feature.LookupListIndex:
                    for sub in lookups.Lookup[i].SubTable:
                        mapping.update(getattr(sub, "ExtSubTable", sub).mapping)
        forms.append(mapping)

    cmap = font.getBestCmap()
    pairs = {}
    for cp in (0x0622, 0x0623, 0x0624, 0x0625, 0x0626, 0x06C0, 0x06C2, 0x06D3):
        base, mark = (cmap[int(u, 16)] for u in decomposition(chr(cp)).split())
        for form in forms:
            if form and base not in form:
                continue
            pairs[form.get(base, base), mark] = form[cmap[cp]] if form else cmap[cp]

    targets = [rec.Feature for rec in records if rec.FeatureTag == "rlig"]
    if len(pairs) != 20 or not targets:
        raise ValueError("Unexpected Arabic joining features")
    for feature in targets:
        feature.LookupListIndex.append(lookups.LookupCount)
        feature.LookupCount += 1
    lookups.Lookup.append(buildLookup([buildLigatureSubstSubtable(pairs)]))
    lookups.LookupCount += 1
