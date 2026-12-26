"""Fit the mainland Chinese repertoire to Sora's letterforms and weight axis."""

from fontTools.fontBuilder import FontBuilder

from . import hanzi, sc_text
from .japanese import SLANT, WEIGHTS, fit, full_alphanumeric
from .japanese_layout import add_features, prioritize_widths

# The Latin forms remain proportional in English text. In a Han run, use
# mainland quotation marks, a raised ellipsis and a continuous double dash.
LOCALIZED = "‘’“”·—…"
# Optically center punctuation in the leading half of the em. Raise
# descenders toward the foot of the ideographs beside them.
LEFT = {"！": (250, 0), "，": (240, 88), "．": (220, 28),
        "：": (250, 77), "；": (250, 77), "？": (296, 0)}


def chinese_codepoint(c):
    # Include the non-Han symbols and syllabaries used in GB 2312 and GBK.
    return (c in (0x251, 0x261) or 0x2C7 <= c <= 0x2DB or 0x391 <= c <= 0x3C9
            or 0x2010 <= c <= 0x27FF or 0x2E80 <= c <= 0x312F
            or 0x31A0 <= c <= 0x9FFF or 0xF900 <= c <= 0xFAFF
            or 0xFE10 <= c <= 0xFE6F or 0xFF01 <= c <= 0xFF60
            or 0xFFE0 <= c <= 0xFFE6 or 0x20000 <= c <= 0x323AF)


def vertical_forms(source, names):
    table = source["GSUB"].table
    script = next(s.Script for s in table.ScriptList.ScriptRecord if s.ScriptTag == "hani")
    language = next(r.LangSys for r in script.LangSysRecord if r.LangSysTag == "ZHS ")
    features = [table.FeatureList.FeatureRecord[i] for i in language.FeatureIndex]
    feature = next(r.Feature for r in features if r.FeatureTag == "vert")
    vertical = {}
    for index in feature.LookupListIndex:
        for sub in table.LookupList.Lookup[index].SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            vertical.update((a, b) for a, b in sub.mapping.items() if a in names and a != b)
    return vertical


def fit_sc(source, name, width, skew):
    # Use contour count as a continuous proxy for density. A four-stroke
    # character can carry nearly the weight of Sora H. Leave more room in
    # multi-part characters for the small counters at text sizes.
    count = source["glyf"][name].numberOfContours
    density = min(1, max(0, (count - 4) / 14))
    positions = (.012, .475 - .065*density, .925 - .10*density)
    scale = (.971 + .016*density, .92 + .02*density)
    return fit(source, name, width, skew, positions=positions, scale=scale)


def extend(font, source, rare, italic):
    from . import rare_hanzi

    if font["head"].unitsPerEm != 1000 or source["head"].unitsPerEm != 1000:
        raise ValueError("Sora SC requires 1000 units per em")
    skew = SLANT if italic else 0
    latin = font.getBestCmap()
    sets = [font.getGlyphSet(location={"wght": w}) for w in WEIGHTS]
    cmap = {c: g for c, g in source.getBestCmap().items()
            if (chinese_codepoint(c) and c not in latin) or chr(c) in LOCALIZED}
    chars = {g: chr(c) for c, g in cmap.items()}
    # Map shared Kangxi radical and ideograph code points to the same drawing.
    custom = {cmap[ord(ch)]: ch for ch in hanzi.CHARACTERS + "—"}
    selectors = next(t.uvsDict for t in source["cmap"].tables if t.format == 14)
    variants = [(c, vs, g) for vs, rows in selectors.items() for c, g in rows if c in cmap]
    vertical = vertical_forms(source, set(chars))
    names = set(chars) | set(vertical.values()) | {g for _, _, g in variants if g}
    rename = {g: "sc." + g for g in names}
    glyf, hmtx = font["glyf"], font["hmtx"]
    gvar = font["gvar"].variations
    # The core's variable advances already live in the gvar phantom points.
    # Avoid extending HVAR's last advance adjustment across fixed-width Han.
    if "HVAR" in font:
        del font["HVAR"]

    for i, name in enumerate(sorted(names, key=source.getGlyphID)):
        if i % 5000 == 0:
            print(f"Drawing SC {i:,} / {len(names):,}", flush=True)
        width = source["hmtx"][name][0]
        char = chars.get(name)
        if name in custom:
            glyph, changes = hanzi.masters(custom[name], skew)
            width = 1000
        elif char and "！" <= char <= "ｚ" and (char.isalnum() or char in LEFT or char in "＊＃％＆"):
            glyph, changes = full_alphanumeric(sets, latin[ord(char) - 0xFEE0])
            if char in LEFT:
                x, y = LEFT[char]
                glyph.coordinates.translate((x - 500 + round(y * skew), y))
        else:
            glyph, changes = fit_sc(source, name, width, skew)
        new = rename[name]
        glyph.recalcBounds(glyf)
        glyf[new] = glyph
        hmtx[new] = width, glyph.xMin
        gvar[new] = changes

    sc = {c: rename[g] for c, g in cmap.items()}
    # PDF exporters can recover text from the lowest code point for a
    # glyph ID. Keep the drawing shared but give radicals their own IDs,
    # so searching for 山中日出 does not require the radicals ⼭ and ⽇.
    ideographs = {g for cp, g in sc.items() if 0x3400 <= cp <= 0x9FFF or cp >= 0x20000}
    for cp in range(0x2E80, 0x3000):
        original = sc.get(cp)
        if original in ideographs:
            name = sc[cp] = f"sc.radical{cp:04X}"
            glyf[name] = glyf[original]
            hmtx[name] = hmtx[original]
            gvar[name] = gvar[original]
    localized = {latin[ord(c)]: sc[ord(c)] for c in LOCALIZED if c != "…"}
    full = {latin[c]: sc[c + 0xFEE0] for c in range(33, 127)}
    full[latin[32]] = sc[0x3000]
    # The SC source defaults to full-width quotes. Keep FE00 proportional
    # and FE01 full-width even though Sora's default cmap is proportional.
    uvs = []
    for c, vs, name in variants:
        alt = rename.get(name)
        if chr(c) in "‘’“”" and vs == 0xFE01:
            alt = sc[c]
        uvs.append((c, vs, alt))
    combined = sc | latin
    rare_hanzi.extend(font, combined, rare, skew)
    font.setGlyphOrder(glyf.glyphOrder)
    if len(glyf.glyphOrder) > 65535:
        raise ValueError(f"Too many glyphs for TrueType: {len(glyf.glyphOrder)}")
    # Preserve Sora's production names for print workflows. The new glyphs
    # include shared radicals, regional punctuation and vertical alternates.
    post = font["post"].mapping
    for cp, name in sorted(combined.items()):
        if name.startswith("sc."):
            post.setdefault(name, f"uni{cp:04X}" if cp <= 0xFFFF else f"u{cp:X}")
    for base, alt in localized.items():
        post[alt] = base + ".sc"
    for cp, selector, name in uvs:
        if name:
            post.setdefault(name, f"{post[sc[cp]]}.vs{selector:X}")
    for base, alt in vertical.items():
        post.setdefault(rename[alt], post[rename[base]] + ".vert")
    if len({post.get(n, n) for n in font.getGlyphOrder()}) != len(font.getGlyphOrder()):
        raise ValueError("Duplicate Sora SC production names")
    fb = FontBuilder(font=font)
    fb.setupCharacterMap(combined, uvs)
    # The unsplit iteration signs span two vertical cells. Keep their
    # optical center on the boundary between those cells.
    double = {sc[ord(c)] for c in "〱〲"}
    metrics = {}
    for name in font.getGlyphOrder():
        height = 2000 if name in double else 1000
        metrics[name] = height, 365 + height // 2 - getattr(glyf[name], "yMax", 0)
    fb.setupVerticalMetrics(metrics)
    fb.setupVerticalHeader(ascent=500, descent=-500, caretSlopeRise=0, caretSlopeRun=1)
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    for cp in (0x20DD, 0x20DE, *range(0x302A, 0x302E), 0x3099, 0x309A):
        classes[sc[cp]] = 3
    vert = {rename[a]: rename[b] for a, b in vertical.items()}
    vert[latin[0x2026]] = vert[sc[0x2026]]
    add_features(font, ccmp={}, pairs={}, historical={}, full=full, half={v: k for k, v in full.items()},
                 vert=vert,
                 script_tags=("hani", "kana", "bopo"),
                 localized={"hani": [(("dflt", "ZHS "), localized)]})
    prioritize_widths(font)
    sc_text.position_ellipsis(font)
    os2 = font["OS/2"]
    # At 800 the long iteration signs extend to +1243 / -492. Set the
    # clipping bounds independently of Sora's normal line spacing.
    os2.usWinAscent, os2.usWinDescent = 1250, 500
    os2.recalcAvgCharWidth(font)
    os2.recalcUnicodeRanges(font)
    os2.recalcCodePageRanges(font)
    os2.usLastCharIndex = 0xFFFF
