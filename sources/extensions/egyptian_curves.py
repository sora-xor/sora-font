"""Fit the imported Egyptian outlines once before constructing weight masters."""

import ctypes as ct
import os
from array import array
from functools import cache
from math import isfinite
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates


@cache
def _library():
    """Compile the small, dependency-free contour fitter once per build process."""
    source = Path(__file__).with_suffix(".cpp")
    with TemporaryDirectory() as tmp:
        library = Path(tmp) / "curves.so"
        run([os.environ.get("CXX", "c++"), "-O3", "-std=c++17", "-ffp-contract=off",
             "-shared", "-fPIC", str(source), "-o", str(library)], check=True)
        lib = ct.CDLL(str(library))
        function = lib.reduceq
        function.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_int, ct.c_double,
                             ct.c_void_p, ct.c_void_p]
        function.restype = ct.c_int
        lib.touches.argtypes = [ct.c_void_p, ct.c_void_p, ct.c_void_p, ct.c_char_p,
                                 ct.c_int, ct.c_double, ct.c_void_p]
        lib.touches.restype = None
        return lib


def _check_buffers(glyph, arrays, tolerance):
    """Reject inconsistent storage before passing raw pointers to the fitter."""
    size = len(glyph.flags)
    if not isfinite(tolerance) or tolerance <= 0:
        raise ValueError("Expected a positive, finite fitting tolerance")
    if not 0 < size <= 65536 or any(len(a) != 2 * size for a in arrays):
        raise ValueError("Expected one coordinate pair per TrueType point")
    previous = -1
    for end in glyph.endPtsOfContours:
        if not previous < end < size:
            raise ValueError("Invalid TrueType contour endpoints")
        previous = end
    if previous != size - 1:
        raise ValueError("Last contour must end at the final point")


def select_points(glyph, masters, tolerance):
    """Select a shared set of explicit gvar points for both sides of Regular."""
    if len(masters) != 3:
        raise ValueError("Expected thin, regular and bold masters")
    arrays = [array("d", (v for x, y in coords for v in (x, y))) for coords in masters]
    _check_buffers(glyph, arrays, tolerance)
    select = _library().touches
    flags = bytes(glyph.flags)
    keep = ct.create_string_buffer(len(flags))
    start = 0
    for end in glyph.endPtsOfContours:
        select(*(a.buffer_info()[0] + start * 16 for a in arrays), flags[start:end+1],
               end + 1 - start, tolerance, ct.byref(keep, start))
        start = end + 1
    return {i for i, value in enumerate(keep.raw) if value}


def simplify(glyph, points, tolerance=4.5):
    """Preserve contour count and winding, fitting in the thin master's space."""
    xy = array("d", (v for z in points for v in (round(z.real), round(z.imag))))
    _check_buffers(glyph, [xy], tolerance)
    reducer = _library().reduceq
    flags = bytes(glyph.flags)
    output = array("d", [0]) * len(xy)
    on_curve = ct.create_string_buffer(len(flags))
    ends = []
    start = written = 0
    for end in glyph.endPtsOfContours:
        count = end + 1 - start
        size = reducer(xy.buffer_info()[0] + start * 16, flags[start:end+1], count, tolerance,
                       output.buffer_info()[0] + written * 16, ct.byref(on_curve, written))
        if not size:
            size = count
            output[2*written:2*(written+count)] = xy[2*start:2*(end+1)]
            on_curve[written:written+size] = flags[start:end+1]
        written += size
        ends.append(written - 1)
        start = end + 1
    glyph.flags = bytearray(on_curve.raw[:written])
    glyph.endPtsOfContours = ends
    glyph.coordinates = GlyphCoordinates(zip(output[:2*written:2], output[1:2*written:2]))
    return [complex(x, y) for x, y in glyph.coordinates]
