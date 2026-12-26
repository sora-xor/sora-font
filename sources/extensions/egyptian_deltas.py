"""Choose shared gvar points for the two Egyptian weight tuples."""

from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.iup import iup_delta

from .egyptian_curves import select_points


def sparsify(glyph, masters, tolerance=3.5, *, required=()):
    """Return the actual masters after IUP and the indices stored in gvar.

    Required bar endpoints retain exact vertical deltas in both tuples.
    None denotes a dense encoding. Keep interpolated values fractional so
    static instances round once, after evaluating the requested weight.
    """
    thin, regular, bold = masters
    points = list(regular)
    deltas = [list(other - regular) for other in (thin, bold)]
    touched = select_points(glyph, masters, tolerance).union(required)

    # Both tuples share one point list. Compare actual packed data, since
    # long runs of zero deltas can make dense encoding cheaper on simple signs.
    phantom = [(0, 0)] * 4
    sparse = [[d if i in touched else None for i, d in enumerate(row)] + [None] * 4 for row in deltas]
    dense_size = 1 + sum(len(TupleVariation({}, row + phantom).compileDeltas()) for row in deltas)
    sparse_size = len(TupleVariation.compilePoints(touched))
    sparse_size += sum(len(TupleVariation({}, row).compileDeltas()) for row in sparse)
    if sparse_size >= dense_size:
        return masters, None

    result = list(masters)
    for index, row in zip((0, 2), sparse):
        actual = iup_delta(row, points + phantom, glyph.endPtsOfContours)
        result[index] = regular + GlyphCoordinates(actual[:-4])
    return result, touched
