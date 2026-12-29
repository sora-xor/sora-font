"""Optically fitted Latin small capitals for the expanded Sora masters."""

from math import radians, tan
from unicodedata import name

from fontTools.misc.transform import Transform
from fontTools.pens.recordingPen import DecomposingRecordingPen, lerpRecordings, replayRecording
from fontTools.pens.transformPen import TransformPen

# Source for weight compensation, fraction towards it, vertical height,
# horizontal proportion and extra sidebearing per side. Scaling a 730-unit
# capital uniformly makes it pale next to lowercase text. Choose slightly
# heavier drawings in the light and regular masters, then open the proportions
# at ExtraBold rather than sacrificing its already small counters.
_FIT = {
    100: (400, .08, 574, .85, 12),
    400: (800, .16, 588, .86, 11),
    800: (800, 0, 606, .90, 8),
}


def _outline(font, glyph_name):
    pen = DecomposingRecordingPen(font)
    font[glyph_name].draw(pen)
    return pen.value


def _draw(font, heavier, source, target, mix, height, width_scale, margin, lean):
    a, b = font[source], heavier[source]
    g = font.newGlyph(target)
    g.width = round((a.width + mix * (b.width - a.width)) * width_scale) + 2 * margin
    font.lib["public.openTypeCategories"][target] = "base"

    # Scale in unslanted coordinates, preserving the 9-degree italic angle.
    cap = font.info.capHeight
    sy = height / cap
    shear = (sy - width_scale) * lean
    transform = Transform(width_scale, 0, shear, sy, margin - shear * cap / 2, 0)
    drawing = _outline(font, source)
    if mix:
        drawing = lerpRecordings(drawing, _outline(heavier, source), mix)
    replayRecording(drawing, TransformPen(g.getPen(), transform))

    # Keep marks above or below a precomposed accent as well as the plain
    # letter. Preserve off-centre attachments (e.g. Ɲ and Ƴ) across weights.
    anchors = {v.name: v for v in b.anchors}
    for anchor in a.anchors:
        other = anchors[anchor.name]
        x, y = transform.transformPoint((anchor.x + mix * (other.x - anchor.x),
                                         anchor.y + mix * (other.y - anchor.y)))
        g.appendAnchor(dict(name=anchor.name, x=round(x), y=round(y)))
    bound = g.getBounds(font)
    for key, y in (("top", max(height, bound.yMax)), ("bottom", min(0, bound.yMin))):
        if key not in anchors:
            x = g.width / 2 + lean * (y - height / 2)
            g.appendAnchor(dict(name=key, x=round(x), y=round(y)))


def _kern(font, caps):
    # Copy capital-to-capital classes and their exceptions. Keep separate
    # groups so no default text or Cyrillic kerning changes.
    refs = caps.copy()
    for group, names in list(font.groups.items()):
        members = [caps[n] for n in names if n in caps]
        if members and group.startswith(("public.kern1.", "public.kern2.")):
            refs[group] = group + ".sc"
            font.groups[refs[group]] = members
    pairs = {(refs[left], refs[right]): round(value * .74)
             for (left, right), value in font.kerning.items() if left in refs and right in refs}
    font.kerning.update(pairs)


def _features(font, letters, caps):
    # locl runs first, selecting idotaccent for Azerbaijani and Turkish.
    # Run before stylistic alternates and liga so e.g. "fi" becomes F + I.
    lower = {}
    for char, glyph in letters.items():
        if char.islower():
            upper = {"ß": "ẞ", "ȷ": "J"}.get(char, char.upper())
            lower[glyph] = " ".join(caps[letters[c]] for c in upper)
    lower["idotaccent"] = caps[letters["İ"]]
    for glyph in ("iogonek", "uni0133", "uni1ECB"):
        lower[glyph + ".dotless"] = lower[glyph]
    blocks = []
    for tag, mapping in (("smcp", lower), ("c2sc", caps)):
        blocks.append(f"feature {tag} {{")
        blocks.extend(f"sub {src} by {dst};" for src, dst in mapping.items())
        blocks.append(f"}} {tag};")
    text = font.features.text
    if text.count("} locl;") != 1:
        raise ValueError("Expected Sora Latin localization before small caps")
    font.features.text = text.replace("} locl;", "} locl;\n\n" + "\n".join(blocks))


def extend(masters, italic):
    lean = tan(radians(9)) if italic else 0
    for weight, font in masters.items():
        letters = {chr(cp): g.name for g in font for cp in g.unicodes
                   if name(chr(cp), "").startswith("LATIN ")}
        caps = {glyph: glyph + ".sc" for c, glyph in letters.items() if c.isupper()}
        other, mix, height, sx, margin = _FIT[weight]
        for source, target in caps.items():
            _draw(font, masters[other], source, target, mix, height, sx, margin, lean)
        _kern(font, caps)
        _features(font, letters, caps)
