"""Add CJK substitutions without recompiling Sora's existing layout tables."""

from copy import deepcopy
from itertools import batched

from fontTools.otlLib.builder import (
    buildLigatureSubstSubtable, buildLookup, buildMultipleSubstSubtable, buildSingleSubstSubtable,
)
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.featureVars import sortFeatureList


def add_features(font, *, ccmp, vert, half, full, pairs, historical,
                 script_tags=("hani", "kana"), localized=None, expansions=None):
    table = font["GSUB"].table
    scripts = table.ScriptList.ScriptRecord
    features = table.FeatureList.FeatureRecord
    lookups = table.LookupList.Lookup

    default = next(s for s in scripts if s.ScriptTag == "DFLT")
    for tag in script_tags:
        if not any(s.ScriptTag == tag for s in scripts):
            script = deepcopy(default)
            script.ScriptTag = tag
            scripts.append(script)
    scripts.sort(key=lambda s: s.ScriptTag)
    table.ScriptList.ScriptCount = len(scripts)
    languages = []
    for record in scripts:
        if record.Script.DefaultLangSys:
            languages.append(record.Script.DefaultLangSys)
        languages.extend(r.LangSys for r in record.Script.LangSysRecord)

    def lookup(mapping, ligatures=False):
        if not mapping:
            return None
        if ligatures:
            parts = [buildLigatureSubstSubtable(mapping)]
        else:
            # Even a nonuniform 30k-glyph hwid map must fit 16-bit offsets
            # within each subtable. Extension lookups address the parts.
            parts = [buildSingleSubstSubtable(dict(group)) for group in batched(mapping.items(), 12000)]
        lookups.append(buildLookup(parts, table="GSUB", extension=len(parts) > 1))
        return len(lookups) - 1

    def register(tag, *indices):
        indices = [i for i in indices if i is not None]
        if not indices:
            return
        # Append to Sora's ccmp so each language has one ccmp feature.
        existing = [i for i, r in enumerate(features) if r.FeatureTag == tag]
        if not existing:
            record = ot.FeatureRecord()
            record.FeatureTag = tag
            record.Feature = ot.Feature()
            record.Feature.FeatureParams = None
            record.Feature.LookupListIndex = []
            existing.append(len(features))
            features.append(record)
        for index in existing:
            feature = features[index].Feature
            feature.LookupListIndex.extend(indices)
            feature.LookupCount = len(feature.LookupListIndex)
        for lang in languages:
            if not any(i in lang.FeatureIndex for i in existing):
                lang.FeatureIndex.append(existing[0])
                lang.FeatureCount = len(lang.FeatureIndex)

    register("ccmp", lookup(ccmp, ligatures=True))
    for tag, mapping in historical.items():
        register(tag, lookup(mapping))
    # Compose voiced half-width pairs before expanding individual characters.
    width_lookups = [lookup(pairs, ligatures=True), lookup(full)]
    if expansions:
        width_lookups.append(len(lookups))
        lookups.append(buildLookup([buildMultipleSubstSubtable(expansions)], table="GSUB"))
    register("fwid", *width_lookups)
    register("hwid", lookup(half))
    vertical = lookup(vert)
    register("vert", vertical)
    register("vrt2", vertical)
    if localized:
        # Keep regional substitutions out of the shared feature records.
        # Cloning the default language retains width and vertical features.
        for script_tag, variants in localized.items():
            script = next(s.Script for s in scripts if s.ScriptTag == script_tag)
            for language_tags, mapping in variants:
                record = ot.FeatureRecord()
                record.FeatureTag = "locl"
                record.Feature = ot.Feature()
                record.Feature.FeatureParams = None
                record.Feature.LookupListIndex = [lookup(mapping)]
                record.Feature.LookupCount = 1
                targets = []
                for tag in language_tags:
                    if tag == "dflt":
                        targets.append(script.DefaultLangSys)
                    else:
                        lang = ot.LangSysRecord()
                        lang.LangSysTag = tag
                        lang.LangSys = deepcopy(script.DefaultLangSys)
                        script.LangSysRecord.append(lang)
                        languages.append(lang.LangSys)
                        targets.append(lang.LangSys)
                for lang in targets:
                    lang.FeatureIndex.append(len(features))
                    lang.FeatureCount = len(lang.FeatureIndex)
                features.append(record)
            script.LangSysRecord.sort(key=lambda r: r.LangSysTag)
            script.LangSysCount = len(script.LangSysRecord)
    table.LookupList.LookupCount = len(lookups)
    table.FeatureList.FeatureCount = len(features)
    sortFeatureList(table)
    for lang in languages:
        lang.FeatureIndex.sort()


def prioritize_widths(font):
    """Convert ASCII widths before Sora forms ligatures or alternate figures."""
    from fontTools import subset  # Registers subset_lookups on GSUB.

    gsub = font["GSUB"]
    widths = [i for record in gsub.table.FeatureList.FeatureRecord
              if record.FeatureTag in ("fwid", "hwid") for i in record.Feature.LookupListIndex]
    # Keep every lookup. The subsetter remaps feature and contextual lookup
    # references, so narrowing text also restores ordinary Sora shaping.
    gsub.subset_lookups(widths + [i for i in range(gsub.table.LookupList.LookupCount) if i not in widths])
