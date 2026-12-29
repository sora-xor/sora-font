"""Preserve Myanmar mark alignment after substitutions and between syllables."""

from copy import deepcopy

from fontTools.otlLib.builder import (buildCoverage, buildLookup, buildPairPosGlyphs,
                                     buildSinglePos, buildValue)
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.builder import buildVarData, buildVarDevTable
from fontTools.varLib.varStore import VarStoreInstancer

# The blws lookups insert an optical spacer before RA. DirectWrite can
# attach the next mark to the first glyph of this expansion. A contextual
# fallback on the spacer preserves the original base's physical anchor.
_BASES = ("myra", "myra.alt", "myra.alt1", "myra.alt2")
_SPACERS = tuple(f"mysp{i}" for i in range(1, 14))


# Extra advance in design units for neighbours of two projecting shapes.
# The compact and multilingual editions share these outlines. Only the full
# family includes some of the signs, so resolve the right glyph via cmap.
NEIGHBOURS = {
    "my_tall_aa_asat": {
        56: "《", 80: "4∕", 96: "¢₾", 112: "⁄꩷", 136: "#&†‡", 144: "6£€",
        160: "^", 176: "₴", 192: "0©®₺", 208: "({$₽", 224: "〉》「289",
        240: "؟⁈『|¦", 256: "5°", 272: "*[§‘“′″⁉№꧲", 288: "¶‰᳓3฿",
        296: "︶", 304: "₹₿꧰꧱꧳꧴꧵꧶꧸", 320: "17´˝႞₩₮₸꧷", 328: "ꧦ",
        336: "¥˙™", 344: "\\", 352: "¨¯˜", 368: "`˚", 384: "˘", 424: "ꩰ",
    },
    "mynya": {
        144: "@", 176: "၃႑", 192: "{", 232: "(", 240: "၄", 264: "†‡",
        272: "၇", 304: "႞", 320: "¿", 336: "[|¦", 352: "ꩴ", 384: "¡˛",
        392: "၌", 400: "_႗", 416: "၉႒႓႘႙", 424: "၍‚„ꩶ", 432: "¸၅႔",
        448: "၂႐", 464: "႕",
    },
}


def _space_neighbours(font):
    from .multilingual_spacing import _apply_pairs

    cmap, names = font.getBestCmap(), font.getReverseGlyphMap()
    pairs = {}
    for left, widths in NEIGHBOURS.items():
        for advance, signs in widths.items():
            for sign in signs:
                glyph = cmap.get(ord(sign))
                if glyph is None:
                    continue
                pairs[left, glyph] = (advance,) * 3
                if sign.isdigit() and glyph + ".tnum" in names:
                    pairs[left, glyph + ".tnum"] = (advance,) * 3
    _apply_pairs(font, font["GPOS"].table, {("dist", ("mym2",), False): pairs})


def protect_run_end(font, *, proof_2101=False):
    """Space adjacent signs and reserve their overhang across Office runs.

    The original 2.101 prints can be reproduced with proof_2101=True.
    """
    from .multilingual_spacing import _attach, _languages

    table = font["GPOS"].table
    lookups = table.LookupList.Lookup
    features = table.FeatureList.FeatureRecord
    # No following glyph is visible at a script boundary. Reserve the
    # clearance needed by the widest overhang in each of the two tiers.
    advances = ({"my_tall_aa_asat": 340, "mynya": 420} if proof_2101 else
                {glyph: max(widths) for glyph, widths in NEIGHBOURS.items()})
    glyphmap = font.getReverseGlyphMap()
    targets = buildCoverage(advances, glyphmap)
    # Static instances can inherit the lookup from the variable source.
    for tag, lang in _languages(table):
        if tag != "mym2":
            continue
        for i in lang.FeatureIndex:
            if features[i].FeatureTag != "dist":
                continue
            for index in features[i].Feature.LookupListIndex:
                for part in lookups[index].SubTable:
                    sub = getattr(part, "ExtSubTable", part)
                    if (isinstance(sub, ot.ChainContextPos) and sub.Format == 3
                            and sub.InputCoverage[0].glyphs == targets.glyphs
                            and sub.LookAheadCoverage and not sub.PosLookupRecord):
                        return False

    # First match wins. In a run, use pair spacing instead of adding the
    # terminal advance. Protect a single trailing zero-width space, which
    # some shapers retain, without widening a break between two words.
    skip, end = ot.ChainContextPos(), ot.ChainContextPos()
    for rule in (skip, end):
        rule.Format = 3
        rule.BacktrackCoverage = []
        rule.InputCoverage = [targets]
    skip.PosLookupRecord = []
    order = font.getGlyphOrder()
    rules = []
    zwsp = font.getBestCmap().get(0x200B)
    if zwsp and not proof_2101:
        middle = deepcopy(skip)
        middle.LookAheadCoverage = [buildCoverage([zwsp], glyphmap), buildCoverage(order, glyphmap)]
        rules.append(middle)
        order = [name for name in order if name != zwsp]
    skip.LookAheadCoverage = [buildCoverage(order, glyphmap)]
    end.LookAheadCoverage = []
    action = ot.PosLookupRecord()
    action.SequenceIndex = 0
    action.LookupListIndex = len(lookups)
    end.PosLookupRecord = [action]
    values = {name: buildValue({"XAdvance": width}) for name, width in advances.items()}
    lookups.append(buildLookup(buildSinglePos(values, glyphmap)))
    _attach(table, {"mym2"}, "dist", [len(lookups)])
    lookups.append(buildLookup([*rules, skip, end]))
    table.LookupList.LookupCount = len(lookups)
    if not proof_2101:
        _space_neighbours(font)
    return True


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


def refine_na_dot(font):
    """Reserve space on both sides of the dot below NA, even across runs."""
    import fontTools.subset  # Adds the lookup remapping methods to otTables.
    from .multilingual_spacing import _attach

    table = font["GPOS"].table
    lookups = table.LookupList.Lookup
    anchors = {}
    for lookup in lookups:
        for part in lookup.SubTable:
            sub = getattr(part, "ExtSubTable", part)
            if not isinstance(sub, ot.MarkBasePos):
                continue
            bases, marks = sub.BaseCoverage.glyphs, sub.MarkCoverage.glyphs
            if "myna" not in bases or "mydot_below" not in marks:
                continue
            record = sub.MarkArray.MarkRecord[marks.index("mydot_below")]
            anchor = sub.BaseArray.BaseRecord[bases.index("myna")].BaseAnchor[record.Class]
            anchors[len(bases) == len(marks) == 1] = anchor
    if len(anchors) != 2:
        raise ValueError("Missing shared or dedicated Myanmar NA dot anchor")
    # Word can round the mark into NA. Move it right 68 units from the
    # 2.100 anchor, leaving a further 36 units before the next character.
    target = anchors[False].XCoordinate - 24
    if anchors[True].XCoordinate == target:
        return False
    if anchors[True].XCoordinate != target - 68:
        raise ValueError("Unexpected Myanmar NA dot anchor")
    # Skip intervening marks above NA, such as the vowel in နိ့. The dot
    # stays zero-width. Apply the advance before attaching any marks so
    # Core Text does not also shift the attached dot and asat.
    mark_class = font["GDEF"].table.MarkAttachClassDef.classDefs["mydot_below"]
    pair = buildPairPosGlyphs({("myna", "mydot_below"): (buildValue({"XAdvance": 104}), None)},
                              font.getReverseGlyphMap())
    n = len(lookups)
    _attach(table, {"mym2"}, "dist", [n])
    lookups.append(buildLookup(pair, flags=mark_class << 8))
    table.LookupList.LookupCount = len(lookups)
    order = [n, *range(n)]
    table.LookupList.subset_lookups(order)
    table.FeatureList.subset_lookups(order)
    if getattr(table, "FeatureVariations", None):
        table.FeatureVariations.subset_lookups(order)
    for record in table.FeatureList.FeatureRecord:
        record.Feature.LookupListIndex.sort()
    anchors[True].XCoordinate = target
    return True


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
