"""Fit Taiwanese and Hong Kong forms to Sora's upright and italic masters."""

from fontTools.fontBuilder import FontBuilder

from . import hanzi, rare_hanzi, tc_capitals, tc_forms, tc_legacy, tc_metadata, tc_spacing, tc_symbols
from .japanese import SLANT, WEIGHTS, fit, full_alphanumeric, variations
from .japanese_layout import add_features, prioritize_widths


def repertoire(c):
    # Include phonetics, kana, Greek and technical symbols encoded by Big5
    # and its extensions. Keep Sora's Latin, Pinyin and Cyrillic in the cmap.
    return (0x2E80 <= c <= 0x312F or 0x31A0 <= c <= 0x31FF
            or 0x3220 <= c <= 0x325F or 0x3280 <= c <= 0x9FFF
            or 0xF900 <= c <= 0xFAFF or 0xFE10 <= c <= 0xFE6F
            or 0xFF01 <= c <= 0xFF65 or 0xFFE0 <= c <= 0xFFEE
            or 0x1F200 <= c <= 0x1F2FF or 0x20000 <= c <= 0x323AF
            or 0x391 <= c <= 0x3C9 or 0x2100 <= c <= 0x25FF
            or chr(c) in "ɑɡˇˉˊˋ˙˪˫ẾếỀề‥‧‵※⋯★☆☉♀♁♂✽·…―‘’“”")


def substitutions(source, lang, tag, keep):
    """Extract single substitutions for one source language, by tag rather than lookup number."""
    table = source["GSUB"].table
    script = next(r.Script for r in table.ScriptList.ScriptRecord if r.ScriptTag == "hani")
    language = next(r.LangSys for r in script.LangSysRecord if r.LangSysTag == lang)
    result = {}
    for index in language.FeatureIndex:
        feature = table.FeatureList.FeatureRecord[index]
        if feature.FeatureTag != tag:
            continue
        for i in feature.Feature.LookupListIndex:
            for sub in table.LookupList.Lookup[i].SubTable:
                mapping = getattr(sub, "ExtSubTable", sub).mapping
                result.update((a, b) for a, b in mapping.items() if a in keep and a != b)
    return result


def symbol(char, sets, latin, italic):
    masters = [tc_symbols.draw(char, weight, glyphs, latin, italic)
               for weight, glyphs in zip(WEIGHTS, sets, strict=True)]
    (thin, lo), (regular, width), (bold, hi) = masters
    for glyph in (thin, bold):
        if glyph.flags != regular.flags or glyph.endPtsOfContours != regular.endPtsOfContours:
            raise ValueError(f"Incompatible phonetic masters for {char}")
    changes = variations(regular, thin.coordinates, bold.coordinates)
    for change, advance in zip(changes, (lo, hi), strict=True):
        # Unlike the ideographs, the phonetic letters vary in advance.
        change.coordinates[-3] = (advance - width, 0)
    return regular, changes, width


def extend_rare(font, sources, characters, italic):
    """Keep the same Latin text and vertical metrics in the fallback face."""
    if "HVAR" in font:
        del font["HVAR"]
    cmap = font.getBestCmap().copy()
    rare_hanzi.add_missing(font, cmap, sources, SLANT if italic else 0, characters, "tc")
    separate_ideographs(font, cmap)
    tc_legacy.add(font, cmap, italic)
    # An empty list would write an invalid zero-record cmap format 14.
    finish(font, cmap, None)


def separate_ideographs(font, cmap, localized=None):
    """Keep PDF text extractable when a radical and a Han letter look alike.

    PDF writers may derive ToUnicode from the first character for a glyph ID.
    Give each ideograph its own ID, reusing the drawing and weight deltas.
    """
    glyf, widths, changes = font["glyf"], font["hmtx"], font["gvar"].variations
    seen = set()
    for cp, glyph in sorted(cmap.items()):
        if glyph in seen and (0x2E80 <= cp < 0x3000 or 0x3400 <= cp <= 0x9FFF
                              or 0xF900 <= cp <= 0xFAFF or cp >= 0x20000):
            alias = f"tc.alias{cp:X}"
            glyf[alias] = glyf[glyph]
            widths[alias] = widths[glyph]
            changes[alias] = changes[glyph]
            cmap[cp] = alias
            if localized is not None and glyph in localized:
                localized[alias] = localized[glyph]
        seen.add(glyph)


def separate_localized(font, cmap, localized):
    """Keep regional glyphs unique to their source text in Core Text PDFs."""
    glyf, widths, changes = font["glyf"], font["hmtx"], font["gvar"].variations
    used = set(cmap.values())
    for cp, base in sorted(cmap.items()):
        alternate = localized.get(base)
        if alternate is None or cp < 0x2E80:
            continue
        if alternate in used:
            alias = f"tc.regional{cp:X}"
            glyf[alias] = glyf[alternate]
            widths[alias] = widths[alternate]
            changes[alias] = changes[alternate]
            localized[base] = alias
        used.add(alternate)


def production_names(font, cmap, variants, alternates, punctuation=None):
    """Give print workflows Unicode-derived names even for localized glyphs."""
    post = font["post"]
    if post.formatType != 2.0:
        raise ValueError("Expected the named Sora core")
    names = post.mapping
    for cp, glyph in sorted(cmap.items()):
        if glyph.startswith("tc."):
            names.setdefault(glyph, f"uni{cp:04X}" if cp <= 0xFFFF else f"u{cp:X}")
    for cp, selector, alternate in variants or ():
        if alternate:
            base = cmap[cp]
            names.setdefault(alternate, f"{names.get(base, base)}.vs{selector:X}")
    for mapping, suffix in alternates:
        for base, alternate in mapping.items():
            names.setdefault(alternate, f"{names.get(base, base)}.{suffix}")
    # These seven full-width forms also serve as encoded symbols or variation
    # sequences. Preserve their 2.100 PostScript names after naming the vertical
    # alternates, which are based on the Unicode and variation sequence names.
    for base, alternate in (punctuation or {}).items():
        names[alternate] = f"{names.get(base, base)}.loclZHH"
    order = font.getGlyphOrder()
    if len({names.get(n, n) for n in order}) != len(order):
        raise ValueError("Duplicate Sora TC PostScript glyph names")


def finish(font, cmap, variants, alternates=(), punctuation=None):
    glyf = font["glyf"]
    font.setGlyphOrder(glyf.glyphOrder)
    if len(glyf.glyphOrder) > 65535:
        raise ValueError("Sora TC exceeds the TrueType glyph limit")
    production_names(font, cmap, variants, alternates, punctuation)
    fb = FontBuilder(font=font)
    fb.setupCharacterMap(cmap, variants)
    # The unsplit vertical kana repeat marks span two cells. Their centers
    # fall on the boundary between those cells, one half-em below normal.
    double = {cmap[cp] for cp in (0x3031, 0x3032) if cp in cmap}
    vertical = {}
    for name in font.getGlyphOrder():
        advance = 2000 if name in double else 1000
        vertical[name] = advance, 365 + advance // 2 - getattr(glyf[name], "yMax", 0)
    fb.setupVerticalMetrics(vertical)
    fb.setupVerticalHeader(ascent=500, descent=-500, caretSlopeRun=1)
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    for cp in (0x302A, 0x302B, 0x302C, 0x302D, 0x3099, 0x309A):
        if cp in cmap:
            classes[cmap[cp]] = 3
    os2 = font["OS/2"]
    # Match the two families even when a legacy renderer uses these for
    # line spacing. The tallest marks reach +1247 and -497 at ExtraBold.
    os2.usWinAscent, os2.usWinDescent = 1250, 500
    tc_metadata.finish(font, extension=variants is None)


def extend(font, source, rare, characters, italic):
    if font["head"].unitsPerEm != 1000 or source["head"].unitsPerEm != 1000:
        raise ValueError("Expected 1000 units per em")
    skew = SLANT if italic else 0
    latin = font.getBestCmap()
    sets = [font.getGlyphSet(location={"wght": weight}) for weight in WEIGHTS]
    # Keep proportional quotes, dots and dashes in English. Use full-em,
    # vertically centered punctuation in Han runs, including mixed text.
    shared = "‘’“”·…"
    keep = set(map(ord, shared + "ˇ˙"))
    cmap = {c: g for c, g in source.getBestCmap().items()
            if repertoire(c) and (c not in latin or c in keep)}
    selectors = next(t.uvsDict for t in source["cmap"].tables if t.format == 14)
    uvs = [(c, sel, g) for sel, rows in selectors.items() for c, g in rows if c in cmap]
    names = set(cmap.values())
    hk = substitutions(source, "ZHH ", "locl", names)
    taiwan = substitutions(source, "ZHT ", "locl", names)
    hk = {a: b for a, b in hk.items() if taiwan.get(a) != b}
    names.update(hk.values())
    names.update(g for _, _, g in uvs if g)
    vertical = substitutions(source, "ZHT ", "vert", names)
    names.update(vertical.values())
    rename = {g: "tc." + g for g in names}
    drawings = {cmap[ord(c)]: c for c in tc_forms.HAN + tc_forms.MARKS + tc_forms.ROUND}
    common = {cmap[ord(c)]: c for c in hanzi.CHARACTERS if c not in tc_forms.HAN}
    letters = {cmap[c + 0xFEE0]: latin[c] for c in range(33, 127)
               if chr(c).isalnum() or chr(c) in "!?#$%&"}
    glyf, hmtx, gvar = font["glyf"], font["hmtx"], font["gvar"].variations
    # Sora's variable advance deltas are already in gvar. Do not let the
    # final HVAR entry propagate to the new fixed-width ideographs.
    if "HVAR" in font:
        del font["HVAR"]

    def add(name, glyph, changes, width):
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        hmtx[name] = width, glyph.xMin
        gvar[name] = changes

    for i, name in enumerate(sorted(names, key=source.getGlyphID)):
        if i % 5000 == 0:
            print(f"Drawing Sora TC {i:,} / {len(names):,}", flush=True)
        width = source["hmtx"][name][0]
        if name in letters:
            glyph, changes = full_alphanumeric(sets, letters[name])
        elif name in drawings:
            glyph, changes = tc_forms.masters(drawings[name], sets, latin[ord("O")], skew)
        elif name in common:
            glyph, changes = hanzi.masters(common[name], skew)
        else:
            # Open drawings can take more of the Latin stem weight. Taper
            # the adjustment for crowded characters to preserve white space.
            contours = source["glyf"][name].numberOfContours
            density = min(1, max(0, (contours - 5) / 15))
            positions = (0, .435 - .045 * density, .875 - .075 * density)
            glyph, changes = fit(source, name, width, skew, positions=positions)
        add(rename[name], glyph, changes, width)

    mapped = {c: rename[g] for c, g in cmap.items()}
    for char in tc_symbols.CHARACTERS:
        if ord(char) not in latin:
            name = f"tc.uni{ord(char):04X}"
            add(name, *symbol(char, sets, latin, italic))
            mapped[ord(char)] = name
    combined = latin | mapped
    for char in shared:
        combined[ord(char)] = latin[ord(char)]
    # FE01 requests full-em quotation marks even when the nominal character
    # comes from Sora. FE00 selects a separate proportional alternate.
    variants = [(c, sel, mapped[c] if chr(c) in "‘’“”" and sel == 0xFE01 else rename.get(g))
                for c, sel, g in uvs]
    rare_hanzi.add_missing(font, combined, rare, skew, characters, "tc")

    def remap(mapping):
        return {rename[a]: rename[b] for a, b in mapping.items()}

    full = {latin[c]: mapped[c + 0xFEE0] for c in range(33, 127)}
    full[latin[32]] = mapped[0x3000]
    half = {v: k for k, v in full.items()}
    punctuation = {latin[ord(c)]: mapped[ord(c)] for c in shared}
    punctuation[latin[0x2014]] = mapped[0x2015]
    full.update(punctuation)
    vert = remap(vertical)
    regional = remap(hk)
    tc_capitals.add(font, combined, italic)
    separate_ideographs(font, combined, regional)
    separate_localized(font, combined, regional)
    tc_legacy.add(font, combined, italic)
    finish(font, combined, variants, ((regional, "loclZHH"), (vert, "vert")), punctuation)
    vert.update({a: vert[b] for a, b in punctuation.items() if b in vert})
    add_features(font, ccmp={}, vert=vert, half=half, full=full, pairs={}, historical={},
                 script_tags=("hani", "bopo", "kana"),
                 localized={"hani": [(("ZHH ", "ZHTM"), punctuation | regional),
                                     (("dflt", "ZHT "), punctuation)]})
    prioritize_widths(font)
    position_zhuyin(font, combined, vert)
    tc_spacing.add(font)


def position_zhuyin(font, cmap, vert):
    """Position tone marks and checked finals beside vertical Zhuyin."""
    from fontTools.otlLib.builder import buildLookup, buildSinglePos, buildValue
    from fontTools.varLib.featureVars import buildFeatureRecord, sortFeatureList

    def side(x, y):
        return buildValue({"XPlacement": x, "YPlacement": y, "YAdvance": -1000})

    # Non-neutral tones sit at the upper right of the preceding cell.
    # The rotated tone glyphs have zero horizontal advance. The extended
    # tones and final consonants start 300 units farther to the left.
    adjust = {vert[cmap[ord(c)]]: side(480, 1360) for c in "ˇˊˋ"}
    adjust.update({cmap[ord(c)]: side(780, 1360) for c in "˪˫"})
    adjust.update({cmap[ord(c)]: side(800, 1000) for c in "ㆴㆵㆶㆷㆻ"})
    adjust[vert[cmap[0x02D9]]] = buildValue({"YAdvance": -500})
    # Combining marks already have zero advance through GDEF. Move them
    # from the horizontal origin to the preceding vertical cell.
    for cp in (0x302A, 0x302B, 0x302C, 0x302D, 0x3099, 0x309A):
        adjust[cmap[cp]] = buildValue({"XPlacement": 500, "YPlacement": 1000})

    table = font["GPOS"].table
    lookup = buildLookup(buildSinglePos(adjust, font.getReverseGlyphMap()), table="GPOS")
    feature = buildFeatureRecord("vert", [len(table.LookupList.Lookup)])
    table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    for script in table.ScriptList.ScriptRecord:
        if script.ScriptTag in ("DFLT", "bopo", "hani", "kana"):
            lang = script.Script.DefaultLangSys
            lang.FeatureIndex.append(len(table.FeatureList.FeatureRecord))
            lang.FeatureCount = len(lang.FeatureIndex)
    table.FeatureList.FeatureRecord.append(feature)
    table.FeatureList.FeatureCount = len(table.FeatureList.FeatureRecord)
    sortFeatureList(table)
