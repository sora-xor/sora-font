"""Share dense kerning rows and duplicate Tibetan base anchors in Sora."""

from collections import defaultdict
from copy import copy

from fontTools.otlLib.builder import buildCoverage, buildPairPosClassesSubtable

from check import require


def _value(pair):
    """The advance and its full VariationIndex, including both weight directions."""
    v = pair.Value1
    dev = getattr(v, "XAdvDevice", None)
    return (getattr(v, "XAdvance", 0),
            (dev.StartSize, dev.EndSize, dev.DeltaFormat) if dev else None)


def _pair_rows(subtable):
    for name, row in zip(subtable.Coverage.glyphs, subtable.PairSet, strict=True):
        yield name, row


def _kerning(lookup):
    """Expand the effective pair map in subtable order, including zero overrides."""
    values = {}
    covered = set()
    for wrapper in lookup.SubTable:
        sub = wrapper.ExtSubTable
        require(wrapper.ExtensionLookupType == 2 and sub.ValueFormat1 in (4, 68)
                 and sub.ValueFormat2 == 0, "Unexpected pair positioning format")
        if sub.Format == 1:
            for first, row in _pair_rows(sub):
                if first not in covered:
                    for pair in row.PairValueRecord:
                        values.setdefault((first, pair.SecondGlyph), _value(pair))
        else:
            require(sub.Format == 2, "Expected a pair class table")
            # Class zero includes all unlisted glyphs, including new components.
            for first in sub.Coverage.glyphs:
                if first in covered:
                    continue
                covered.add(first)
                row = sub.Class1Record[sub.ClassDef1.classDefs.get(first, 0)].Class2Record
                require(_value(row[0]) == (0, None), "Unexpected implicit kerning")
                for second, col in sub.ClassDef2.classDefs.items():
                    values.setdefault((first, second), _value(row[col]))
    return {pair: value for pair, value in values.items() if value != (0, None)}


def _classes(lookup, ids):
    tables = [wrapper.ExtSubTable for wrapper in lookup.SubTable]
    require([sub.Format for sub in tables] == [1, 1, 2], "Unexpected kerning subtables")
    # Never move a row that relies on a following class-pair fallback.
    excluded = set(tables[-1].Coverage.glyphs)
    rows = defaultdict(dict)
    for sub in tables[:2]:
        for first, row in _pair_rows(sub):
            if first not in excluded:
                for pair in row.PairValueRecord:
                    rows[first].setdefault(pair.SecondGlyph, pair)
    rows = {first: row for first, row in rows.items() if len(row) >= 50}
    if not rows:
        return
    columns = sorted(set().union(*(row.keys() for row in rows.values())))
    left, right = defaultdict(list), defaultdict(list)
    for name, row in rows.items():
        left[tuple(_value(row[c]) if c in row else None for c in columns)].append(name)
    for name in columns:
        right[tuple(_value(row[name]) if name in row else None for row in rows.values())].append(name)
    pairs = {}
    for first in left.values():
        for second in right.values():
            pair = rows[first[0]].get(second[0])
            if pair is not None:
                pairs[tuple(first), tuple(second)] = (pair.Value1, None)
    for sub in tables[:2]:
        keep = [(n, row) for n, row in _pair_rows(sub) if n not in rows]
        sub.Coverage = buildCoverage([n for n, row in keep], ids)
        sub.PairSet = [row for n, row in keep]
        sub.PairSetCount = len(keep)
    extra = copy(lookup.SubTable[-1])
    extra.ExtSubTable = buildPairPosClassesSubtable(pairs, ids, valueFormat1=68, valueFormat2=0)
    lookup.SubTable.append(extra)
    lookup.SubTableCount = len(lookup.SubTable)


def _anchors(sub):
    return dict(zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord, strict=True))


def _halanta(common, halanta, ids):
    # Halanta has the same base anchors as subjoined letters except on
    # localized forms. Use its own mark anchor in both subtables.
    original, = halanta.SubTable
    shared, = common.SubTable
    a, b = original.ExtSubTable, shared.ExtSubTable
    require(original.ExtensionLookupType == shared.ExtensionLookupType == 4
             and a.ClassCount == b.ClassCount == 1, "Unexpected halanta lookup")
    old, base = _anchors(a), _anchors(b)
    require(old.keys() == base.keys(), "Different Tibetan base coverage")
    names = [n for n in old if old[n] != base[n]]
    if not names or len(names) == len(old):
        return
    exceptions, fallback = copy(a), copy(a)
    exceptions.BaseCoverage = buildCoverage(names, ids)
    exceptions.BaseArray = copy(a.BaseArray)
    exceptions.BaseArray.BaseRecord = [old[n] for n in exceptions.BaseCoverage.glyphs]
    exceptions.BaseArray.BaseCount = len(names)
    fallback.BaseCoverage, fallback.BaseArray = b.BaseCoverage, b.BaseArray
    require((_anchors(fallback) | _anchors(exceptions)) == old, "Changed halanta anchors")
    halanta.SubTable = [copy(original), copy(original)]
    halanta.SubTable[0].ExtSubTable = exceptions
    halanta.SubTable[1].ExtSubTable = fallback
    halanta.SubTableCount = 2


def compact_positioning(font):
    """Compact the dense pair rows and share identical halanta anchors."""
    lookups = font["GPOS"].table.LookupList.Lookup
    ids = font.getReverseGlyphMap()
    before = _kerning(lookups[0])
    _classes(lookups[0], ids)
    require(_kerning(lookups[0]) == before, "Changed effective kerning or variation indices")
    _halanta(lookups[27], lookups[28], ids)
