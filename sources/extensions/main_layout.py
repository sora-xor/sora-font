"""Apply the full family's final layout rules to a compiled export."""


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
