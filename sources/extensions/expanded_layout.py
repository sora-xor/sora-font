"""Append fitted, disjoint scripts without replacing Sora's existing layout."""

from io import BytesIO
from unicodedata import normalize

from fontTools.merge import layout as _layout  # noqa: F401  registers mapLookups and mapFeatures
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont
from fontTools.varLib.builder import buildVarData
from fontTools.varLib.featureVars import sortFeatureList
from fontTools.varLib.instancer import instantiateVariableFont

from metadata import EXPANDED_VERSION as VERSION
from .script_sources import GREEK_MARKS, SCRIPTS, SHARED
from .static_contours import merge_overlaps


def revision(font):
    name = font["name"]
    for record in name.names:
        if record.nameID == 5:
            record.string = "Version " + VERSION
        if record.nameID == 3:
            record.string = VERSION + ";" + record.toUnicode().split(";", 1)[1]
    font["head"].fontRevision = float(VERSION)
    if "CFF " in font:
        font["CFF "].cff.topDictIndex[0].version = VERSION


def _variation_store(font, donor):
    src = getattr(donor["GDEF"].table, "VarStore", None)
    if not src:
        return
    old = font["GDEF"].table.VarStore
    # All donors are already normalized on the same single weight axis.
    # Remap outer indices in device tables and region numbers independently.
    remap = {}
    for i, data in enumerate(src.VarData):
        for j in range(data.ItemCount):
            remap[(i << 16) + j] = ((old.VarDataCount + i) << 16) + j
        data.VarRegionIndex = [old.VarRegionList.RegionCount + r for r in data.VarRegionIndex]
    for tag in ("GDEF", "GPOS"):
        donor[tag].table.remap_device_varidxes(remap)
    old.VarRegionList.Region.extend(src.VarRegionList.Region)
    old.VarRegionList.RegionCount = len(old.VarRegionList.Region)
    old.VarData.extend(src.VarData)
    old.VarDataCount = len(old.VarData)


def _layout_tables(font, donor, script, shared):
    _variation_store(font, donor)
    dst, src = font["GDEF"].table, donor["GDEF"].table
    if src.GlyphClassDef:
        for name, cls in src.GlyphClassDef.classDefs.items():
            if name not in shared:
                dst.GlyphClassDef.classDefs[name] = cls
    mark_base = max(dst.MarkAttachClassDef.classDefs.values(), default=0)
    if src.MarkAttachClassDef:
        for glyph, cls in src.MarkAttachClassDef.classDefs.items():
            if glyph not in shared and cls:
                dst.MarkAttachClassDef.classDefs[glyph] = cls + mark_base
    sets = dst.MarkGlyphSetsDef
    start = sets.MarkSetCount
    if getattr(src, "MarkGlyphSetsDef", None):
        sets.Coverage.extend(src.MarkGlyphSetsDef.Coverage)
        sets.MarkSetCount = len(sets.Coverage)
    if src.LigCaretList or src.AttachList:
        raise ValueError(f"Review new caret or attach data for {script}")
    for key in ("GSUB", "GPOS"):
        if key not in donor:
            continue
        incoming = donor[key].table
        target = font[key].table
        ll, fl, sl = target.LookupList, target.FeatureList, target.ScriptList
        lookup_map = range(ll.LookupCount, ll.LookupCount + incoming.LookupList.LookupCount)
        feature_map = range(fl.FeatureCount, fl.FeatureCount + incoming.FeatureList.FeatureCount)
        incoming.LookupList.mapLookups(lookup_map)
        incoming.LookupList.mapMarkFilteringSets(range(start, sets.MarkSetCount))
        for lookup in incoming.LookupList.Lookup:
            if lookup.LookupFlag >> 8:
                lookup.LookupFlag += mark_base << 8
        incoming.FeatureList.mapLookups(lookup_map)
        incoming.ScriptList.mapFeatures(feature_map)
        variations = getattr(incoming, "FeatureVariations", None)
        if variations:
            if getattr(target, "FeatureVariations", None):
                raise ValueError("Overlapping variation conditions need explicit composition")
            for rec in variations.FeatureVariationRecord:
                for subst in rec.FeatureTableSubstitution.SubstitutionRecord:
                    subst.FeatureIndex = feature_map[subst.FeatureIndex]
                    subst.Feature.mapLookups(lookup_map)
            target.Version = 0x10001
            target.FeatureVariations = variations
        for record in incoming.FeatureList.FeatureRecord:
            # Source stylistic sets must not take the IDs of the existing
            # Latin language options, or refer to discarded donor name IDs.
            if record.FeatureTag == "ss01":
                record.FeatureTag = {"Laoo": "ss08", "Orya": "ss09"}[script]
            params = record.Feature.FeatureParams
            if params is not None:
                label = donor["name"].getDebugName(params.UINameID)
                if not label:
                    raise ValueError(f"Missing name for {script} {record.FeatureTag}")
                params.UINameID = font["name"].addName(label, platforms=((3, 1, 0x409),))
        ll.Lookup.extend(incoming.LookupList.Lookup)
        fl.FeatureRecord.extend(incoming.FeatureList.FeatureRecord)
        sl.ScriptRecord.extend(incoming.ScriptList.ScriptRecord)
        ll.LookupCount, fl.FeatureCount, sl.ScriptCount = len(ll.Lookup), len(fl.FeatureRecord), len(sl.ScriptRecord)


def _charstring(top, name, glyph, width):
    # The fitted glyphs are already decomposed. T2CharStringPen converts
    # quadratic segments to cubics. Reverse TrueType contour direction.
    advance = None if width == top.Private.defaultWidthX else width - top.Private.nominalWidthX
    pen = T2CharStringPen(advance, None)
    glyph.draw(ReverseContourPen(pen), None)
    drawing = pen.getCharString(private=top.Private, globalSubrs=top.GlobalSubrs)
    chars = top.CharStrings
    chars.charStrings[name] = len(chars.charStringsIndex)
    chars.charStringsIndex.append(drawing)
    top.charset.append(name)
    top.numGlyphs = len(top.charset)
    bounds = BoundsPen(None)
    drawing.draw(bounds)
    return round(bounds.bounds[0]) if bounds.bounds else 0


def _append(font, path, tag):
    donor = TTFont(path, recalcTimestamp=False)
    if "fvar" not in font:
        instantiateVariableFont(donor, {"wght": font["OS/2"].usWeightClass}, inplace=True)
        # Reopen with a fresh glyph order below so every nested contextual
        # and positioning lookup sees the new names, including aliases.
        data = BytesIO()
        donor.save(data)
        donor = TTFont(data, recalcTimestamp=False)
    cmap = font.getBestCmap()
    chars = donor.getBestCmap()
    common = cmap.keys() & chars.keys()
    if common - SHARED - GREEK_MARKS:
        raise ValueError(f"Unexpected shared characters in {tag}: {common}")
    aliases = {chars[c]: cmap[c] for c in common}
    aliases[".notdef"] = ".notdef"
    # Namespace all unencoded glyphs as well, since the ten donors contain
    # identically named ligatures and mark variants.
    names = {n: aliases.get(n, f"{tag}.{i}") for i, n in enumerate(donor.getGlyphOrder())}
    donor.setGlyphOrder(list(names.values()))
    extra = [names[n] for n in names if n not in aliases]
    ordering = list(font.getGlyphOrder()) + extra
    if len(ordering) != len(set(ordering)):
        raise ValueError(f"Duplicate glyph in {tag}")
    # Decompile all glyph-indexed maps before changing the target order.
    metrics = font["hmtx"].metrics
    if "gvar" in font:
        gvar = font["gvar"].variations
    if "glyf" in font:
        glyf = font["glyf"]
    else:
        top = font["CFF "].cff.topDictIndex[0]
    for name in extra:
        glyph = donor["glyf"][name]
        width, bearing = donor["hmtx"][name]
        if "gvar" not in font and glyph.numberOfContours > 0:
            # Variable outlines keep their overlaps to stay compatible.
            glyph = merge_overlaps(glyph)
            bearing = glyph.xMin
        if "glyf" in font:
            glyf[name] = glyph
            if "gvar" in font:
                gvar[name] = donor["gvar"].variations[name]
        else:
            bearing = _charstring(top, name, glyph, width)
        metrics[name] = width, bearing
    font.setGlyphOrder(ordering)
    font["maxp"].numGlyphs = len(ordering)
    for sub in font["cmap"].tables:
        if sub.isUnicode() and sub.format in (4, 12):
            sub.cmap.update((cp, names[g]) for cp, g in chars.items()
                            if cp not in common and (sub.format == 12 or cp < 0x10000))
    # Aliased glyphs can precede the rest of the incoming repertoire. Sort
    # Coverage and its parallel arrays by final GID before moving lookups.
    donor.reorderGlyphs(sorted(donor.getGlyphOrder(), key=font.getGlyphID))
    _layout_tables(font, donor, tag, set(aliases.values()))
    return donor["name"].getDebugName(0)


def _greek_equivalents(font):
    # The Greek numeral sign normalizes to the modifier letter prime.
    # Several oxia vowels also have canonical tonos equivalents. Match
    # the default NFC spelling even in shapers that keep the input glyph.
    for table in font["cmap"].tables:
        if not table.isUnicode() or table.format not in (4, 12):
            continue
        cmap = table.cmap
        cmap[0x02B9] = cmap[0x0374]
        for cp in list(cmap):
            if cp == 0x0343 or 0x0370 <= cp <= 0x03FF or 0x1F00 <= cp <= 0x1FFF:
                canonical = normalize("NFC", chr(cp))
                if len(canonical) == 1:
                    cmap[cp] = cmap[ord(canonical)]


def original_advances(font):
    if "fvar" not in font:
        return None
    hvar = font["HVAR"].table
    # The subtable itself is lazy. Resolve its mapping against the old
    # glyph order now, before any names can inherit the last entry.
    if hvar.AdvWidthMap is None or hvar.LsbMap or hvar.RsbMap:
        raise ValueError("Expected Sora's explicit advance map without bearing maps")
    if len(hvar.AdvWidthMap.mapping) != len(font.getGlyphOrder()):
        raise ValueError("Incomplete original advance map")
    return hvar


def extend_advances(font, hvar):
    """Keep the master's HVAR indices and explicitly map every added glyph."""
    if hvar is None:
        return
    mapping = hvar.AdvWidthMap.mapping
    store = hvar.VarStore
    regions = {}
    for i, region in enumerate(store.VarRegionList.Region):
        axis, = region.VarRegionAxis
        regions[axis.StartCoord, axis.PeakCoord, axis.EndCoord] = i
    # gvar's last four points are the phantom points. An omitted phantom
    # delta is zero. The horizontal advance is right minus left, even for
    # glyphs that have no contours. Fixed-width figures get a zero row.
    rows = {}
    outer = len(store.VarData) << 16
    for glyph in font.getGlyphOrder():
        if glyph in mapping:
            continue
        deltas = [0] * len(regions)
        for var in font["gvar"].variations[glyph]:
            left, right = var.coordinates[-4:-2]
            deltas[regions[var.axes["wght"]]] += (right or (0, 0))[0] - (left or (0, 0))[0]
        mapping[glyph] = outer | rows.setdefault(tuple(deltas), len(rows))
    if rows:
        store.VarData.append(buildVarData(range(len(regions)), rows))
        store.VarDataCount = len(store.VarData)


def expand(font, fitted):
    italic = bool(font["head"].macStyle & 2)
    # Decode the original map before changing glyph order. A lazy read
    # afterwards would repeat its last entry across the added scripts.
    hvar = original_advances(font)
    copyright = [font["name"].getDebugName(0)]
    for script in SCRIPTS:
        name = script + ("-Italic" if italic else "") + ".ttf"
        copyright.append(_append(font, fitted / name, script))
    extend_advances(font, hvar)
    _greek_equivalents(font)
    for tag in ("GSUB", "GPOS"):
        table = font[tag].table
        records = table.ScriptList.ScriptRecord
        records.sort(key=lambda r: r.ScriptTag)
        if len(set(r.ScriptTag for r in records)) != len(records):
            raise ValueError(f"Overlapping scripts in {tag}")
        sortFeatureList(table)
        for r in records:
            for lang in [r.Script.DefaultLangSys] + [l.LangSys for l in r.Script.LangSysRecord]:
                if lang:
                    lang.FeatureIndex.sort()
    font["name"].setName("\n".join(copyright), 0, 3, 1, 0x409)
    font["meta"].data["slng"] += ", " + ", ".join(SCRIPTS)
    os2 = font["OS/2"]
    os2.recalcAvgCharWidth(font)
    os2.recalcCodePageRanges(font)
    os2.recalcUnicodeRanges(font)
    revision(font)
