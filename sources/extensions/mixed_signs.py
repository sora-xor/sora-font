"""Allow both North Indic signs to follow a Burmese syllable without a spacer."""

# U+A838 and U+A839 have long tails descending to the left. Applications
# can split the scripts into separate runs (or separate web fonts), so a
# pair lookup cannot protect the preceding dot. Preserve both drawings and
# their right bearings. Reserve space on the left, including for လှူ့, whose
# combined lower mark reaches farther to the right than the dot in န့်.
_INSET = {100: 310, 400: 322, 800: 366}


def extend(masters, italic):
    """Give both slants the same advances and preserve the 676-unit figure grid."""
    for weight, font in masters.items():
        for name in ("uniA838", "uniA839"):
            glyph = font[name]
            glyph.move((_INSET[weight], 0))
            glyph.width += _INSET[weight]

        # Use an explicit tabular drawing. The default centering pass would
        # place the tip back over the Myanmar dot at the heavier weights.
        sign = font["uniA838"]
        grid = sign.copy(name="uniA838.tnum")
        grid.unicodes = []
        grid.width = 676
        if weight == 800:
            # Bring the upright stroke 80 units left, leaving 53 units on
            # its right before the next digit. Shorten only the curved foot.
            # Keep both terminal corners, the stem weight and italic slope.
            if len(grid) != 1 or len(grid[0]) != 20 or grid[0][1].type != "line":
                raise ValueError("Unexpected North Indic rupee drawing")
            grid.move((-80, 0))
            for i, dx in ((0, 80), (1, 80), (2, 72), (3, 60), (4, 52),
                          (16, 12), (17, 52), (18, 60), (19, 72)):
                grid[0][i].x += dx

        font.addGlyph(grid)
        font.lib["public.openTypeCategories"][grid.name] = "base"
        if "} tnum;" not in font.features.text:
            raise ValueError("Missing Sora figure feature")
        rule = f"sub {sign.name} by {grid.name};"
        font.features.text = font.features.text.replace("} tnum;", rule + "\n} tnum;", 1)


def position_na_dot(font):
    """Fit the dot beside the descender of NA without changing its advance."""
    from copy import deepcopy
    from fontTools.misc.roundTools import otRound
    from fontTools.ttLib.tables import otTables as ot
    from fontTools.varLib.builder import buildVarData, buildVarDevTable
    from fontTools.varLib.varStore import VarStoreInstancer

    # A font cannot distinguish a line ending or style break from a script
    # change. Use the same attachment inside a word and at the end of a run.
    # The dedicated lookup created by burmese_position.refine_na_dot keeps
    # the 104-unit in-word clearance and leaves all other bases untouched.
    cmap = font.getBestCmap()
    na, dot = cmap[0x1014], cmap[0x1037]
    tables = (getattr(part, "ExtSubTable", part)
              for lookup in font["GPOS"].table.LookupList.Lookup for part in lookup.SubTable)
    single, = (s for s in tables if isinstance(s, ot.MarkBasePos)
               and s.BaseCoverage.glyphs == [na] and s.MarkCoverage.glyphs == [dot])
    anchors = single.BaseArray.BaseRecord[0].BaseAnchor
    cls = single.MarkArray.MarkRecord[0].Class
    anchor = anchors[cls] = deepcopy(anchors[cls])
    # The lower dot rises as Sora gets heavier. Fit it to the lower part
    # of the stem, allowing for an overhanging italic in the next run.
    anchor.XCoordinate -= 48
    thin, regular, heavy = 136, 176, 200
    if "fvar" not in font:
        weight = font["OS/2"].usWeightClass
        end, span = (thin, 300) if weight < 400 else (heavy, 400)
        anchor.YCoordinate -= otRound(regular + (end - regular) * abs(weight - 400) / span)
        return

    # Retain the existing Y variation of the attachment. Add the two
    # optical corrections on the original weight regions, before rounding.
    store = font["GDEF"].table.VarStore
    axes = font["fvar"].axes
    original = getattr(anchor, "YDeviceTable", None)
    deltas = [regular - thin, regular - heavy]
    if original is not None:
        index = original.StartSize << 16 | original.EndSize
        for i, peak in enumerate((-1, 1)):
            deltas[i] += otRound(VarStoreInstancer(store, axes, {"wght": peak})[index])
    peaks = [region.VarRegionAxis[0].PeakCoord for region in store.VarRegionList.Region]
    anchor.YCoordinate -= regular
    anchor.Format = 3
    anchor.YDeviceTable = buildVarDevTable(len(store.VarData) << 16)
    store.VarData.append(buildVarData([peaks.index(-1), peaks.index(1)], [deltas]))
    store.VarDataCount = len(store.VarData)
