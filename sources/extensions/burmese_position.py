"""Preserve Myanmar mark alignment after substitutions and between syllables."""

from copy import deepcopy

from fontTools.otlLib.builder import buildCoverage, buildLookup
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.builder import buildVarData, buildVarDevTable
from fontTools.varLib.varStore import VarStoreInstancer

# The blws lookups insert an optical spacer before RA. DirectWrite can
# attach the next mark to the first glyph of this expansion. A contextual
# fallback on the spacer preserves the original base's physical anchor.
_BASES = ("myra", "myra.alt", "myra.alt1", "myra.alt2")
_SPACERS = tuple(f"mysp{i}" for i in range(1, 14))


def _move_x(font, base, spacer, variations):
    anchor = deepcopy(base)
    anchor.XCoordinate += font["hmtx"][spacer][0]
    if "fvar" not in font:
        return anchor
    # Both the anchor and the optical width vary with weight. HVAR and
    # GDEF can use different region indices even for the same extremes.
    store = font["GDEF"].table.VarStore
    widths = font["HVAR"].table
    glyph = font.getGlyphID(spacer)
    width_id = widths.AdvWidthMap.mapping[spacer] if widths.AdvWidthMap else glyph
    device = getattr(base, "XDeviceTable", None)
    deltas = []
    for normalized in (-1, 1):
        location = {"wght": normalized}
        axes = font["fvar"].axes
        dx = VarStoreInstancer(widths.VarStore, axes, location)[width_id]
        if device:
            index = (device.StartSize << 16) + device.EndSize
            dx += VarStoreInstancer(store, axes, location)[index]
        deltas.append(round(dx))
    if any(deltas):
        key = tuple(deltas)
        index = variations.setdefault(key, len(variations))
        anchor.Format = 3
        anchor.XDeviceTable = buildVarDevTable((len(store.VarData) << 16) | index)
    elif device:
        anchor.XDeviceTable = None
    return anchor


def _fallback(font, original, base, variations):
    # Limit the fallback to the spacer. Engines that attach to the last
    # glyph of the expansion still use the normal mark-to-base lookup.
    glyphmap = font.getReverseGlyphMap()
    sub = ot.MarkBasePos()
    sub.Format = 1
    sub.ClassCount = original.ClassCount
    sub.MarkCoverage = original.MarkCoverage
    sub.MarkArray = original.MarkArray
    sub.BaseCoverage = buildCoverage(_SPACERS, glyphmap)
    sub.BaseArray = ot.BaseArray()
    sub.BaseArray.BaseRecord = []
    record = original.BaseArray.BaseRecord[original.BaseCoverage.glyphs.index(base)]
    for spacer in sub.BaseCoverage.glyphs:
        target = ot.BaseRecord()
        target.BaseAnchor = [_move_x(font, a, spacer, variations) if a else None for a in record.BaseAnchor]
        sub.BaseArray.BaseRecord.append(target)
    return sub


def _na_dot(font, mark, subtables, lookups):
    # The dot after NA can extend into the next character in စက္ကန့်၂
    # and အမိန့်ညွှန်ကြားချက်. A separate lookup leaves other attachments
    # in the same mark class and all advances unchanged.
    if any(isinstance(s, ot.MarkBasePos) and s.BaseCoverage.glyphs == ["myna"]
           and s.MarkCoverage.glyphs == ["mydot_below"] for s in subtables):
        return False
    original = next(s for s in subtables if isinstance(s, ot.MarkBasePos)
                    and "mydot_below" in s.MarkCoverage.glyphs and "myna" in s.BaseCoverage.glyphs)
    record = deepcopy(original.MarkArray.MarkRecord[original.MarkCoverage.glyphs.index("mydot_below")])
    base = original.BaseArray.BaseRecord[original.BaseCoverage.glyphs.index("myna")]
    anchor = deepcopy(base.BaseAnchor[record.Class])
    anchor.XCoordinate -= 92
    record.Class = 0
    sub = ot.MarkBasePos()
    sub.Format = sub.ClassCount = 1
    sub.MarkCoverage = buildCoverage(["mydot_below"], font.getReverseGlyphMap())
    sub.MarkArray = ot.MarkArray()
    sub.MarkArray.MarkRecord = [record]
    sub.BaseCoverage = buildCoverage(["myna"], font.getReverseGlyphMap())
    sub.BaseArray = ot.BaseArray()
    rec = ot.BaseRecord()
    rec.BaseAnchor = [anchor]
    sub.BaseArray.BaseRecord = [rec]
    mark.LookupListIndex.append(len(lookups))
    lookups.append(buildLookup([sub]))
    return True


def apply(font):
    """Add a mark fallback to compiled Sora fonts, including static CFF faces."""
    table = font["GPOS"].table
    lookups = table.LookupList.Lookup
    script = next(s.Script for s in table.ScriptList.ScriptRecord if s.ScriptTag == "mym2")
    features = table.FeatureList.FeatureRecord
    mark = next(features[i].Feature for i in script.DefaultLangSys.FeatureIndex
                if features[i].FeatureTag == "mark")
    subtables = [getattr(s, "ExtSubTable", s) for i in mark.LookupListIndex for s in lookups[i].SubTable]
    if any(isinstance(s, ot.ChainContextPos) and getattr(s, "BacktrackCoverage", None)
           and s.BacktrackCoverage[0].glyphs == ["myra"] for s in subtables):
        return _na_dot(font, mark, subtables, lookups)
    original = next(s for s in subtables if isinstance(s, ot.MarkBasePos)
                    and "mymedial_ha_u" in s.MarkCoverage.glyphs)
    variations = {}
    contexts = []
    for name in _BASES:
        fallback = _fallback(font, original, name, variations)
        rule = ot.ChainContextPos()
        rule.Format = 3
        rule.BacktrackCoverage = [buildCoverage([name], font.getReverseGlyphMap()), fallback.BaseCoverage]
        rule.InputCoverage = [fallback.MarkCoverage]
        rule.LookAheadCoverage = []
        rule.PosLookupRecord = [ot.PosLookupRecord()]
        rule.PosLookupRecord[0].SequenceIndex = 0
        rule.PosLookupRecord[0].LookupListIndex = len(lookups)
        lookups.append(buildLookup([fallback]))
        contexts.append(rule)
    mark.LookupListIndex.append(len(lookups))
    lookups.append(buildLookup(contexts))
    if variations:
        store = font["GDEF"].table.VarStore
        regions = store.VarRegionList.Region
        indices = [next(i for i, r in enumerate(regions) if r.VarRegionAxis[0].PeakCoord == peak)
                   for peak in (-1, 1)]
        store.VarData.append(buildVarData(indices, list(variations)))
        store.VarDataCount = len(store.VarData)
    _na_dot(font, mark, subtables, lookups)
    return True
