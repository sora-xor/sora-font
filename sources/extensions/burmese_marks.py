"""Optical corrections for marks in the confined spaces of Myanmar letters."""

from ufoLib2.objects import Anchor


def _move_anchor(glyph, name, dx=0, dy=0):
    anchor = next(a for a in glyph.anchors if a.name == name)
    anchor.x += dx
    anchor.y += dy


def _fit_ring(glyph, scale, dx=0, dy=0):
    # Keep the counter legible at small sizes. The outer stroke absorbs
    # more of the reduction than the inner contour.
    left, low, right, high = glyph.contours[0].getBounds()
    cx, cy = (left + right) / 2, (low + high) / 2
    for contour, factor in zip(glyph.contours, (scale, (1 + scale) / 2), strict=True):
        for point in contour:
            point.x = round(cx + dx + (point.x - cx) * factor)
            point.y = round(cy + dy + (point.y - cy) * factor)


def adjust(font, weight):
    """Fit after drawing the upright rings, before slanting the anchors."""
    # The right end of NNYA's tail curls up around the lower marks. Leave
    # a little extra room on the right for both the dot and the short HA.
    _move_anchor(font["mynnya"], "b.medial_wa", dx={100: 0, 400: -12, 800: -60}[weight])
    # LLA's hook forms a shallow pocket. Centre the short HA inside it.
    _move_anchor(font["mylla"], "b.medial_wa", dy={100: -76, 400: -50, 800: -10}[weight])
    # Leave space for the right leg of TTA and the descending arm of
    # medial YA in the stacks ဋ္ဇ and စ္ဇျ respectively.
    _move_anchor(font["mytta.alt"], "b.medial_wa", dx={100: 0, 400: -12, 800: -92}[weight])
    _move_anchor(font["myja.sub"], "_b.medial_wa", dx={100: 8, 400: 58, 800: 62}[weight])

    # The short upper arm of medial RA must stop before kinzi + I/II.
    # Keep the curved corner and shorten only the two points of its tip.
    arm = [p for p in font["mymedial_ra_tt"].contours[0] if p.y > font.info.xHeight]
    end = max(p.x for p in arm)
    for point in arm:
        if point.x == end:
            point.x -= {100: 10, 400: 66, 800: 60}[weight]

    # After medial HA, spacing U and UU separate the top sign from the
    # base. Keep that sign over the preceding bowl, inside medial RA.
    anchor = next(a for a in font["myma"].anchors if a.name == "t.i_gkn")
    for name in ("my_u_spacing", "my_uu_spacing"):
        font.lib["public.openTypeCategories"][name] = "base"
        font[name].anchors.append(Anchor(anchor.x - font["myma"].width, anchor.y, "t.i_gkn"))

    if weight == 800:
        # At the heavy end the aperture between the base and medial RA's
        # horizontal strokes is smaller than the uncorrected ring.
        _fit_ring(font["myanusvara"], .86, dy=-18)
        _fit_ring(font["mydot_below"], .88)
        _fit_ring(font["mydot_below_shift"], .88, dx=-80)
