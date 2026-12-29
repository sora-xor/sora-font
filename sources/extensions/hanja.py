"""Fit Korean regional Han forms and their variation sequences to Sora KR."""

from fontTools.pens.ttGlyphPen import TTGlyphPen

from . import hanzi
from .japanese import fit


def repertoire(cp):
    # Ideographs (including both compatibility blocks), radicals and iteration
    # marks. Do not replace Sora KR's own brackets, Latin text or Hangul.
    return (0x3400 <= cp <= 0x4DBF or 0x4E00 <= cp <= 0x9FFF
            or 0xF900 <= cp <= 0xFAFF or 0x20000 <= cp <= 0x323AF
            or 0x2E80 <= cp <= 0x2FDF or cp in (0x3005, 0x3006, 0x3007))


def separate_aliases(font, cmap):
    """Give each Hanja scalar a distinct glyph ID for PDF text extraction."""
    # CoreText can reverse a shared glyph ID to a radical such as ⼤ instead
    # of 大. Keep the unified ideograph on the original variable outline,
    # following the production naming order used in earlier Sora KR fonts.
    entries = sorted((cp, name) for cp, name in cmap.items() if repertoire(cp))
    primary = {}
    for cp, name in entries:
        if name not in primary or 0x3400 <= cp <= 0x9FFF or 0x20000 <= cp < 0x2F800:
            primary[name] = cp

    glyf, hmtx = font["glyf"], font["hmtx"]
    # Load gvar before adding any glyphs so its source glyph count matches.
    variations = font["gvar"].variations if "gvar" in font else None
    for cp, name in entries:
        if primary[name] == cp:
            continue
        alias = f"uni{cp:04X}" if cp <= 0xFFFF else f"u{cp:X}"
        if alias in glyf:
            raise ValueError(f"Duplicate Hanja glyph name: {alias}")
        # The component inherits every weight of the original, including
        # Sora's custom drawings. Explicit variation selectors stay intact.
        pen = TTGlyphPen(glyf)
        pen.addComponent(name, (1, 0, 0, 1, 0, 0))
        glyph = pen.glyph()
        glyph.recalcBounds(glyf)
        glyf[alias] = glyph
        hmtx[alias] = hmtx[name]
        if variations is not None:
            variations[alias] = []
        cmap[cp] = alias
    font.setGlyphOrder(glyf.glyphOrder)


def extend(source, cmap, add, skew):
    """Preserve the Korean source's default glyphs, including in names."""
    mapping = {cp: g for cp, g in source.getBestCmap().items() if repertoire(cp)}
    selectors = next(t.uvsDict for t in source["cmap"].tables if t.format == 14)
    variants = [(cp, vs, g) for vs, entries in selectors.items() for cp, g in entries if cp in mapping]
    names = set(mapping.values()) | {g for _, _, g in variants if g}
    # Use the project's three-master geometric drawings for simple forms
    # shared across regions. The aliases of a radical must agree as well.
    custom = {mapping[ord(c)]: c for c in hanzi.CHARACTERS}
    rename = {}
    for i, name in enumerate(sorted(names, key=source.getGlyphID)):
        if i % 5000 == 0:
            print(f"Drawing Hanja {i:,} / {len(names):,}", flush=True)
        if name in custom:
            drawing = hanzi.masters(custom[name], skew)
        else:
            # Open shapes approach Hangul's 86-unit vertical. In denser
            # characters, give more room to white space between strokes.
            density = min(1, max(0, (source["glyf"][name].numberOfContours - 4) / 13))
            positions = (.012, .47 - .065 * density, .92 - .095 * density)
            scale = (.966 + .017 * density, .923 + .015 * density)
            drawing = fit(source, name, 1000, skew, positions=positions, scale=scale)
            if name == mapping[0x7ECE]:
                # Center 绎 at weight 800 (upright x=30…1012 → 9…991).
                # Translate both styles equally without moving the four
                # phantom points or changing the stroke widths.
                heavy = drawing[1][-1].coordinates
                heavy[:-4] = [(dx - 21, dy) for dx, dy in heavy[:-4]]
        rename[name] = add("kr.han." + name, *drawing)
    cmap.update((cp, rename[g]) for cp, g in mapping.items())
    return [(cp, vs, rename.get(g)) for cp, vs, g in variants]
