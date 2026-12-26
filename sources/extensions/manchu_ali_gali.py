"""Keep Ali Gali rings and combining marks with the syllables they belong to."""

from math import radians, tan

from fontTools.pens.recordingPen import DecomposingRecordingPointPen
from ufoLib2.objects import Point


def _forms(font):
    for name in sorted(font.keys()):
        parts = name.split(".")
        if len(parts) < 3 or parts[-1] == "mnc":
            continue
        letters, form, position = parts[:3]
        final = position in ("isol", "fina") or parts[-1] in ("_isol", "_fina")
        if letters == "u188F" and not final:
            # Give the hook of NNA room before the high entry on U+1877.
            yield name, False
        elif letters.startswith("u189A") and form in ("Hy2", "HyA", "Hy2A") and not final:
            yield name, False
        elif letters == "u189A" and form == "Hy" and position == "init":
            yield name, final
        elif letters.startswith("u18A8") and form != "Wc":
            if not final or form in ("Bc", "Wd", "BcO", "BcOh"):
                yield name, final


def _fit(font, name, final, index, skew):
    """Move the end of a joining spine beyond the ring, keeping the same angle."""
    original = font[name]
    glyph = font.newGlyph(name + ".mnc")
    pen = DecomposingRecordingPointPen(font)
    original.drawPoints(pen)
    pen.replay(glyph.getPointPen())

    def x(p):
        return p.x - skew * (p.y - 365)

    if name.startswith("u188F."):
        glyph.width = original.width + (58, 94, 135)[index]
    else:
        # Reserve enough space for the upstroke on a following l or f.
        edge = max(x(p) for c in glyph for p in c if p.y > 440)
        margin = (74, 66, 56)[index] if final else (104, 117, 134)[index]
        # Match upright and italic advances despite rounding the shear.
        glyph.width = 20 * ((round(edge) + margin + 10) // 20)
    if final:
        return

    # Fit the existing cap to the shared joining stroke at this weight.
    # An extra contour would leave overlapping edges.
    _, low, _, high = font["nirugu"].contours[0].bounds
    half = (high - low) / 2
    out = glyph.width + (44, 36, 32)[index]
    contour = max(glyph, key=len)
    j, end = max(((j, p) for j, p in enumerate(contour) if p.type == "line" and p.y == low),
                 key=lambda v: x(v[1]))
    upper = contour[(j + 1) % len(contour)]
    if upper.type != "line" or upper.y != high:
        # In Bc and Wd a rounded arch goes straight into the next glyph.
        # Insert the cap between the bottom edge and the return curve.
        contour.insert(j, Point(round(out - skew * half), low, "line"))
        contour.insert(j + 1, Point(round(out + skew * half), high, "line"))
        end.x, end.y = round(x(end) + skew * half), high
    else:
        end.x = round(out - skew * half)
        upper.x = round(out + skew * half)


def extend(masters, italic):
    forms = list(_forms(masters[400]))
    rules = ["feature rclt {", "  script mong;", "  language MCH;"]
    rules.extend(f"  sub {name} by {name}.mnc;" for name, _ in forms)
    rules.append("} rclt;")
    skew = tan(radians(9)) if italic else 0
    for index, weight in enumerate((100, 400, 800)):
        font = masters[weight]
        for name, final in forms:
            _fit(font, name, final, index, skew)
        # The shared mark lookup cannot address the new localized glyphs.
        # Keep U+1885, U+1886 and U+18A9 at the preceding base's origin.
        bases = " ".join(sorted(n for n in font.keys() if n.endswith(".mnc")))
        font.features.text += "\n" + "\n".join(rules) + "\n"
        font.features.text += (
            "feature mark {\n  script mong;\n  language MCH;\n"
            f"  pos base [{bases}] <anchor 0 0> mark @Mongolian;\n"
            "} mark;\n"
        )
