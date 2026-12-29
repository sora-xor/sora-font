"""Korean punctuation, enclosed letters, fixed-width forms and unit signs."""

from copy import copy
from unicodedata import decomposition

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from .japanese import REGIONS, WEIGHTS, fit, full_alphanumeric, variations


# Keep Sora's punctuation when it already has a character. These are
# additional forms for Korean lists, quotations, addresses and amounts.
MARKS = ("、。〃【】〔〕〖〗〘〙〚〛〜〝〞〟〰・※‥―∥∴℃℉℡←→↑↓↔"
         "○●◎△▲▽▼☆★□■◆◇⋯")
RANGES = (
    (0x2460, 0x2473),  # circled numbers
    (0x3200, 0x321E), (0x3260, 0x327F),  # enclosed Hangul, including ㈜
    (0x3380, 0x33DD),  # square unit signs
    (0xFF01, 0xFF60), (0xFFE0, 0xFFE6),  # full-width ASCII and currency
)


def full_width(sets, name, skew):
    """Fit wide Sora letters such as W and the won sign within the cell."""
    glyph, changes = full_alphanumeric(sets, name)
    ratio = min(1, 940 / max(s[name].width for s in sets))
    if ratio == 1:
        return glyph, changes

    def narrow(deltas):
        for (x, y), (dx, dy) in zip(glyph.coordinates, deltas, strict=True):
            y += dy
            center = 500 + skew * (y - 365)
            yield round(center + (x + dx - center) * ratio), y

    ends = [list(narrow(change.coordinates[:-4])) for change in changes]
    glyph.coordinates[:] = list(narrow([(0, 0)] * len(glyph.coordinates)))
    return glyph, variations(glyph, *ends)


def half_width_forms(font, cmap, skew):
    """Narrow the spacing jamo around their slant axis on the integer grid."""
    def narrow(points):
        return GlyphCoordinates((round((x + skew * (y - 365)) / 2), y) for x, y in points)

    for cp in range(0xFFA1, 0xFFDD):
        data = decomposition(chr(cp))
        if not data:
            continue
        tag, wide = data.split()
        if tag != "<narrow>":
            raise ValueError(f"Expected a half-width jamo at {cp:04X}")
        name = cmap[int(wide, 16)]
        glyph = copy(font["glyf"][name])
        changes = font["gvar"].variations[name]
        if glyph.numberOfContours <= 0 or tuple(c.axes for c in changes) != REGIONS:
            raise ValueError(f"Expected a simple three-master jamo for {name}")

        # Reconstruct each master before rounding. Fractionally scaled
        # components otherwise disagree with their integer bounding boxes.
        points = glyph.coordinates[:]
        ends = []
        for change in changes:
            delta = copy(change)
            delta.calcInferredDeltas(points + [(0, 0)] * 4, glyph.endPtsOfContours)
            ends.append(narrow((x + dx, y + dy) for (x, y), (dx, dy)
                               in zip(points, delta.coordinates[:-4], strict=True)))
        glyph.coordinates = narrow(points)
        yield cp, glyph, variations(glyph, *ends)


def flatten_halfwidth(font, skew):
    """Replace the half-width components of an assembled Sora KR variable font."""
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    for cp, glyph, changes in half_width_forms(font, cmap, skew):
        name = cmap[cp]
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        font["gvar"].variations[name] = changes
        font["hmtx"][name] = 500, glyph.xMin


def extend(font, source, cmap, add, skew, *, expanded=False):
    src = source.getBestCmap()
    sets = [font.getGlyphSet(location={"wght": weight}) for weight in WEIGHTS]
    codes = set(map(ord, MARKS))
    if expanded:
        codes.update(map(ord, "≠∞"))
    for first, last in RANGES:
        codes.update(range(first, last + 1))
    for cp in sorted(codes - cmap.keys()):
        if cp == 0xFFE6 or (0xFF10 <= cp <= 0xFF5A and chr(cp).isalnum()):
            latin = 0x20A9 if cp == 0xFFE6 else cp - 0xFEE0
            drawing = full_width(sets, cmap[latin], skew)
        else:
            name = src[cp]
            if source["hmtx"][name][0] != 1000:
                raise ValueError(f"Unexpected width for {chr(cp)}")
            drawing = fit(source, name, 1000, skew)
        cmap[cp] = add(f"kr.symbol{cp:04X}", *drawing)

    # The compatibility form is a spacing letter, even if its modern
    # conjoining equivalent would form a syllable with the following vowel.
    cmap[0xFFA0] = add("kr.halfFFA0", TTGlyphPen(None).glyph(), [], 500)
    for cp, glyph, changes in half_width_forms(font, cmap, skew):
        cmap[cp] = add(f"kr.half{cp:04X}", glyph, changes, 500)
