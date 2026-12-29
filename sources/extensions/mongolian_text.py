"""Small optical sizes for the Mongolian edition of Sora."""

from fontTools.otlLib.builder import buildAnchor, buildBaseRecord, buildLookup, buildSinglePos, buildValue
from fontTools.pens.boundsPen import ControlBoundsPen
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib.tables.otTables import Feature, FeatureRecord
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.builder import (
    buildVarData, buildVarDevTable, buildVarIdxMap, buildVarRegion, buildVarRegionAxis,
)
from fontTools.varLib.featureVars import sortFeatureList


# Each optical master fades to zero at the next. The 10 px cut affects
# the outer weights only. Below that size, taper Thin towards Regular
# and ExtraBold towards Medium to keep the intervening weights in order.
_REGIONS = {
    10: ((-.75, -.25, 0), {-1: (-1, -1, -2/3), 1: (.75, 1, 1)}),
    7: ((-.875, -.75, -.25), {-1: (-1, -1, 0), 1: (.25, 1, 1)}),
    5: ((-1, -.875, -.75), {-1: (-1, -1, 0), 1: (.25, 1, 1)}),
    3: ((-1, -1, -.875), {-1: (-1, -1, 0), 1: (.25, 1, 1)}),
}
_SCALE = {10: {-1: -.30, 1: -.20}, 7: {-1: -.60, 1: -.375},
          5: {-1: -.78, 1: -.49}, 3: {-1: -.89, 1: -.575}}


def _region(size, peak):
    optical, weights = _REGIONS[size]
    return {"wght": weights[peak], "opsz": optical}


def _fit(name, cyrillic, size, peak):
    # Tracking within a traditional word would break its connections.
    joined = name.startswith(("_", "u18", "u116", "nirugu", "mvs", "space."))
    factor = 0 if joined and peak > 0 else _SCALE[size][peak]
    space = 0
    if name == "u1803" and size <= 7:
        space = {7: 80, 5: 150, 3: 340}[size]
    elif size <= 5 and name in ("_Hx.fina.mvs", "u182D.Hx.fina.mvs"):
        # Keep the component and its encoded composite in step. Leave
        # the vowel separator and the other separated endings alone.
        space = 120
    elif size <= 5 and name in ("space", "uni00A0"):
        space = {5: (42, 82), 3: (108, 166)}[size][peak > 0]
    elif name == "space.mong":
        space = {10: (0, 20), 7: (28, 52), 5: (70, 96), 3: (145, 200)}[size][peak > 0]
    elif name in cyrillic:
        space = {10: (0, 16), 7: (14, 42), 5: (34, 105), 3: (92, 180)}[size][peak > 0]
    return factor, space


def _separate_dots(font, name, coords, peak):
    a, b, c = font["glyf"][name].endPtsOfContours
    if name == "_Sh.init":
        # Lift both dots above the hook of initial SHA and spread them.
        second = range(a + 1, b + 1)
        shifts = ((-40, 40), (40, 40))
    else:
        # Lower and upper dots of GA before a detached vowel in ᠠᠷᠭ᠎ᠠ.
        second = range(b + 1, c + 1)
        shifts = ((-63, -85), (-57, -5)) if peak < 0 else ((-74, -90), (-23, -18))
    for points, (dx, dy) in zip((range(a + 1), second), shifts):
        if font["post"].italicAngle:
            dx += round(.16 * dy)
        for i in points:
            x, y = coords[i] or (0, 0)
            coords[i] = x + dx, y + dy


def _open_bowl(font, name, variation):
    # The upper counter of в straddles a pixel boundary at 10 px.
    # Lower its floor without changing the outer silhouette or the stem.
    # The single bowl of ь needs a smaller lift at the opposite edge.
    glyph = font["glyf"][name]
    variation.calcInferredDeltas(list(glyph.coordinates) + [(0, 0)] * 4, glyph.endPtsOfContours)
    variation.coordinates = [(round(x), round(y)) for x, y in variation.coordinates]
    start = glyph.endPtsOfContours[-2] + 2
    offsets = (-22, -22, -22, -16, -11, -5, 0, 0, 0) if name == "uni0432" else (
        -6, -6, -6, 0, 4, 9, 14, 14, 14)
    for i, dy in enumerate(offsets, start):
        x, y = variation.coordinates[i]
        dx = round(.16 * dy) if font["post"].italicAngle else 0
        variation.coordinates[i] = x + dx, y + dy


# Offsets at the 7 px peak, before the italic shear. Moving the initial
# and medial dots together protects adjacent marked consonants. Keep
# the low dots above the descender and the high pair below the ascender.
_MICRO_DOTS = {
    "_N.fina.mvs": {0: (-100, -90)},
    "_Sh.init": {0: (-40, 35), 1: (40, 35)},
    # Preserve both sidebearings with a matching change to the advance.
    "u1803": {1: (80, 0)},
    "u1804": {0: (0, -55), 1: (0, 55)},
}
_MICRO_SHIFTS = {
    -1: {
        **_MICRO_DOTS,
        "_Hx.init": {1: (0, -40), 2: (0, -40)},
        "_Hx.fina.mvs": {0: (-30, -20), 2: (28, 6)},
    },
    1: {
        **_MICRO_DOTS,
        "_N.init": {1: (0, -100)},
        "_N.medi": {1: (60, -135)},
        "_Hx.init": {1: (0, -10), 2: (0, -10)},
        "_Hx.medi": {1: (60, -135), 2: (60, -135)},
        "_AGHx.medi": {0: (60, -135), 1: (60, -135)},
        "_Hx.fina.mvs": {0: (-95, -100), 2: (20, -85)},
    },
}
# Additional dot offsets and growth at 5 px. The
# contour numbers follow the source outlines, before overlap removal.
_FINE = {
    -1: {
        "_N.init": {1: (0, -45, .30)},
        "_N.medi": {1: (0, -35, .30)},
        "_N.fina.mvs": {0: (-65, -185, .18)},
        "_Hx.init": {1: (-145, 10, .22), 2: (145, 90, .22)},
        "_Hx.medi": {1: (30, -45, .26), 2: (85, -45, .26)},
        "_AGHx.medi": {0: (55, -45, .28), 1: (-45, -45, .28)},
        "_Hx.fina.mvs": {0: (-175, -40, .42), 2: (85, -145, .42)},
        "_Sh.init": {0: (-25, 15, .20), 1: (25, 15, .20)},
        "u1802": {0: (0, 0, .25)},
        "u1803": {0: (0, 0, .25), 1: (70, 0, .25)},
        "u1804": {0: (0, -60, .25), 1: (0, 60, .25)},
    },
    1: {
        "_N.init": {1: (0, -10, .20)},
        "_N.medi": {1: (-32, 0, .18)},
        "_N.fina.mvs": {0: (-90, -210, .18)},
        "_Hx.init": {1: (-135, 10, .22), 2: (135, 80, .22)},
        "_Hx.medi": {1: (-35, 75, .20), 2: (35, 75, .20)},
        "_AGHx.medi": {0: (44, 0, .20), 1: (-44, 0, .20)},
        "_Hx.fina.mvs": {0: (-270, -10, .18), 2: (-20, -190, .18)},
        "_Sh.init": {0: (-30, 10, .12), 1: (30, 10, .12)},
        "u1803": {1: (70, 0, 0)},
        "u1804": {0: (0, -45, 0), 1: (0, 45, 0)},
    },
}
_BOWLS = {"uni0432": (5, 23), "uni044C": (5,), "uni044A": (9,), "uni044B": (9,)}
_ABOVE = {"u1885", "u1886"}


# Stem contours in г, т, п and л. The curved leg of л has one fewer
# point in italic, so find the start of each stem from the contour ends.
_FEET = {"uni0433": (0,), "uni0442": (0,), "uni043F": (0, 1), "uni043B": (1,)}


# At 3 px, hold the right dot back from following GA and LA, and
# leave room for detached vowels. These replace the offsets at 5 px.
_TINY = {
    -1: {
        "_N.init": {1: (-80, -80, .79)},
        "_N.medi": {1: (0, -35, .30)},
        "_N.fina.mvs": {0: (-80, -200, .63)},
        "_Hx.init": {1: (-185, -35, .58), 2: (115, 45, .58)},
        "_Hx.medi": {1: (30, -45, .26), 2: (0, -45, .26)},
        "_AGHx.medi": {0: (120, -90, .64), 1: (-110, -90, .64)},
        "_Hx.fina.mvs": {0: (-185, -65, .70), 2: (95, -140, .70)},
        "_Sh.init": {0: (-125, 5, .56), 1: (0, 5, .56)},
        "u1802": {0: (0, 0, .80)},
        "u1803": {0: (0, 0, .80), 1: (260, 0, .80)},
        "u1804": {0: (0, -170, .70), 1: (0, 170, .70)},
    },
    1: {
        "_N.init": {1: (-70, 65, .65)},
        "_N.medi": {1: (-87, 30, .50)},
        "_N.fina.mvs": {0: (-120, -155, .63)},
        "_Hx.init": {1: (-175, -35, .58), 2: (125, 35, .58)},
        "_Hx.medi": {1: (-35, 75, .20), 2: (-75, 75, .20)},
        "_AGHx.medi": {0: (109, 55, .56), 1: (-109, 55, .56)},
        "_Hx.fina.mvs": {0: (-280, 25, .40), 2: (-10, -185, .40)},
        "_Sh.init": {0: (-130, -20, .50), 1: (-10, -20, .50)},
        "u1802": {0: (0, 0, .30)},
        "u1803": {0: (0, 0, .30), 1: (260, 0, .30)},
        "u1804": {0: (0, -170, .25), 1: (0, 170, .25)},
    },
}


def _micro_details(font, name, peak, variation, size):
    """Keep isolated dots and tiny counters visible on a one-pixel grid."""
    shifts = _MICRO_SHIFTS[peak].get(name, {})
    fine = (_TINY if size == 3 else _FINE)[peak].get(name, {}) if size <= 5 else {}
    loop = name.startswith(("_C.", "_Jb."))
    cyrillic = size == 3 and name in (_FEET if peak < 0 else ("uni0434", "uni04E9"))
    above = size <= 5 and name in _ABOVE
    if not (above or cyrillic or shifts or fine or loop or peak > 0 and name in _BOWLS):
        return
    glyph = font["glyf"][name]
    variation.calcInferredDeltas(list(glyph.coordinates) + [(0, 0)] * 4, glyph.endPtsOfContours)
    coords = variation.coordinates = [(round(x), round(y)) for x, y in variation.coordinates]
    skew = .16 if font["post"].italicAngle else 0

    if above:
        # Lift the bottom of the Ali Gali marks clear of the raised spine
        # and SHA dots. Translating the whole mark would clip its top.
        ceiling = font["OS/2"].usWinAscent
        amount = .40 if size == 3 else .10
        for i, (_, y) in enumerate(glyph.coordinates):
            dx, dy = coords[i]
            coords[i] = dx, dy + round((ceiling - y - dy) * amount)
        return

    def move(i, dx, dy):
        x, y = coords[i]
        coords[i] = x + dx + round(skew * dy), y + dy

    def expand(start, end, amount):
        # The original coordinates already include the italic shear.
        points = glyph.coordinates[start:end]
        cx, cy = [(min(a) + max(a)) / 2 for a in zip(*points)]
        for i, (x, y) in enumerate(points, start):
            dx, dy = coords[i]
            coords[i] = dx + round((x - cx) * amount), dy + round((y - cy) * amount)

    for contour in shifts.keys() | fine.keys():
        dx, dy = shifts.get(contour, (0, 0))
        mx, my, growth = fine.get(contour, (0, 0, 0))
        start = glyph.endPtsOfContours[contour - 1] + 1 if contour else 0
        end = glyph.endPtsOfContours[contour] + 1
        for i in range(start, end):
            move(i, dx + mx, dy + my)
        if name == "_Hx.fina.mvs" and peak < 0:
            # At 7 px the upper dot can fade into the detached vowel.
            # Strengthen both dots equally to preserve the pair.
            growth += .15
        if growth:
            expand(start, end, growth)

    if loop:
        # Expand TSA and Todo CHA about the centre of the inner contour.
        amount = (.35 if peak > 0 else .15) if name.startswith("_Jb.") else (.25 if peak > 0 else 0)
        expand(glyph.endPtsOfContours[0] + 1, glyph.endPtsOfContours[1] + 1, amount)

    if cyrillic:
        if name == "uni0434":
            for i in range(11, 20):
                move(i, -15 if i < 18 else 15, 0)
        elif name == "uni04E9":
            expand(glyph.endPtsOfContours[0] + 1, glyph.endPtsOfContours[1] + 1, .08)
        else:
            # Both stems of п have feet. A full flare on each makes
            # Thin heavier than Light at the smallest optical size.
            offsets = (-16, 11, -11, 16) if name == "uni043F" else (-14, 5, -5, 14)
            for contour in _FEET[name]:
                start = glyph.endPtsOfContours[contour - 1] + 1 if contour else 0
                end = glyph.endPtsOfContours[contour] + 1
                for i, dx in zip(range(start, end), offsets, strict=True):
                    move(i, dx, 0)

    if name in _BOWLS:
        # Open the stem side and carry the inner curves with their handles.
        for i in (2, 3):
            move(i, -20, 0)
        for start in _BOWLS[name]:
            # Carry the outside of the bowl with the counter so в, ь
            # and ъ still gain ink from Medium to ExtraBold. In ы the
            # right stem needs the space and already adds enough ink.
            if size <= 5 and name != "uni044B":
                for i in range(start + 10, start + 17):
                    move(i, 28 if size == 3 else 14, 0)
            for i, (dx, dy) in enumerate(zip((0, 8, 25, 38, 38, 38, 25, 8, 0),
                                             (-12, -12, -12, -5, 3, 11, 18, 18, 18)), start):
                move(i, dx, dy)


def _outlines(font, fits):
    for name, variations in font["gvar"].variations.items():
        loop = name.startswith(("_C.", "_Jb."))
        dots = name in ("_Hx.fina.mvs", "_Sh.init")
        for var in list(variations):
            peak = var.axes["wght"][1]
            for size in _REGIONS:
                factor, space = fits[name][size, peak]
                detail = size <= 7 and (loop or name in _MICRO_SHIFTS[peak])
                if size in (3, 5):
                    detail = detail or name in _ABOVE or name in (_TINY if size == 3 else _FINE)[peak]
                if not (factor or space or dots or detail):
                    continue
                coords = [None if p is None else (round(factor * p[0]), round(factor * p[1]))
                          for p in var.coordinates]
                if space:
                    dx, dy = coords[-3] or (0, 0)
                    coords[-3] = dx + space, dy
                if dots:
                    _separate_dots(font, name, coords, peak)
                optical = TupleVariation(_region(size, peak), coords)
                if size <= 7:
                    _micro_details(font, name, peak, optical, size)
                elif peak > 0 and name in ("uni0432", "uni044C"):
                    _open_bowl(font, name, optical)
                if any(p and p != (0, 0) for p in optical.coordinates):
                    variations.append(optical)

    # Keep the joining stroke nearer a full pixel row at 3 px.
    for name in font.getGlyphOrder():
        # Localized Manchu letters can join a shared Mongolian component
        # directly. Move both sides of the join, excluding punctuation.
        localized = name.endswith(".mnc") and name not in ("u1808.mnc", "u1809.mnc")
        if not (localized or name.startswith(("_", "nirugu"))):
            continue
        glyph = font["glyf"][name]
        if glyph.numberOfContours <= 0:
            continue
        variations = font["gvar"].variations[name]
        for peak in (-1, 1):
            # The GA ending and its dots rise together. Other dots retain
            # their own vertical placement, independent of the spine.
            skip = _TINY[peak].get(name, {}) if name != "_Hx.fina.mvs" else {}
            region = _region(3, peak)
            optical = next((v for v in variations if v.axes == region), None)
            if optical is None:
                optical = TupleVariation(region, [None] * (len(glyph.coordinates) + 4))
                variations.append(optical)
            coords = optical.coordinates
            start = 0
            for contour, end in enumerate(glyph.endPtsOfContours):
                if contour not in skip:
                    # One explicit delta translates an unreferenced contour.
                    if all(p is None for p in coords[start:end + 1]):
                        coords[end] = (0, 96)
                    else:
                        for i in range(start, end + 1):
                            if coords[i] is not None:
                                x, y = coords[i]
                                coords[i] = x, y + 96
                start = end + 1

    # At the smallest size the two GA dots rotate around the detached
    # vowel. Linear interpolation would bring them together around 275
    # and 600. Let the lower dot follow the curve of the vowel instead.
    name = "_Hx.fina.mvs"
    glyph = font["glyf"][name]
    for weights, dx, dy in (((-1, -125/300, 0), 0, -150), ((.25, .5, 1), 55, -155)):
        if font["post"].italicAngle:
            dx += round(.16 * dy)
        coords = [(0, 0)] * (len(glyph.coordinates) + 4)
        for i in range(glyph.endPtsOfContours[0] + 1):
            coords[i] = dx, dy
        for size in (3, 5):
            region = {"wght": weights, "opsz": _REGIONS[size][0]}
            font["gvar"].variations[name].append(TupleVariation(region, coords))


def _expand_regions(store):
    regions = store.VarRegionList
    peaks = [r.VarRegionAxis[0].PeakCoord for r in regions.Region]
    if peaks != [-1, 1] or regions.RegionAxisCount != 1:
        raise ValueError("Expected Sora's two weight masters around Regular")
    for region in regions.Region:
        region.VarRegionAxis.append(buildVarRegionAxis((0, 0, 0)))
    regions.Region.extend(buildVarRegion(_region(size, p), ["wght", "opsz"])
                          for size in _REGIONS for p in peaks)
    regions.RegionAxisCount = 2
    regions.RegionCount = len(regions.Region)
    return peaks


def _metrics(font, fits):
    # HVAR shares rows across glyphs with equal advances. Split these
    # where Cyrillic gains space or traditional text keeps its heavy fit.
    hvar = font["HVAR"].table
    store = hvar.VarStore
    _expand_regions(store)
    rows, indices = {}, []
    order = font.getGlyphOrder()
    for name in order:
        index = hvar.AdvWidthMap.mapping[name]
        data = store.VarData[index >> 16]
        deltas = dict(zip(data.VarRegionIndex, data.Item[index & 0xffff]))
        thin, bold = deltas.get(0, 0), deltas.get(1, 0)
        row = [thin, bold]
        for size in _REGIONS:
            for peak, delta in ((-1, thin), (1, bold)):
                factor, space = fits[name][size, peak]
                row.append(round(factor * delta) + space)
        row = tuple(row)
        indices.append(rows.setdefault(row, len(rows)))
    hvar.AdvWidthMap = buildVarIdxMap(indices, order)
    store.VarData = [buildVarData(range(store.VarRegionList.RegionCount), list(rows))]
    store.VarDataCount = 1

    # Keep kerning, mark anchors and global metrics in the same design
    # space as the outlines, retaining all existing variation indices.
    for tag in ("GDEF", "MVAR"):
        store = font[tag].table.VarStore
        peaks = _expand_regions(store)
        for data in store.VarData:
            indices = data.VarRegionIndex
            for row in data.Item:
                row.extend([round(_SCALE[size][peaks[i]] * d) for size in _REGIONS
                            for i, d in zip(indices, row)])
            data.VarRegionIndex = [i + j * len(peaks) for j in range(1 + len(_REGIONS)) for i in indices]
            data.VarRegionCount = len(data.VarRegionIndex)
            data.calculateNumShorts(optimize=True)


def _dotless_spacing(font, fits):
    # Before an above mark, Cyrillic і and ј use the Latin dotless glyphs.
    # Restore the missing tracking in Cyrillic runs only. The first two
    # GDEF regions are weight-only, followed by the optical region pairs.
    cmap = font.getBestCmap()
    store = font["GDEF"].table.VarStore
    tracking = [fits[cmap[0x456]][size, peak][1] for size in _REGIONS for peak in (-1, 1)]
    device = buildVarDevTable(store.VarDataCount << 16)
    store.VarData.append(buildVarData(range(2, store.VarRegionList.RegionCount), [tracking]))
    store.VarDataCount += 1

    gpos = font["GPOS"].table
    value = buildValue({"XAdvance": 0, "XAdvDevice": device})
    positions = {cmap[cp]: value for cp in (0x131, 0x237)}
    lookup = buildLookup(buildSinglePos(positions, font.getReverseGlyphMap()))
    record = FeatureRecord()
    record.FeatureTag = "dist"
    record.Feature = Feature()
    record.Feature.FeatureParams = None
    record.Feature.LookupListIndex = [gpos.LookupList.LookupCount]
    record.Feature.LookupCount = 1
    gpos.LookupList.Lookup.append(lookup)
    gpos.LookupList.LookupCount += 1
    script = next(r.Script for r in gpos.ScriptList.ScriptRecord if r.ScriptTag == "cyrl")
    for lang in [script.DefaultLangSys, *(r.LangSys for r in script.LangSysRecord)]:
        lang.FeatureIndex.insert(0, gpos.FeatureList.FeatureCount)
        lang.FeatureCount += 1
    gpos.FeatureList.FeatureRecord.append(record)
    gpos.FeatureList.FeatureCount += 1
    sortFeatureList(gpos)


def pin_dotless_spacing(font):
    """Match each static Cyrillic advance after rounding the shared glyphs."""
    # At optical size 8 the two stems round in opposite directions.
    # A shared adjustment then puts the accent on ј one unit out of step.
    cmap = font.getBestCmap()
    metrics = font["hmtx"].metrics
    spacing = {cmap[base]: metrics[cmap[letter]][0] - metrics[cmap[base]][0]
               for letter, base in ((0x456, 0x131), (0x458, 0x237))}
    if not any(spacing.values()):
        return  # The instancer already removed the zero adjustment.
    gpos = font["GPOS"].table
    feature = next(r.Feature for r in gpos.FeatureList.FeatureRecord if r.FeatureTag == "dist")
    index, = feature.LookupListIndex
    positions = {name: buildValue({"XAdvance": dx}) for name, dx in spacing.items()}
    gpos.LookupList.Lookup[index] = buildLookup(buildSinglePos(positions, font.getReverseGlyphMap()))


def position_dagalga(font):
    """Attach U+18A9 independently of the two above-base Ali Gali signs."""
    # The low dots move at small sizes. Use the same peaks as the outlines
    # and interpolate the clearance in GPOS, including when pinning a cut.
    locations = [{}]
    if "fvar" in font:
        store = font["GDEF"].table.VarStore
        axes = [a.axisTag for a in font["fvar"].axes]
        for region in store.VarRegionList.Region:
            locations.append({axis: r.PeakCoord for axis, r in zip(axes, region.VarRegionAxis)})
    masters = [font.getGlyphSet(location=loc, normalized=True) for loc in locations]
    italic = bool(font["post"].italicAngle)
    deltas = {}

    def device(values):
        # The two weight deltas are relative to Regular. The remaining
        # deltas are relative to the matching Thin or ExtraBold endpoint.
        endpoints = values[1:3]
        origins = [values[0], values[0]] + endpoints * len(_REGIONS)
        row = tuple(value - origin for value, origin in zip(values[1:], origins))
        if any(row):
            index = deltas.setdefault(row, len(deltas))
            return buildVarDevTable((store.VarDataCount << 16) | index)

    def bounds(master, name):
        pen = ControlBoundsPen(master)
        master[name].draw(pen)
        return pen.bounds or (0, 0, 0, 0)

    tops = [bounds(m, "u18A9")[3] for m in masters]

    def anchor(name):
        # The following letter can extend left of its origin, especially
        # initial/medial dots at 3 px. Tuck the sign under narrow joiners.
        width = font["hmtx"][name][0]
        joining = ".fina" not in name and ".isol" not in name and "._isol" not in name
        x = min(0, max(-80, width - 540)) if joining else 0
        if name == "nirugu.extend":
            x = -190  # Short connector inserted between the base and mark.
        ys = []
        for master, top in zip(masters, tops):
            floor = bounds(master, name)[1]
            if joining and width - x < 540:
                floor = min(floor, -311)
            # Preserve 28 units of white space, grouping similar anchors.
            ys.append(min(0, int((floor - top - 28) // 10) * 10))
        xs = [x + round(.16 * y) if italic else x for y in ys]
        return buildAnchor(xs[0], ys[0], deviceX=device(xs), deviceY=device(ys))

    order = font.getReverseGlyphMap()
    for lookup in font["GPOS"].table.LookupList.Lookup:
        if lookup.LookupType != 4:
            continue
        for table in lookup.SubTable:
            if "u18A9" not in table.MarkCoverage.glyphs:
                continue
            marks = table.MarkArray.MarkRecord
            marks[table.MarkCoverage.glyphs.index("u18A9")].Class = table.ClassCount
            table.ClassCount += 1
            bases = dict(zip(table.BaseCoverage.glyphs, table.BaseArray.BaseRecord, strict=True))
            # Contextual exits were added after the original mark coverage.
            for name in order:
                parent, sep, _ = name.partition(".exit")
                if sep and parent in bases and name not in bases:
                    bases[name] = buildBaseRecord(bases[parent].BaseAnchor.copy())
            names = sorted(bases, key=order.get)
            for name in names:
                bases[name].BaseAnchor.append(anchor(name))
            table.BaseCoverage.glyphs = names
            table.BaseArray.BaseRecord = [bases[n] for n in names]
            table.BaseArray.BaseCount = len(names)
    if deltas:
        store.VarData.append(buildVarData(range(len(locations) - 1), list(deltas)))
        store.VarDataCount += 1


def add_optical_size(font):
    """Add size-dependent end cuts to a compiled weight-only variable font."""
    cyrillic = {name for cp, name in font.getBestCmap().items()
                if 0x400 <= cp <= 0x4ff and chr(cp).isalpha()}
    fits = {name: {(size, peak): _fit(name, cyrillic, size, peak)
                   for size in _REGIONS for peak in (-1, 1)} for name in font.getGlyphOrder()}
    _outlines(font, fits)
    _metrics(font, fits)
    _dotless_spacing(font, fits)
    # Load the original avar before changing fvar's axis count.
    # Preserve the original 8 and 9 px interpolation ratios exactly in
    # F2DOT14. Rounding the 7–10 interval a second time moves some glyphs.
    font["avar"].segments["opsz"] = {
        -1: -1, -9/11: -.875, -7/11: -.75,
        -6/11: -9557/16384, -5/11: -6827/16384,
        -4/11: -.25, -3/11: -.21875, -2/11: -.1875, -1/11: -.140625,
        0: 0, 1: 1,
    }
    axis = Axis()
    axis.axisTag = "opsz"
    axis.minValue = 3
    axis.defaultValue = axis.maxValue = 14
    axis.axisNameID = font["name"].addName("Optical Size", platforms=((3, 1, 0x409),))
    font["fvar"].axes.append(axis)
    for instance in font["fvar"].instances:
        instance.coordinates["opsz"] = 14
    position_dagalga(font)
