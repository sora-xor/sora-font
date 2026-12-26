"""OpenType layout for Egyptian signs, rectangular groups and insertions.

A small set of reusable composite sizes keeps the repertoire below TrueType's
glyph limit. GSUB picks a size and GPOS distributes signs inside a single cell.
No rule depends on the number of base signs or enumerates pairs of glyphs.
"""

from functools import cache
from itertools import product
from math import cos, pi, radians, sin, tan

from fontTools.otlLib.builder import (
    LOOKUP_FLAG_IGNORE_BASE_GLYPHS,
    LOOKUP_FLAG_IGNORE_MARKS,
    buildAnchor,
    buildCoverage,
    buildLookup,
    buildMarkBasePosSubtable,
    buildSingleSubstSubtable,
    buildValue,
)
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import UNSCALED_COMPONENT_OFFSET, Glyph
from fontTools.varLib.featureVars import sortFeatureList

CELL = 740
# Horizontal and vertical bounds, independent of the active weight.
SIZES = {"cell": (704, 744), "row": (704, 352), "half": (354, 352), "third": (227, 228)}
VERTICAL, HORIZONTAL, OVERLAY, START, END = 0x13430, 0x13431, 0x13436, 0x13437, 0x13438
INSERT = {
    0x13432: (-228, 245), 0x13433: (-228, -245), 0x13434: (228, 245),
    0x13435: (228, -245), 0x13439: (0, 0), 0x1343A: (0, 245), 0x1343B: (0, -245),
}


def _context(coverages, actions, positioning=False):
    """Make a format 3 contextual rule using shared coverage tables."""
    rule = ot.ChainContextPos() if positioning else ot.ContextSubst()
    rule.Format = 3
    records = []
    for position, index in actions:
        record = ot.PosLookupRecord() if positioning else ot.SubstLookupRecord()
        record.SequenceIndex = position
        record.LookupListIndex = index
        records.append(record)
    if positioning:
        # GPOS type 8 works on clients that skip type 7. The context here
        # consists entirely of the input group, with no surrounding signs.
        rule.BacktrackCoverage = []
        rule.InputCoverage = coverages
        rule.LookAheadCoverage = []
        rule.PosLookupRecord = records
        rule.PosCount = len(records)
    else:
        rule.Coverage = coverages
        rule.GlyphCount = len(coverages)
        rule.SubstLookupRecord = records
        rule.SubstCount = len(records)
    return rule


def _register(table, features):
    lang = ot.LangSys()
    lang.LookupOrder = None
    lang.ReqFeatureIndex = 0xFFFF
    lang.FeatureIndex = []
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    records = table.FeatureList.FeatureRecord
    for tag, lookups in features.items():
        record = ot.FeatureRecord()
        record.FeatureTag = tag
        record.Feature = ot.Feature()
        record.Feature.FeatureParams = None
        record.Feature.LookupListIndex = lookups
        record.Feature.LookupCount = len(lookups)
        lang.FeatureIndex.append(len(records))
        records.append(record)
    table.FeatureList.FeatureCount = len(records)
    lang.FeatureCount = len(lang.FeatureIndex)
    script = ot.ScriptRecord()
    script.ScriptTag = "egyp"
    script.Script = ot.Script()
    script.Script.DefaultLangSys = lang
    script.Script.LangSysRecord = []
    script.Script.LangSysCount = 0
    scripts = table.ScriptList.ScriptRecord
    scripts.append(script)
    scripts.sort(key=lambda item: item.ScriptTag)
    table.ScriptList.ScriptCount = len(scripts)
    sortFeatureList(table)


def _patterns():
    """Yield controls interleaved with (size, x, y, columns, rows) in logical reading order."""
    # Wide, shallow signs such as N35 retain the width of a whole row.
    # The special cases precede generic stacks of the same length.
    for rows in (2, 3):
        pattern = []
        for i in range(rows):
            if i:
                pattern.append(VERTICAL)
            pattern.append(("shallow", 0, (rows - 1 - 2 * i) * 120, 1, rows))
        yield pattern
    for rows in range(1, 4):
        for columns in product(range(1, 4), repeat=rows):
            if columns == (1,):
                continue
            pattern = []
            for i, count in enumerate(columns):
                if i:
                    pattern.append(VERTICAL)
                y = (rows - 1 - 2 * i) * (CELL / rows) / 2
                size = "third" if max(rows, count) == 3 else "row" if count == 1 else "half"
                for j in range(count):
                    if j:
                        pattern.append(HORIZONTAL)
                    x = (2 * j + 1 - count) * CELL / count / 2
                    pattern.append((size, x, y, count, rows))
            yield pattern
    # Explicit segments reverse the default precedence, for example two
    # vertical pairs placed side by side rather than three rows.
    for left, right in ((1, 2), (2, 1), (2, 2)):
        pattern = []
        for x, count in ((-185, left), (185, right)):
            if pattern:
                pattern.append(HORIZONTAL)
            if count == 1:
                pattern.append(("half", x, 0, 2, 1))
            else:
                pattern.extend([START, ("half", x, 185, 2, 2), VERTICAL, ("half", x, -185, 2, 2), END])
        yield pattern
    yield [("cell", 0, 0, 1, 1), OVERLAY, ("cell", 0, 0, 1, 1)]
    for control, (dx, dy) in INSERT.items():
        # These are the conventional coordinates of the seven insertion
        # points. The SVG compositor additionally measures actual white space.
        yield [("cell", 0, 0, 1, 1), control, ("third", dx, dy, 3, 3)]


def set_blank_forms(font, names):
    """Use the font's SPACE for each Egyptian full and half blank.

    The blank letters express an empty part of a quadrat. They must carry
    their own signs' advances and take part in grouping like visible signs.
    Reuse SPACE directly in each size to keep the component graph flat.
    """
    space = font.getBestCmap()[0x20]
    glyf = font["glyf"]
    if glyf[space].numberOfContours:
        raise ValueError("Expected a blank, simple SPACE glyph")
    for name in names:
        pen = TTGlyphPen(glyf.glyphs)
        pen.addComponent(space, (1, 0, 0, 1, 0, 0))
        glyph = pen.glyph(componentFlags=UNSCALED_COMPONENT_OFFSET)
        glyph.xMin = glyph.yMin = glyph.xMax = glyph.yMax = 0
        glyf[name] = glyph


def _dotted_circle(slope):
    """Draw a visible dotted circle for explicitly typed U+25CC."""
    pen = TTGlyphPen(None)
    for i in range(12):
        angle = i * pi / 6
        y = round(365 + 255 * sin(angle))
        x = round(330 + 255 * cos(angle) + slope * (y - 365))
        pen.moveTo((x + 32, y))
        pen.qCurveTo((x + 32, y - 32), (x, y - 32))
        pen.qCurveTo((x - 32, y - 32), (x - 32, y))
        pen.qCurveTo((x - 32, y + 32), (x, y + 32))
        pen.qCurveTo((x + 32, y + 32), (x + 32, y))
        pen.closePath()
    return pen.glyph()


def add_layout(font, italic, envelopes):
    """Use the same reference geometry for the cover and variable faces."""
    cmap = font.getBestCmap()
    glyf, hmtx = font["glyf"], font["hmtx"]
    variations = font["gvar"].variations if "gvar" in font else None
    slope = tan(radians(9)) if italic else 0

    def variant(name, glyph, width):
        if glyph.isComposite():
            component, (sx, _, _, sy, x, y) = glyph.components[0].getComponentInfo()
            base = glyf[component]
            if not base.numberOfContours:
                glyph.xMin = glyph.yMin = glyph.xMax = glyph.yMax = 0
            else:
                # Positive axis-aligned scaling preserves the extrema.
                # Use the quantized F2Dot14 matrix written by the pen.
                glyph.xMin, glyph.xMax = (round(v * sx + x) for v in (base.xMin, base.xMax))
                glyph.yMin, glyph.yMax = (round(v * sy + y) for v in (base.yMin, base.yMax))
        else:
            glyph.recalcBounds(glyf)
        glyf[name] = glyph
        hmtx[name] = width, glyph.xMin
        if variations is not None:
            variations[name] = []

    # CoreText inserts dotted circles inside a dense group, including one
    # at a consumed variation selector that never goes through GSUB. Give
    # that placeholder zero ink and advance. Explicit circles get a drawing
    # during composition below.
    dot = "uni25CC.placeholder"
    visible = "uni25CC"
    # The variable family already has a weight-aware dotted circle.
    # Put any new advancing glyph before the zero-width fitted signs
    # so hmtx can continue sharing their trailing advance.
    if 0x25CC not in cmap:
        variant(visible, _dotted_circle(slope), 660)
    variant(dot, Glyph(), 0)
    for table in font["cmap"].tables:
        if table.isUnicode() and table.format in (4, 12):
            table.cmap[0x25CC] = dot

    # Each orientation has its own clockwise base. Size forms use only
    # positive uniform scales, without reflections, shear or nesting.
    mirrors = {name: name + ".mirror" for name in envelopes}
    expanded = {cmap[cp] + ".vs1" for cp in range(0x13443, 0x13447)}
    substitutions = {size: {} for size in SIZES}
    fitted_forms = {}
    for size, (maxw, maxh) in SIZES.items():
        for reflected in (False, True):
            for base, height in envelopes.items():
                if base in expanded:
                    continue
                name = mirrors[base] if reflected else base
                width = hmtx[name][0]
                scale = min(1, maxw / width, maxh / height)
                # For a tall sign the same constraint can determine several
                # fits. Reuse the identical composite and its zero advance.
                key = (name, scale)
                if key in fitted_forms:
                    substitutions[size][name] = fitted_forms[key]
                    continue
                destination = name + "." + size
                fitted_forms[key] = destination
                substitutions[size][name] = destination
                transform = (scale, 0, 0, scale, (CELL - scale * width) / 2, (1 - scale) * 365)
                pen = TTGlyphPen(glyf.glyphs)
                pen.addComponent(name, transform)
                variant(destination, pen.glyph(componentFlags=UNSCALED_COMPONENT_OFFSET), 0)

    blanks = [cmap[0x13441], cmap[0x13442]]
    blanks += [mirrors[name] for name in blanks]
    set_blank_forms(font, blanks + [forms[name] for forms in substitutions.values() for name in blanks])

    # A VS1 loss fills its entire assigned slot. Snap shared boundaries
    # before subtracting the placement offset so even thirds meet exactly.
    # Cancel the italic row displacement for these axis-aligned rectangles.
    patterns = sorted(_patterns(), key=len, reverse=True)
    losses = {}
    extra = {size: set() for size in SIZES}

    def bounds(slot, rtl):
        _, x, y, columns, rows = slot
        if rtl:
            x = -x
        dx, dy = round(x + slope * y), round(y)
        return (round(370 + x - 370 / columns) - dx, round(365 + y - 370 / rows) - dy,
                round(370 + x + 370 / columns) - dx, round(365 + y + 370 / rows) - dy)

    for pattern in patterns:
        for slot in pattern:
            if isinstance(slot, int) or slot[0] == "shallow":
                continue
            for rtl in (False, True):
                box = bounds(slot, rtl)
                if box not in losses:
                    left, bottom, right, top = box
                    pen = TTGlyphPen(None)
                    pen.moveTo((left, bottom))
                    pen.lineTo((left, top))
                    pen.lineTo((right, top))
                    pen.lineTo((right, bottom))
                    pen.closePath()
                    rect = pen.glyph()
                    mapping = {}
                    for base in sorted(expanded):
                        dest = f"{base}.l{len(losses)}"
                        variant(dest, rect, 0)
                        mapping[base] = mapping[mirrors[base]] = dest
                    losses[box] = mapping
                extra[slot[0]].update(losses[box].values())

    # The damage mark belongs to a slot, even when the same fitted sign
    # outline is reused at several sizes. Leave room for italic row offsets.
    masks = [cmap[cp] for cp in range(0x13447, 0x13456)]
    dimensions = {"cell": (704, 740), "row": (670 if italic else 704, 352),
                  "half": (308 if italic else 354, 352),
                  "third": (166 if italic else 226, 228),
                  "shallow": (660 if italic else 704, 216)}
    standalone = {}
    for name in (*envelopes, *mirrors.values()):
        width = hmtx[name][0]
        if width < CELL:
            fit = max(w for w in (240, 300, 360, 440, 520, 600, 680) if w <= width)
            standalone.setdefault(fit, []).append(name)
            dimensions[fit] = (fit, CELL)
    damage = {}
    for index, (key, (width, height)) in enumerate(dimensions.items()):
        mapping = {}
        for mark in masks:
            pen = TTGlyphPen(glyf.glyphs)
            pen.addComponent(mark, (width / CELL, 0, 0, height / CELL, 0, 365 * (1 - height / CELL)))
            dest = f"{mark}.d{index}"
            variant(dest, pen.glyph(componentFlags=UNSCALED_COMPONENT_OFFSET), 0)
            mapping[mark] = dest
        damage[key] = mapping

    # A logical-order shaper runs the first ccmp lookup before rtla. A
    # visual-order shaper like HarfBuzz reverses the buffer and applies rtla
    # first. Distinguish these two passes before grouping asymmetric rows.
    logical, reverse = {}, {}
    for cp in range(0x13430, 0x1343C):
        name = cmap[cp]
        logical[name] = name + ".logical"
        reverse[name] = name + ".rtl"
        reverse[logical[name]] = name + ".logicalRTL"
    for operator_name in (*logical.values(), *reverse.values()):
        variant(operator_name, Glyph(), 0)
    for bits in range(1, 16):
        swapped = ((bits & 3) << 2) | (bits >> 2)
        reverse[cmap[0x13446 + bits]] = cmap[0x13446 + swapped]
    font.setGlyphOrder(glyf.glyphOrder)
    gids = font.getReverseGlyphMap()
    sub = font["GSUB"].table
    pos = font["GPOS"].table
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    # The dotted circle is a base, not a combining mark. Egyptian signs
    # use the unclassified GDEF class, so their dedicated lookups can
    # skip the placeholder while retaining the real marks and sign bases.
    classes[dot] = 1
    skip_dot = LOOKUP_FLAG_IGNORE_BASE_GLYPHS
    group_flags = skip_dot | LOOKUP_FLAG_IGNORE_MARKS
    all_masks = masks + [name for mapping in damage.values() for name in mapping.values()]
    for mark in [cmap[0x13440], *all_masks]:
        classes[mark] = 3

    def lookup(table, subtables, flags=0):
        lookups = table.LookupList.Lookup
        lookups.append(buildLookup(subtables, flags))
        return len(lookups) - 1

    def single(mapping):
        # Use compact format 1 substitutions on the contiguous ranges.
        # A single nonconsecutive entry otherwise forces an entire 10,000
        # element array of destination IDs. Keep sparse maps in format 2.
        if len(mapping) > 1024:
            runs = {}
            for source, target in mapping.items():
                delta = gids[target] - gids[source]
                runs.setdefault(delta, {})[source] = target
                if len(runs) > 40:
                    break
            else:
                return lookup(sub, [buildSingleSubstSubtable(part) for part in runs.values()])
        return lookup(sub, [buildSingleSubstSubtable(mapping)])

    prepare = single(logical)
    rtl = single({**mirrors, **reverse})
    signs = [*envelopes, *mirrors.values()]
    plain = buildCoverage(signs, gids)
    toggle = single({**mirrors, **{v: k for k, v in mirrors.items()}})
    reflect = lookup(sub, [_context([plain, buildCoverage([cmap[0x13440]], gids)], [(0, toggle)])],
                     skip_dot)
    # The shallow class reuses the row components. It needs no additional
    # outlines and is identical in the cover and variable masters.
    shallow = {name for name, height in envelopes.items()
               if height * min(1, 704 / hmtx[name][0]) <= 216}
    shallow.update(mirrors[name] for name in tuple(shallow))
    narrow = buildCoverage(shallow, gids)
    sizes = {size: single(mapping) for size, mapping in substitutions.items()}
    groups = {size: buildCoverage(set(mapping.values()) | extra[size], gids)
              for size, mapping in substitutions.items()}
    expand = {box: single(mapping) for box, mapping in losses.items()}
    mask_coverage = buildCoverage(masks, gids)
    mirror_tag = buildCoverage([cmap[0x13440]], gids)

    def mask_rules(coverage, key):
        # The grouping lookup skips marks. Re-enter with marks visible at
        # the chosen sign, allowing an intervening explicit mirror control.
        apply = single(damage[key])
        return [_context([coverage, mask_coverage], [(1, apply)]),
                _context([coverage, mirror_tag, mask_coverage], [(2, apply)])]

    hatch = {key: lookup(sub, mask_rules(plain, key), skip_dot) for key in (*SIZES, "shallow")}
    individual = lookup(sub, [rule for width, names in standalone.items()
                              for rule in mask_rules(buildCoverage(names, gids), width)], skip_dot)
    sizes["shallow"] = sizes["row"]
    groups["shallow"] = buildCoverage([substitutions["row"][name] for name in shallow], gids)
    fitted = buildCoverage({g for group in groups.values() for g in group.glyphs}, gids)

    @cache
    def move(x, y, advance):
        rule = ot.SinglePos()
        rule.Format = 1
        rule.Coverage = fitted
        rule.Value = buildValue({"XPlacement": x, "YPlacement": y, "XAdvance": advance})
        rule.ValueFormat = rule.Value.getFormat()
        return lookup(pos, [rule])

    @cache
    def operator(cp, mode):
        name = cmap[cp]
        if mode != "visual":
            name = logical[name]
        return buildCoverage([name if mode == "ltr" else reverse[name]], gids)

    sub_rules, pos_rules = [], []
    for pattern in patterns:
        for mode in ("ltr", "visual", "logical"):
            inputs = pattern[::-1] if mode == "visual" else pattern
            trailing = min if mode == "logical" else max
            last = trailing(i for i, value in enumerate(inputs) if isinstance(value, tuple))
            before, after, scale, place = [], [], [], []
            for i, value in enumerate(inputs):
                if isinstance(value, int):
                    before.append(operator(value, mode))
                    after.append(before[-1])
                else:
                    size, x, y, _, _ = value
                    x = (-x if mode != "ltr" else x) + slope * y
                    before.append(narrow if size == "shallow" else plain)
                    after.append(groups[size])
                    scale.append((i, hatch[size]))
                    if size != "shallow":
                        scale.append((i, expand[bounds(value, mode != "ltr")]))
                    scale.append((i, sizes[size]))
                    place.append((i, move(round(x), round(y), CELL if i == last else 0)))
            sub_rules.append(_context(before, scale))
            pos_rules.append(_context(after, place, positioning=True))
    compose = lookup(sub, sub_rules, group_flags)
    position = lookup(pos, pos_rules, group_flags)
    # Attach quarter-damage marks to the actual width of the preceding sign.
    marks = {name: (0, buildAnchor(0, 365)) for name in all_masks}
    bases = {name: {0: buildAnchor(hmtx[name][0] // 2, 365)} for name in signs}
    subtables = [buildMarkBasePosSubtable(marks, bases, gids)]
    # Contiguous runs can share a single array of identical anchors. A
    # single array for all fitted bases would overflow the 16-bit offsets.
    for start in range(0, len(fitted.glyphs), 512):
        chunk = {name: {0: buildAnchor(CELL // 2, 365)}
                 for name in fitted.glyphs[start:start + 512]}
        subtables.append(buildMarkBasePosSubtable(marks, chunk, gids))
    attach = lookup(pos, subtables, skip_dot)
    # HarfBuzz applies ccmp inside individual USE syllables. A reversed
    # segment boundary may divide a two-column group into multiple syllables.
    # Compose the group in rlig, after direction and reflection are resolved.
    # Explicit reflection must also see across CoreText's syllable split.
    # Before grouping, leave only the inserted chain of placeholders inert.
    show = single({dot: visible})
    dots = buildCoverage([dot], gids)
    restore = lookup(sub, [
        _context([dots, buildCoverage([dot, cmap[0x13440], *masks], gids)], []),
        _context([dots], [(0, show)]),
    ])
    for record in sub.FeatureList.FeatureRecord:
        if record.FeatureTag == "ccmp":
            record.Feature.LookupListIndex.append(show)
            record.Feature.LookupCount += 1
    _register(sub, {"rtla": [rtl], "ccmp": [prepare, restore], "rlig": [reflect, compose, individual]})
    _register(pos, {"dist": [position], "mark": [attach]})
