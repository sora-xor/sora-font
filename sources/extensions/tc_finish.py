"""Finish both Sora TC families together, before packaging or instancing."""

from copy import deepcopy

from . import tc_metadata, tc_variants
from .japanese import REGIONS, SLANT, variations


def inset(points, skew):
    """Leave room even at the heavy end. Shear back around the cell centre.

    Compare the whole control polygon in the upright frame. Bézier curves
    stay in its convex hull, and linear interpolation preserves both limits.
    Preserve Y and fit only the dimension and side that exceed the margin.
    """
    projected = [x - skew * (y - 365) for x, y in points]
    lo, hi = min(projected), max(projected)
    if lo >= 11.4 and hi <= 988.6:
        return None
    left, right = max(12, lo), min(988, hi)
    if left >= right:
        raise ValueError("Invalid Han bounds")
    scale = (right - left) / (hi - lo)
    return [(round(x + left - lo + (u - lo) * (scale - 1)), y)
            for (x, y), u in zip(points, projected, strict=True)]


def fit_han(font, italic):
    """Constrain the three Han masters and leave Latin and punctuation intact."""
    skew = SLANT if italic else 0
    glyf, metrics = font["glyf"], font["hmtx"].metrics
    delta = font["gvar"].variations
    names = {g for c, g in font.getBestCmap().items()
             if 0x3400 <= c <= 0x4DBF or 0x4E00 <= c <= 0x9FFF or 0xF900 <= c <= 0xFAFF
             or 0x20000 <= c <= 0x33479}
    if "GSUB" in font:
        table = font["GSUB"].table
        for rec in table.FeatureList.FeatureRecord:
            if rec.FeatureTag == "locl":
                for i in rec.Feature.LookupListIndex:
                    for sub in table.LookupList.Lookup[i].SubTable:
                        mapping = getattr(getattr(sub, "ExtSubTable", sub), "mapping", {})
                        names.update(b for a, b in mapping.items() if a in names)
    changed = 0
    for name in sorted(names, key=font.getGlyphID):
        glyph = glyf[name]
        tuples = delta[name]
        if (glyph.numberOfContours <= 0 or metrics[name][0] != 1000 or
                tuple(t.axes for t in tuples) != REGIONS):
            raise ValueError(f"Unexpected Sora TC masters in {name}")
        normal = list(glyph.coordinates)
        masters = []
        for v in tuples:
            if any(d is None for d in v.coordinates) or v.coordinates[-4:] != [(0, 0)] * 4:
                raise ValueError(f"Unexpected Sora TC deltas in {name}")
            masters.append([(x + a, y + b) for (x, y), (a, b) in
                            zip(normal, v.coordinates[:-4], strict=True)])
        thin, heavy = masters
        adjusted = [inset(points, skew) for points in (thin, normal, heavy)]
        if not any(adjusted):
            continue
        if adjusted[1]:
            # Some source glyphs are reused for another encoded character.
            # Isolate this outline before assigning the updated deltas.
            glyph = deepcopy(glyph)
            glyph.coordinates[:] = adjusted[1]
            glyph.recalcBounds(glyf)
            glyf[name] = glyph
            metrics[name] = 1000, glyph.xMin
        delta[name] = variations(glyph, adjusted[0] or thin, adjusted[2] or heavy)
        changed += 1
    return changed


def finish_pair(main, ext, italic):
    # A compatibility glyph may come from the other family. Include its
    # copyright notice and designer credit with the receiving family.
    for key in (0, 9):
        ext["name"].setName(main["name"].getDebugName(key), key, 3, 1, 0x409)
    for font in (main, ext):
        count = fit_han(font, italic)
        print(f"{font['name'].getDebugName(6)} inset {count} Han outlines", flush=True)
    tc_variants.apply(main, ext)
    for font in (main, ext):
        tc_metadata.finish(font, extension=font is ext)
