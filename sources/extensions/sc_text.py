"""Preserve the typed Unicode values when Sora SC is embedded in PDFs."""

from copy import deepcopy

from fontTools.otlLib.builder import buildLookup, buildSinglePos, buildValue
from fontTools.varLib.builder import buildVarData, buildVarDevTable
from fontTools.varLib.featureVars import buildFeatureRecord, sortFeatureList


# Half the difference between Sora's Latin advance and a full em, and
# the rise needed to put the three dots on the capital midline.
ELLIPSIS_OFFSETS = {100: (124, 338), 400: (97, 304), 800: (64, 266)}


def prepare(masters):
    """Keep the Unicode-encoded tone marks attached to syllabic M and N."""
    for weight, font in masters.items():
        # Some PDF readers consult the embedded font's reverse cmap, even
        # when /ActualText is present. Unencoded .case marks become NUL.
        rule = "sub @Uppercase @Markscomb' by @MarkscombCase;"
        if font.features.text.count(rule) != 1:
            raise ValueError("Review the uppercase combining mark substitutions")
        exceptions = "ignore sub M [macroncomb gravecomb caroncomb]', N macroncomb';"
        font.features.text = font.features.text.replace(rule, exceptions + "\n\t" + rule)

        # Position a zero-width mark primarily with its left sidebearing.
        # This avoids large pen jumps that PDF readers interpret as spaces.
        # Move anchors with their outlines and compensate in composites.
        shift = {100: 500, 400: 550, 800: 640}[weight]
        shifts = {"gravecomb": shift, "caroncomb": shift,
                  "macroncomb": {100: 495, 400: 530, 800: 580}[weight]}
        for name, dx in shifts.items():
            font[name].move((-dx, 0))
        for glyph in font:
            for part in glyph.components:
                if part.baseGlyph in shifts:
                    if tuple(part.transformation)[:4] != (1, 0, 0, 1):
                        raise ValueError(f"Unexpected transformed accent in {glyph.name}")
                    part.move((shifts[part.baseGlyph], 0))

        dots = font["ellipsis"]
        dx, dy = ELLIPSIS_OFFSETS[weight]
        if dots.width + 2 * dx != 1000:
            raise ValueError("Review Sora SC ellipsis metrics")
        dots.move((dx, dy))
        dots.width = 1000


def position_ellipsis(font):
    """Restore Sora's proportional ellipsis outside Han text using GPOS."""
    # U+2026 and the mathematical U+22EF must stay distinct. Substituting
    # one for the other makes an exported Chinese ellipsis copy as ⋯⋯.
    # Keep the nominal glyph at one em so repeated dots copy without a
    # spurious word space. Apply the inverse of the master shifts in Latin.
    table = font["GPOS"].table
    scripts = table.ScriptList.ScriptRecord
    han = deepcopy(next(s for s in scripts if s.ScriptTag == "DFLT"))
    han.ScriptTag = "hani"

    store = font["GDEF"].table.VarStore
    regions = [r.VarRegionAxis[0].PeakCoord for r in store.VarRegionList.Region]
    idx = len(store.VarData) << 16
    x, y = ELLIPSIS_OFFSETS[400]
    delta_x = [x - ELLIPSIS_OFFSETS[w][0] for w in (100, 800)]
    delta_y = [y - ELLIPSIS_OFFSETS[w][1] for w in (100, 800)]
    store.VarData.append(buildVarData([regions.index(-1), regions.index(1)],
                                      [delta_x, delta_y, [2 * d for d in delta_x]]))
    store.VarDataCount = len(store.VarData)
    value = buildValue(dict(XPlacement=-x, YPlacement=-y, XAdvance=-2*x,
                            XPlaDevice=buildVarDevTable(idx), YPlaDevice=buildVarDevTable(idx + 1),
                            XAdvDevice=buildVarDevTable(idx + 2)))
    adjust = {font.getBestCmap()[0x2026]: value}
    lookup = buildLookup(buildSinglePos(adjust, font.getReverseGlyphMap()), table="GPOS")
    feature = buildFeatureRecord("dist", [len(table.LookupList.Lookup)])
    table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    for script in scripts:
        for lang in [script.Script.DefaultLangSys, *(r.LangSys for r in script.Script.LangSysRecord)]:
            lang.FeatureIndex.append(len(table.FeatureList.FeatureRecord))
            lang.FeatureCount = len(lang.FeatureIndex)
    scripts.append(han)
    scripts.sort(key=lambda s: s.ScriptTag)
    table.ScriptList.ScriptCount = len(scripts)
    table.FeatureList.FeatureRecord.append(feature)
    table.FeatureList.FeatureCount = len(table.FeatureList.FeatureRecord)
    sortFeatureList(table)
    for script in scripts:
        for lang in [script.Script.DefaultLangSys, *(r.LangSys for r in script.Script.LangSysRecord)]:
            lang.FeatureIndex.sort()
