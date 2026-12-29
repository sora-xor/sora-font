"""Apply the full family's final layout rules to a compiled export."""

from fontTools.ttLib.tables.otTables import FeatureParamsStylisticSet
from fontTools.varLib.featureVars import buildFeatureRecord, sortFeatureList


LANGUAGE_SETS = (
    ("ss02", "CRT", "Crimean Tatar dotted i"),
    ("ss03", "MOL", "Romanian comma below"),
)


def _latin_systems(table):
    scripts = {r.ScriptTag: r.Script for r in table.ScriptList.ScriptRecord}
    latin = {r.LangSysTag.strip(): r.LangSys for r in scripts["latn"].LangSysRecord}
    return latin, [scripts["DFLT"].DefaultLangSys, scripts["latn"].DefaultLangSys, *latin.values()]


def _localized_lookups(records, system):
    feature, = (records[i].Feature for i in system.FeatureIndex if records[i].FeatureTag == "locl")
    return feature.LookupListIndex


def has_language_sets(font):
    """Accept earlier releases with neither set, and validate any new bindings."""
    table = font["GSUB"].table
    records = table.FeatureList.FeatureRecord
    tags = {tag for tag, _, _ in LANGUAGE_SETS}
    if not any(r.FeatureTag in tags for r in records):
        return False
    latin, targets = _latin_systems(table)
    for tag, language, label in LANGUAGE_SETS:
        indices = [i for i, r in enumerate(records) if r.FeatureTag == tag]
        if len(indices) != 1:
            raise ValueError(f"Expected one Sora feature for {tag}, found {len(indices)}")
        index = indices[0]
        feature = records[index].Feature
        params = feature.FeatureParams
        if (not params or font["name"].getDebugName(params.UINameID) != label
                or feature.LookupListIndex != _localized_lookups(records, latin[language])
                or any(system.FeatureIndex.count(index) != 1 for system in targets)):
            raise ValueError(f"Conflicting Sora feature {tag}")
    return True


def add_language_sets(font):
    """Expose Latin locl lookups to clients that cannot select CRT or MOL.

    Reuse the original lookup indices so the dotted i is substituted before
    ligatures. No default feature, encoded character or glyph needs to change.
    Call after assigning the family, axis and instance names.
    """
    if has_language_sets(font):
        return
    table = font["GSUB"].table
    records = table.FeatureList.FeatureRecord
    latin, targets = _latin_systems(table)
    for tag, language, label in LANGUAGE_SETS:
        record = buildFeatureRecord(tag, list(_localized_lookups(records, latin[language])))
        params = FeatureParamsStylisticSet()
        params.Version = 0
        params.UINameID = font["name"].addName(label, platforms=((3, 1, 0x409),))
        record.Feature.FeatureParams = params
        index = len(records)
        records.append(record)
        for lang in targets:
            lang.FeatureIndex.append(index)
            lang.FeatureCount = len(lang.FeatureIndex)
    table.FeatureList.FeatureCount = len(records)
    sortFeatureList(table)
    for lang in targets:
        lang.FeatureIndex.sort()


def share_localized_forms(font):
    """Attach the existing Latin substitutions to every intended language.

    The original Glyphs features declare several languages in a row. Only the
    final language in each group receives the following substitution. Share
    the already compiled feature rather than copying or reordering lookups.
    """
    table = font["GSUB"].table
    features = table.FeatureList.FeatureRecord
    latin = next(r.Script for r in table.ScriptList.ScriptRecord if r.ScriptTag == "latn")
    languages = {r.LangSysTag.strip(): r.LangSys for r in latin.LangSysRecord}
    for source, targets in (("MOL", ("ROM",)), ("TRK", ("AZE", "CRT", "KAZ", "TAT"))):
        index, = (i for i in languages[source].FeatureIndex if features[i].FeatureTag == "locl")
        for tag in targets:
            lang = languages[tag]
            if index in lang.FeatureIndex:
                continue
            if any(features[i].FeatureTag == "locl" for i in lang.FeatureIndex):
                raise ValueError(f"Review existing Latin locl feature for {tag}")
            lang.FeatureIndex = sorted([*lang.FeatureIndex, index])
            lang.FeatureCount = len(lang.FeatureIndex)


def apply(font):
    from . import context_fractions, latin_attachment
    from . import main_arabic_spacing, main_deva_spacing, main_latin_anchors
    from . import main_bengali_boundary, main_khmer_spacing
    from . import main_ethiopic_spacing, main_thai_tibetan, main_tabular

    share_localized_forms(font)
    context_fractions.apply(font)
    main_latin_anchors.apply(font)
    latin_attachment.apply(font)
    main_deva_spacing.apply(font)
    main_arabic_spacing.apply(font)
    main_khmer_spacing.apply(font)
    main_bengali_boundary.apply(font)
    main_ethiopic_spacing.apply(font)
    main_thai_tibetan.apply(font)
    main_tabular.apply(font)
    # Measure the final advance set, including unencoded glyphs in the CFF.
    font["OS/2"].recalcAvgCharWidth(font)
