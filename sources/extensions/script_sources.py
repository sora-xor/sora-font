"""Fit pinned OFL script sources to Sora's em, weight masters and italic angle."""

import hashlib
from io import BytesIO
from math import radians, tan
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote
from urllib.request import urlopen

from fontTools import subset, varLib
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.varLib.models import piecewiseLinearMap

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".build" / "coverage-work" / "upstream"
COMMIT = "d50d12f162efc7bde4ce60f64b03949c56c9f317"
# Google Fonts, ofl/notosans*/. The input names follow the upstream directory
# names. Oriya is the name used for Odia there and in the Unicode block name.
DIGESTS = {
    "-Italic": "58e6e0ebd1931b29a365aa2d3e2ee9a9e831a3af7cf3ad1462d4e72154f0b291",
    "Gujarati": "9901d8552f1dd5d2c50dbd4caa6f6e174e74e8264f06594ab259ae6e7b1ac428",
    "Gurmukhi": "1e6f728fa620e566f842d81e220265813faa12771214765d289c98e035adc5f2",
    "Kannada": "cca4f3b3a8cb12fb261f1b43baf5d2f7f59d90fe123d41f0065ed3a183997ec9",
    "Lao": "9608b94603a82d09a8038946f9775242f99e3b3459b7f1e4d5b335b578cd7ab3",
    "Malayalam": "312e0e7c3cc15fa09eb42a8f749eeb246b593ed420e3c81aafe8d910c3a6fb56",
    "Oriya": "910342275d619081b896b4ed25fd9ad6ff320c25591b810de1fcc4beb153ba82",
    "Sinhala": "9bd93e407a278075be403324063bc94a7e306c44de4df81214e932330c22eecf",
    "Tamil": "aa3a9b321f4b0bb2c40203ffbde9af89713227866e0e13f76e5b9eeea727cf88",
    "Telugu": "e618af7bf999df192ed4f388eba2e563f2b5015034e9cbb317b5bd793bd7334d",
    "": "bfb7bb691513f12e734dc346c03a03f784912432d7e3fa8e56efcf906fe86b3d",
}
# First code point, layout script tags, width, height, Thin/Regular/ExtraBold.
# Keep headlines on a common baseline. Widen the round forms in the south
# Indian scripts. The Greek capitals grow from 714 to Sora's 730 units.
SCRIPTS = {
    "Grek": ("", 0x0370, ("grek",), 1.060, 730 / 714, (135, 420, 845)),
    "Guru": ("Gurmukhi", 0x0A00, ("gur2", "guru"), 1.035, .995, (135, 420, 845)),
    "Gujr": ("Gujarati", 0x0A80, ("gjr2", "gujr"), 1.030, 1.02, (135, 420, 845)),
    "Orya": ("Oriya", 0x0B00, ("ory2", "orya"), 1.030, .970, (125, 410, 845)),
    "Taml": ("Tamil", 0x0B80, ("tml2", "taml"), 1.040, 1.015, (135, 420, 845)),
    "Telu": ("Telugu", 0x0C00, ("tel2", "telu"), 1.035, .970, (135, 420, 845)),
    "Knda": ("Kannada", 0x0C80, ("knd2", "knda"), 1.035, .965, (135, 420, 845)),
    "Mlym": ("Malayalam", 0x0D00, ("mlm2", "mlym"), 1.035, 1.015, (135, 420, 845)),
    "Sinh": ("Sinhala", 0x0D80, ("sinh",), 1.035, 1.0, (135, 420, 845)),
    "Laoo": ("Lao", 0x0E80, ("lao ",), 1.025, 1.0, (135, 420, 845)),
}
SHARED = {0x20, 0xA0, 0x200C, 0x200D, 0x25CC, 0x0964, 0x0965}
GREEK_MARKS = {0x0300, 0x0301, 0x0304, 0x0306, 0x0308, 0x0313, 0x0314,
               0x0342, 0x0343, 0x0344, 0x0345}


def source(suffix):
    filename = f"NotoSans{suffix}[wdth,wght].ttf"
    path = CACHE / filename
    if path.exists():
        data = path.read_bytes()
    else:
        folder = "notosans" + suffix.split("-")[0].lower()
        url = f"https://raw.githubusercontent.com/google/fonts/{COMMIT}/ofl/{folder}/{quote(filename, safe=',')}"
        with urlopen(url, timeout=120) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != DIGESTS[suffix]:
        raise ValueError(f"Unexpected input for {filename}")
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        # Both slants can request the same input in parallel. Publish only
        # complete, verified bytes for another worker to read.
        with NamedTemporaryFile(dir=CACHE, delete=False) as tmp:
            tmp.write(data)
        Path(tmp.name).replace(path)
    return TTFont(BytesIO(data), recalcTimestamp=False)


def subset_source(tag, italic):
    suffix, first, scripts, *_ = SCRIPTS[tag]
    if tag == "Grek":
        # The separate Greek italic includes a drawn cursive lowercase.
        if italic:
            suffix = "-Italic"
        repertoire = (set(range(0x0370, 0x0400)) - set(range(0x03E2, 0x03F0))
                      | set(range(0x1F00, 0x2000)) | GREEK_MARKS)
    else:
        repertoire = set(range(first, first + 128))
        if tag == "Sinh":
            repertoire.update(range(0x111E0, 0x11200))
        if tag == "Taml":
            repertoire.update(range(0x11FC0, 0x12000))
    font = source(suffix)
    options = subset.Options()
    options.hinting = False
    options.glyph_names = True
    options.layout_scripts = list(scripts)
    options.layout_features = ["*"]
    options.name_IDs = ["*"]
    sub = subset.Subsetter(options=options)
    sub.populate(unicodes=repertoire | SHARED)
    sub.subset(font)
    return instantiateVariableFont(font, {"wdth": 100}, inplace=True)


def fit(font, sx, sy, lean):
    """Transform the outlines and placement data together at a fixed weight."""
    def point(x, y):
        return round(x * sx + lean * (y * sy - 365)), round(y * sy)

    glyf = font["glyf"]
    metrics = font["hmtx"].metrics
    drawings = {}
    for name in font.getGlyphOrder():
        # Expand components before slanting. Some anchors are on the mark
        # itself, so even zero-advance glyphs use the same italic origin.
        points, ends, flags = glyf[name].getCoordinates(glyf)
        if points:
            g = Glyph()
            g.numberOfContours = len(ends)
            g.coordinates = GlyphCoordinates(point(x, y) for x, y in points)
            # Flattening combines flags from several components. TrueType
            # permits OVERLAP_SIMPLE only on the first point of a glyph.
            g.endPtsOfContours = list(ends)
            g.flags = bytearray(flag & 1 for flag in flags)
            g.flags[0] |= 0x40
            g.program = Program()
            g.recalcBounds(glyf)
            drawings[name] = g
            metrics[name] = round(metrics[name][0] * sx), g.xMin
        else:
            metrics[name] = round(metrics[name][0] * sx), 0
    glyf.glyphs.update(drawings)

    def position(obj):
        if isinstance(obj, ot.Anchor):
            obj.XCoordinate, obj.YCoordinate = point(obj.XCoordinate, obj.YCoordinate)
        elif isinstance(obj, ot.ValueRecord):
            for prop in ("Placement", "Advance"):
                x, y = "X" + prop, "Y" + prop
                if hasattr(obj, x):
                    setattr(obj, x, round(getattr(obj, x) * sx + lean * sy * getattr(obj, y, 0)))
                if hasattr(obj, y):
                    setattr(obj, y, round(getattr(obj, y) * sy))
        elif isinstance(obj, (list, tuple)):
            for value in obj:
                position(value)
        elif hasattr(obj, "__dict__"):
            for value in vars(obj).values():
                position(value)

    if "GPOS" in font:
        position(font["GPOS"].table)


def make_script(tag, italic, destination):
    _, _, _, sx, sy, cuts = SCRIPTS[tag]
    original = subset_source(tag, italic)
    # Odia switches a contextual substitution in the heavier weights.
    # Keep its full table outside the static interpolator, which otherwise
    # removes the unused branch from each end and loses lookup alignment.
    substitutions = original["GSUB"]
    del original["GSUB"]
    variations = getattr(substitutions.table, "FeatureVariations", None)
    if variations:
        axis, = original["fvar"].axes
        mapping = original["avar"].segments[axis.axisTag]
        regions = {}
        for cut, location in zip(cuts, (-1, 0, 1), strict=True):
            span = (axis.defaultValue - axis.minValue if cut < axis.defaultValue
                    else axis.maxValue - axis.defaultValue)
            regions[piecewiseLinearMap((cut - axis.defaultValue) / span, mapping)] = location
        for rec in variations.FeatureVariationRecord:
            for condition in rec.ConditionSet.ConditionTable:
                for field in ("FilterRangeMinValue", "FilterRangeMaxValue"):
                    value = piecewiseLinearMap(getattr(condition, field), regions)
                    setattr(condition, field, max(-1, min(1, value)))
    design = DesignSpaceDocument()
    design.addAxisDescriptor(name="Weight", tag="wght", minimum=100, default=400, maximum=800)
    for weight, cut in zip((100, 400, 800), cuts, strict=True):
        master = instantiateVariableFont(original, {"wght": cut})
        fit(master, sx, sy, tan(radians(9)) if italic and tag != "Grek" else 0)
        design.addSourceDescriptor(name=str(weight), location={"Weight": weight}, font=master)
    font, _, _ = varLib.build(design, exclude=["MVAR", "HVAR"])
    font["GSUB"] = substitutions
    font.recalcTimestamp = False
    output = destination / (tag + ("-Italic" if italic else "") + ".ttf")
    output.parent.mkdir(exist_ok=True, parents=True)
    font.save(output)
    print(output.name, len(font.getBestCmap()), len(font.getGlyphOrder()), flush=True)
