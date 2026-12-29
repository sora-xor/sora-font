"""Keep Bold Urdu attachments in design units in Excel for Windows."""

from copy import deepcopy
from io import BytesIO

from fontTools.ttLib import TTFont
from fontTools.varLib import featureVars
from fontTools.varLib.instancer import AxisLimits, instantiateOTL


def bold_attachments(source):
    """Return a variable export with precomputed cursive and mark anchors at 700.

    Excel applies the variation part of an anchor in pixels. For example, a
    97-unit change to a seen entry can add 97 pixels to a 16 pt word. Use an
    OpenType feature variation at the exact Bold coordinate. Other weights
    and engines without feature variations retain the original lookups.
    """
    # The original font also supplies the static faces. Only the TTF and
    # WOFF2 variable exports need this change.
    data = BytesIO()
    source.save(data)
    data.seek(0)
    font = TTFont(data, recalcTimestamp=False, recalcBBoxes=False)
    gpos = font["GPOS"].table
    if [a.axisTag for a in font["fvar"].axes] != ["wght"] or getattr(gpos, "FeatureVariations", None):
        raise ValueError("Unexpected compact Urdu variation model")

    # Resolve the actual anchor data through the same instancer as the
    # static fonts, without rounding the variable outlines or advances.
    bold = TTFont()
    bold.setGlyphOrder(font.getGlyphOrder())
    for tag in ("fvar", "avar", "GDEF", "GPOS"):
        if tag in font:
            bold[tag] = deepcopy(font[tag])
    limits = AxisLimits({"wght": 700}).normalize(bold)
    instantiateOTL(bold, limits)
    resolved = bold["GPOS"].table.LookupList.Lookup
    lookups = gpos.LookupList.Lookup
    features = {i: record.Feature.LookupListIndex
                for i, record in enumerate(gpos.FeatureList.FeatureRecord)
                if record.FeatureTag in ("curs", "mark", "mkmk")}
    if len(resolved) != len(lookups) or len(features) != 3:
        raise ValueError("Unexpected compact Urdu attachment features")

    # Apply cursive positioning before mark attachment in both paths.
    remap = {}
    for index in sorted({i for ids in features.values() for i in ids}):
        remap[index] = len(lookups)
        lookups.append(resolved[index])
    gpos.LookupList.LookupCount = len(lookups)
    substitutions = [featureVars.buildFeatureTableSubstitutionRecord(i, [remap[n] for n in ids])
                     for i, ids in features.items()]
    coordinate = limits["wght"].default
    condition = featureVars.buildConditionTable(0, coordinate, coordinate)
    record = featureVars.buildFeatureVariationRecord([condition], substitutions)
    gpos.Version = 0x00010001
    gpos.FeatureVariations = featureVars.buildFeatureVariations([record])
    return font
