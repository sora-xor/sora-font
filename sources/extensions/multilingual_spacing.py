"""Place selected neighbouring shapes without changing global letter spacing."""

from bisect import bisect_right
from collections import defaultdict

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.misc.roundTools import otRound
from fontTools.otlLib.builder import buildLookup, buildPairPosGlyphs, buildValue
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.builder import buildVarData, buildVarDevTable

from .multilingual_pairs import LETTER_PAIRS, GLYPH_PAIRS


def _languages(table):
    for record in table.ScriptList.ScriptRecord:
        script = record.Script
        if script.DefaultLangSys:
            yield record.ScriptTag, script.DefaultLangSys
        for item in script.LangSysRecord:
            yield record.ScriptTag, item.LangSys


def _attach(table, scripts, tag, indices):
    """Extend existing features, inserting missing ones in tag order."""
    records = table.FeatureList.FeatureRecord
    targets, missing = set(), []
    for script, lang in _languages(table):
        if script in scripts:
            features = [i for i in lang.FeatureIndex if records[i].FeatureTag == tag]
            if features:
                targets.update(features)
            else:
                missing.append(lang)
    for i in targets:
        feature = records[i].Feature
        feature.LookupListIndex.extend(indices)
        feature.LookupCount = len(feature.LookupListIndex)
    if not missing:
        return
    if getattr(table, 'FeatureVariations', None):
        raise ValueError('Cannot reindex conditional GPOS features')
    index = bisect_right([rec.FeatureTag for rec in records], tag)
    rec = ot.FeatureRecord()
    rec.FeatureTag = tag
    rec.Feature = ot.Feature()
    rec.Feature.FeatureParams = None
    rec.Feature.LookupListIndex = list(indices)
    rec.Feature.LookupCount = len(indices)
    records.insert(index, rec)
    table.FeatureList.FeatureCount = len(records)
    for _, lang in _languages(table):
        lang.FeatureIndex = [k + (k >= index) for k in lang.FeatureIndex]
        if index <= lang.ReqFeatureIndex < 0xFFFF:
            lang.ReqFeatureIndex += 1
    for lang in missing:
        lang.FeatureIndex.append(index)
        lang.FeatureIndex.sort()
        lang.FeatureCount = len(lang.FeatureIndex)


def _context(table, font, scripts, tag, rules):
    # Compile only the new rules so that the original script-specific lookup
    # order and all mark attachment classes survive unchanged.
    tmp = TTFont()
    tmp.setGlyphOrder(font.getGlyphOrder())
    code = 'feature ' + tag + ' {\n' + rules + '\n} ' + tag + ';'
    addOpenTypeFeaturesFromString(tmp, code, tables=['GPOS'])
    extra = tmp['GPOS'].table
    start = len(table.LookupList.Lookup)
    for lookup in extra.LookupList.Lookup:
        for sub in lookup.SubTable:
            if lookup.LookupType == 8 and sub.Format != 3:
                raise ValueError('Expected a coverage-based contextual rule')
            for record in getattr(sub, 'PosLookupRecord', ()):
                record.LookupListIndex += start
    table.LookupList.Lookup.extend(extra.LookupList.Lookup)
    indices = extra.FeatureList.FeatureRecord[0].Feature.LookupListIndex
    _attach(table, scripts, tag, [start + i for i in indices])


def _burmese_context(table, font):
    # Keep the descender of NYA away from the next *cluster* only when
    # it has a lower mark. The following consonant alone needs no change.
    _context(table, font, {'mym2'}, 'dist', '''
        pos mynya' <0 0 160 0> [mypa myka myca] my_u;
        pos mynya' <0 0 160 0> myca myanusvara my_u;
        pos mynya [comma semicolon]' <0 14 0 0>;
        pos mynya' <0 0 228 0> myma mymedial_ha;
        pos mynya' <0 0 335 0> myma mymedial_ya_ha;
    ''')


def _other_contexts(table, font, italic):
    # Hebrew and Arabic run right to left. Adjust the punctuation itself.
    # Inspect marks explicitly in the second lookup, including cantillation.
    tav = 'pos uni05EA <0 0 0 0> [comma semicolon] <0 0 32 0>;' if italic else ''
    _context(table, font, {'hebr', 'arab'}, 'kern', '''
        lookup BaseEdges {
            lookupflag IgnoreMarks;
            ''' + tav + '''
            pos [uni0626 uni0626.ur] <0 0 0 0> [endash emdash guillemotright] <0 0 40 0>;
            pos question uni062A.init <28 0 28 0>;
        } BaseEdges;
        lookup PointedEdges {
            lookupflag 0;
            pos [comma semicolon]' <28 0 28 0> [uni06440622 uni06440625] uni0650;
            pos [parenright braceright bracketright slash]' <166 0 166 0>
                [uni05D5 uni05D9] [uni05B4 uni05B7 uni05B8] [uni059A uni05AD];
            pos [comma semicolon bracketleft parenleft braceleft]' <126 0 126 0>
                [uni05D5 uni05D9] [uni05B4 uni05B7 uni05B8] [uni059A uni05AD];
            pos uni05DA uni05B8 uni05A5 [comma semicolon period ellipsis]' <0 0 108 0>;
            pos uni05DA uni05B8 uni05A5 [colon exclam endash emdash guillemotleft parenright uni05C3]' <0 0 72 0>;
            pos uni05BC uni0599 [parenleft slash]' <0 0 48 0>;
            pos uni05B9 braceleft' <0 0 24 0>;
            pos [uni05DF uni05E5] [uni05B1 uni05B2 uni05B3]' <-52 0 0 0>;
        } PointedEdges;
    ''')
    _burmese_context(table, font)
    _context(table, font, {'tibt'}, 'dist', '''
        pos [uni0F59 uni0F5A uni0F5B]' <0 0 84 0> [uni0F59 uni0F5A uni0F620FAB uni0F620FA1 uni0F56 uni0F40 uni0F68] uni0F7C.narrow;
        pos [uni0F59 uni0F5A uni0F5B]' <0 0 40 0> uni0F5A uni0F72.narrow;
        pos [uni0F59 uni0F5A uni0F5B]' <0 0 84 0> [uni0F7C.narrow uni0F72.narrow uni0F7A.narrow]
            [uni0F59 uni0F5A uni0F620FAB uni0F620FA1 uni0F56 uni0F40 uni0F68] uni0F7C.narrow;
        pos [uni0F59 uni0F5A uni0F5B]' <0 0 40 0> [uni0F7C.narrow uni0F72.narrow uni0F7A.narrow]
            uni0F5A uni0F72.narrow;
    ''')
    # The Manchu and Mongolian isolated forms have different descenders.
    # DirectWrite can use the default Mongolian NA even when mnc is requested.
    # Keep the lower combining sign clear with optional kerning turned off.
    _context(table, font, {'mong'}, 'mark', '''
        pos [u1828.N.init._isol u1839.F.init._isol u1841.Zr.init._isol] u18A9' <0 -64 0 0>;
        pos [u1828.N.init._isol.mnc u1836.Y.init._isol.mnc] u18A9' <0 -80 0 0>;
        pos u1867.Sp.init._isol.mnc u18A9' <0 -116 0 0>;
    ''')


def _pair_data(font, italic):
    cmap = font.getBestCmap()
    groups = defaultdict(dict)
    latin = groups[('kern', ('DFLT', 'latn', 'cyrl'), False)]
    for left, right, normal, *slanted in LETTER_PAIRS:
        values = slanted[0] if italic and slanted else normal
        if any(values):
            for a in left:
                for b in right:
                    latin[cmap[ord(a)], cmap[ord(b)]] = values

    for script, mark, left, right, values in GLYPH_PAIRS:
        tags = {'Deva': ('deva', 'dev2'), 'Beng': ('beng', 'bng2'),
                'Mymr': ('mym2',)}.get(script, (script.lower(),))
        tag = 'kern' if script in ('Thai', 'Mong') else 'dist'
        if not any(rec.ScriptTag in tags for rec in font['GPOS'].table.ScriptList.ScriptRecord):
            continue
        for a in left.split():
            for b in right.split():
                groups[tag, tags, mark][a, b] = values
    return groups


def _value(values, weight, move, offset, deltas):
    thin, regular, bold = values
    if weight is None:
        advance = regular
    else:
        end, span = (thin, 300) if weight < 400 else (bold, 400)
        advance = otRound(regular + (end - regular) * abs(weight - 400) / span)
    attrs = {'XAdvance': advance}
    if move:
        attrs['XPlacement'] = advance
    if weight is not None or thin == regular == bold:
        if not advance:
            return None
    else:
        pair = (thin - regular, bold - regular)
        device = buildVarDevTable(offset + deltas.setdefault(pair, len(deltas)))
        attrs['XAdvDevice'] = device
        if move:
            attrs['XPlaDevice'] = device
    return buildValue(attrs)


def apply(font):
    """Add the multilingual adjustments once to a compiled Sora desktop face."""
    if not {0x1820, 0x1000, 0x05D0, 0x0F40, 0x1780, 0x060C} <= font.getBestCmap().keys():
        return False
    table = font['GPOS'].table
    # A static TTF may inherit these rules from the VF. At lighter weights
    # the Mongolian punctuation pair is zero, so there may be no kern feature.
    records = table.FeatureList.FeatureRecord
    for script, lang in _languages(table):
        if script != 'mong':
            continue
        for i in lang.FeatureIndex:
            feature = records[i]
            if feature.FeatureTag == 'kern':
                return False
            if feature.FeatureTag != 'mark':
                continue
            for index in feature.Feature.LookupListIndex:
                for sub in table.LookupList.Lookup[index].SubTable:
                    sub = getattr(sub, 'ExtSubTable', sub)
                    if (isinstance(sub, ot.ChainContextPos) and sub.Format == 3
                            and sub.InputCoverage[0].glyphs == ['u18A9']):
                        return False
    italic = bool(font['head'].macStyle & 2)
    _other_contexts(table, font, italic)
    return _apply_pairs(font, table, _pair_data(font, italic))


def apply_burmese(font):
    """Use the same Myanmar rules in the compact family, once per face."""
    table = font['GPOS'].table
    records = table.FeatureList.FeatureRecord
    if any(records[i].FeatureTag == 'dist' for tag, lang in _languages(table)
           if tag == 'mym2' for i in lang.FeatureIndex):
        return False
    _burmese_context(table, font)
    pairs = {(a, b): values for script, mark, left, right, values in GLYPH_PAIRS
             if script == 'Mymr' and not mark for a in left.split() for b in right.split()}
    return _apply_pairs(font, table, {('dist', ('mym2',), False): pairs})


def _apply_pairs(font, table, groups):
    weight = None if 'fvar' in font else font['OS/2'].usWeightClass
    store = font['GDEF'].table.VarStore if weight is None else None
    offset = (len(store.VarData) << 16) if store else 0
    deltas = {}
    lookups = table.LookupList.Lookup
    for (tag, scripts, mark), pairs in groups.items():
        adjustments = {}
        for names, values in pairs.items():
            value = _value(values, weight, mark, offset, deltas)
            if value is not None:
                # Never change the zero advance of an attaching mark. Instead
                # move the glyph on its right and its trailing pen together.
                adjustments[names] = (None, value) if mark else (value, None)
        if adjustments:
            subs = buildPairPosGlyphs(adjustments, font.getReverseGlyphMap())
            _attach(table, scripts, tag, [len(lookups)])
            # In Bengali, kern only adjacent bases. Skipping over the dot in
            # য়? changes its attachment in Core Text at heavier weights.
            lookups.append(buildLookup(subs, flags=0 if mark or "bng2" in scripts else 8))
    table.LookupList.LookupCount = len(lookups)
    if deltas:
        peaks = [region.VarRegionAxis[0].PeakCoord for region in store.VarRegionList.Region]
        store.VarData.append(buildVarData([peaks.index(-1), peaks.index(1)], list(deltas)))
        store.VarDataCount = len(store.VarData)
    return True
