"""Update earlier compiled Sora fonts with the current Armenian raised-sign pairs."""

from copy import deepcopy


def apply(font):
    """Add the twelve missing pairs in place, keeping the original variation indexes.

    Sora compiles these pairs into one format-1 PairPos in Armenian kern.
    Reuse that lookup so feature order and the behavior of kern=0 stay intact.
    Return the number of new pairs, or zero for an already corrected font.
    """
    cmap = font.getBestCmap()
    donors = {cmap[ord(target)]: cmap[ord(source)]
              for target, source in (("է", "ե"), ("ﬔ", "ե"), ("ﬕ", "ի"))}
    marks = {cmap[ord(c)] for c in "՛՜՞՟"}
    table = font["GPOS"].table
    language = next(r.Script.DefaultLangSys for r in table.ScriptList.ScriptRecord
                    if r.ScriptTag == "armn")
    features = (table.FeatureList.FeatureRecord[i] for i in language.FeatureIndex)
    lookups = {i for r in features if r.FeatureTag == "kern" for i in r.Feature.LookupListIndex}
    matches = []
    for i in lookups:
        lookup = table.LookupList.Lookup[i]
        for sub in lookup.SubTable:
            if lookup.LookupType == 9:
                if sub.ExtensionLookupType != 2:
                    continue
                sub = sub.ExtSubTable
            elif lookup.LookupType != 2:
                continue
            if sub.Format != 1:
                continue
            rows = dict(zip(sub.Coverage.glyphs, sub.PairSet, strict=True))
            if all(name in rows and marks <= {r.SecondGlyph for r in rows[name].PairValueRecord}
                   for name in donors.values()):
                matches.append((sub, rows))
    if len(matches) != 1:
        raise ValueError(f"Expected one Armenian raised-sign pair table, found {len(matches)}")

    sub, rows = matches[0]
    added = 0
    for target, source in donors.items():
        row = deepcopy(rows[source])
        row.PairValueRecord = [r for r in row.PairValueRecord if r.SecondGlyph in marks]
        row.PairValueCount = len(row.PairValueRecord)
        if target in rows:
            if rows[target] != row:
                raise ValueError(f"Unexpected existing Armenian pair adjustments for {target}")
            continue
        rows[target] = row
        added += row.PairValueCount
    if added:
        sub.Coverage.glyphs = sorted(rows, key=font.getGlyphID)
        sub.PairSet = [rows[g] for g in sub.Coverage.glyphs]
        sub.PairSetCount = len(sub.PairSet)
    return added
