"""Repair decomposed Sinhala long vowels in DirectWrite."""

from copy import copy

from fontTools.otlLib.builder import buildLigatureSubstSubtable, buildLookup, buildSingleSubstSubtable

from .old_hangul import chain


def repair(font):
    # DirectWrite can insert U+25CC before the final U+0DCA of decomposed
    # U+0DDA and U+0DDD. At pres, U+0DD9 has moved in front of the base.
    # Restore the virama here so the donor's abvs rules can form the same
    # halant or long vowel as for NFC. A literal dotted circle in precisely
    # this position is indistinguishable. A space protects teaching samples.
    table = font["GSUB"].table
    lookups = table.LookupList
    records = table.FeatureList.FeatureRecord
    script = next(s.Script for s in table.ScriptList.ScriptRecord if s.ScriptTag == "sinh")
    features = {records[i].FeatureTag: records[i].Feature.LookupListIndex
                for i in script.DefaultLangSys.FeatureIndex}
    pres_index, = features["pres"]
    pres = lookups.Lookup[pres_index]
    if (pres.LookupFlag or pres.LookupType not in (6, 7)
            or any(getattr(sub, "ExtensionLookupType", pres.LookupType) != 6 for sub in pres.SubTable)
            or sum(pres_index in rec.Feature.LookupListIndex for rec in records) != 1):
        raise ValueError("Unexpected Sinhala pres lookup")

    def ligatures(tag):
        return sorted({lig.LigGlyph for index in features[tag]
                       for sub in lookups.Lookup[index].SubTable
                       for rules in getattr(getattr(sub, "ExtSubTable", sub), "ligatures", {}).values()
                       for lig in rules}, key=font.getGlyphID)

    cmap = font.getBestCmap()
    aa, dot, virama, e, ra = (cmap[cp] for cp in (0x0DCF, 0x25CC, 0x0DCA, 0x0DD9, 0x0DBB))
    bases = [cmap[cp] for cp in range(0x0D9A, 0x0DC7) if cp in cmap]
    conjuncts, reph, posts = (ligatures(tag) for tag in ("akhn", "rphf", "vatu"))
    if tuple(map(len, (bases, conjuncts, reph, posts))) != (41, 13, 1, 2):
        raise ValueError("Unexpected Sinhala consonants or conjuncts")
    bases = sorted(bases + conjuncts, key=font.getGlyphID)
    # Reph may follow a post-base ya or ra. Repeated ra retains its virama.
    stems = ([bases], [bases, reph + posts], [bases, posts, reph], [[ra], [virama], [ra]])
    guards = [chain(lookups.LookupCount, [dot], before=[[e], *stem, *suffix], components=[[virama]])
              for stem in stems for suffix in ([], [[aa]])]
    # In the NFC spelling of a long o after a reph cluster, DirectWrite
    # can place the reph between the two parts of the vowel. Restore
    # the order expected by abvs so the upper marks do not collide.
    swap = chain(lookups.LookupCount + 1, [aa], before=[[e], bases], components=[reph], after=[[virama]])
    second = copy(swap.SubstLookupRecord[0])
    second.SequenceIndex = 1
    swap.SubstLookupRecord.append(second)
    swap.SubstCount = 2
    guards.insert(0, swap)
    contexts = buildLookup(guards, table="GSUB", extension=pres.LookupType == 7)
    pres.SubTable[:0] = contexts.SubTable
    pres.SubTableCount = len(pres.SubTable)
    lookups.Lookup.append(buildLookup([buildLigatureSubstSubtable({(dot, virama): virama})]))
    lookups.Lookup.append(buildLookup([buildSingleSubstSubtable({aa: reph[0], reph[0]: aa})]))
    lookups.LookupCount = len(lookups.Lookup)
