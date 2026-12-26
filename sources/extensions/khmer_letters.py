"""Sora shoulders for ក, គ and ឝ, their vowel ligatures and coeng forms."""


def _arch(points, join, crown, tension):
    """Fit two tangent cubics to the existing vertical strokes."""
    left, a, b, apex, c, d, right = points
    apex.y = b.y = c.y = crown
    left.y = right.y = join
    a.y = d.y = round(join + .60 * (crown - join))
    b.x = round(apex.x + tension * (left.x - apex.x))
    c.x = round(apex.x + tension * (right.x - apex.x))


def refine(glyph, weight):
    """Reshape the arch before fitting the body and applying the italic angle."""
    if glyph.name.startswith(("uni1780", "uni1782", "uni179D")):
        # Invert the deep curve of Sora U. Give the top of the arch a
        # little more ink, keeping the white slit below the roof intact.
        body = glyph.contours[2 if glyph.name.startswith("uni179D") else 1]
        i = (100, 400, 800).index(weight)
        outer = (272, 232, 208)[i]
        inner = (272, 246, 242)[i]
        _arch(body[-16:-9], inner, body[-13].y - (2, 10, 5)[i], .62)
        _arch(body[-7:], outer, body[-4].y, .64)
    elif glyph.name in ("uni17D21780", "uni17D21782", "uni17D2179D"):
        # The coeng forms have less depth and a diagonal inside គ and ឝ.
        # Leave the counter open at the join even in ExtraBold.
        body = glyph.contours[-1]
        _arch(body[-16:-9], -138, body[-13].y, .64)
        _arch(body[-7:], -150, body[-4].y, .65)

    # The right halves of AA and AU share the same drawing. Carry the
    # horizontal stroke onto the shoulder, even in Thin. On ង keep the
    # characteristic knot separate, with clearance in ExtraBold too.
    name = glyph.name
    if name[7:11] not in ("17B6", "17C5"):
        return
    base = name[:7]
    vowel = glyph.contours[0 if name == "uni178917B6.a" else -1]
    if base == "uni1784":
        x = max(vowel[6].x, glyph.contours[0][11].x + 38)
    elif base == "uni1785":
        x = vowel[6].x - 24
    elif base in ("uni1781", "uni1789", "uni178C", "uni178E",
                  "uni1791", "uni1793", "uni1796", "uni17A0"):
        crown = max(p.x for c in glyph if c is not vowel for p in c
                    if p.type and 580 <= p.y <= 595)
        x = crown + 32
    else:
        return
    vowel[6].x = vowel[7].x = x
