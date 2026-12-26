"""Check Sora Egyptian Cover against the pinned Latin masters and corrections."""

import argparse
from io import BytesIO
from pathlib import Path
from subprocess import check_output

import pathops
import uharfbuzz as hb
from extensions.egyptian_cover import normalize
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import skPathFromGlyph


def _contours(font, name):
    points, ends, flags = font["glyf"][name].getCoordinates(font["glyf"])
    raw = list(zip(points, flags))
    start = 0
    result = []
    for end in ends:
        result.append(raw[start:end + 1])
        start = end + 1
    return result


def _shape(font, text, features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    return [(glyph.codepoint, pos.x_advance, pos.x_offset, pos.y_offset)
            for glyph, pos in zip(buf.glyph_infos, buf.glyph_positions)]


def _check_features(font, shaped):
    """Require named, usable alternates and the correct turned comma for case."""
    features = font["GSUB"].table.FeatureList.FeatureRecord
    params = next(f.Feature.FeatureParams for f in features if f.FeatureTag == "ss01")
    if not params or font["name"].getDebugName(params.UINameID) != "Alternate letters, seven and asterisk":
        raise ValueError("Missing ss01 description")
    default = _shape(shaped, "V*V", {})
    alternate = default.copy()
    alternate[1] = (font.getGlyphID("asterisk.salt"), *default[1][1:])
    for feature in ("ss01", "salt", "aalt"):
        if _shape(shaped, "V*V", {feature: True}) != alternate:
            raise ValueError(f"Split asterisk or kerning changed in {feature}")
    for base, mark in (("a", "uni0312"), ("A", "uni0312.case"), ("Â", "uni0312.case")):
        run = _shape(shaped, base + "\u0312", {})
        if len(run) != 2 or run[1][:2] != (font.getGlyphID(mark), 0):
            raise ValueError(f"Wrong turned comma after {base}")


def check_cover(original, candidate, corrections):
    """Check each contour, metric and retained mapping after binary round trip."""
    before, after = (TTFont(BytesIO(data), lazy=True) for data in (original, candidate))
    versions = {item.toUnicode() for item in after["name"].names if item.nameID == 5}
    if versions != {f"Version {after['head'].fontRevision:.3f}"}:
        raise ValueError(f"Wrong unhinted Cover version records: {versions}")
    if any(tag in after for tag in ("fpgm", "cvt ")) or after["maxp"].maxSizeOfInstructions:
        raise ValueError("Cover still contains TrueType hinting")
    if (after["prep"].program.getBytecode() != bytes.fromhex("b801ff85b0048d")
            or after["maxp"].maxStackElements < 1):
        raise ValueError("Cover needs the same smart dropout control as the variable font")
    order = before.getGlyphOrder().copy()
    order[order.index("uni00AD")] = "asterisk.salt"
    if after.getGlyphOrder()[:len(order)] != order:
        raise ValueError("Cover glyph IDs or PostScript names changed")
    if any(0xAD in table.cmap for table in after["cmap"].tables):
        raise ValueError("Soft hyphen should be handled by the layout engine")
    cmap = after.getBestCmap()
    for code, name in before.getBestCmap().items():
        if code != 0xAD and cmap.get(code) != name:
            raise ValueError(f"Original U+{code:04X} was dropped or remapped")
    for metric in ("ascent", "descent", "lineGap"):
        if getattr(before["hhea"], metric) != getattr(after["hhea"], metric):
            raise ValueError(f"Cover {metric} changed")
    joins = {"Eth": 2, "Dcroat": 2, "dcroat": 2, "hbar": 1, "tbar": 1,
             "aogonek": 2, "eogonek": 2, "Uogonek": 1, "uogonek": 1}
    for target in order:
        reference = corrections if target in ("asterisk", "uni1E9E") else before
        name = "asterisk" if target == "asterisk.salt" else target
        glyph = after["glyf"][target]
        if hasattr(glyph, "program") and glyph.program.getBytecode():
            raise ValueError(f"Residual hint program in {name}")
        if glyph.isComposite() and any(hasattr(part, "transform")
                                       or after["glyf"][part.glyphName].isComposite()
                                       for part in glyph.components):
            raise ValueError(f"Invalid Latin component in {name}")
        old, new = _contours(reference, name), _contours(after, target)
        if name in ("equal", "lessequal", "logicalnot", "plusminus"):
            width, left = after["hmtx"][name]
            if (width != before["hmtx"]["plus"][0] or left != glyph.xMin
                    or abs(width - glyph.xMax - left) > 1):
                raise ValueError(f"Operator {name} must be centred on the plus advance")
            dx = left - before["hmtx"][name][1]
            old = [[((x + dx, y), flag) for (x, y), flag in contour] for contour in old]
        elif reference["hmtx"][name] != after["hmtx"][target]:
            raise ValueError(f"Changed Latin metrics in {target}")
        if name in joins:
            # Compare filled areas. Replacing intersections with integer
            # curve ends can move the outline by a fraction of a font unit.
            source = skPathFromGlyph(name, before.getGlyphSet())
            result = skPathFromGlyph(name, after.getGlyphSet())
            diff = pathops.op(source, result, pathops.PathOp.XOR)
            if len(new) != joins[name] or diff.area > .0005 * result.area:
                raise ValueError(f"Changed silhouette or detached stroke in {name}")
            continue
        if old != new:
            # A reflection reverses winding. Allow reversing the path about
            # its starting point, but retain every control point and flag.
            flipped = [path[:1] + path[:0:-1] for path in old]
            if flipped != new:
                raise ValueError(f"Latin outline changed in {name}")
    a, b = (hb.Font(hb.Face(data)) for data in (original, candidate))
    _check_features(after, b)
    for sample in ("SORA NEXUS", "Sora Nexus Whitepaper", "AV To WA fi ffi",
                   "9 ½ ¼ ¾ (59%) [A] {A} «Ä» Šü ü Ü ÿ Ð Ď",
                   "Å ą ę Ų ų Đ đ ħ ŧ co\u00ADoperate V-V",
                   "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"):
        for features in ({}, {"tnum": True, "case": True, "ss01": True}):
            if _shape(a, sample, features) != _shape(b, sample, features):
                raise ValueError(f"Latin text shaping changed in {sample!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("covers", type=Path, nargs="*", help="optional finished cover TTFs")
    candidates = parser.parse_args().covers
    root = Path(__file__).resolve().parent.parent
    revision = "7f9a9c5d0ccd1c099cfac420aa27133df1c5fdc4"
    text_revision = "c00c43e1cc5fa4a69c316f58daf2867e97f1fa5a"
    inputs = {}
    for name in ("Sora-Regular.ttf", "Sora-Bold.ttf"):
        source = check_output(["git", "show", f"{revision}:fonts/ttf/{name}"], cwd=root)
        updated = check_output(["git", "show", f"{text_revision}:fonts/ttf/{name}"], cwd=root)
        corrections = TTFont(BytesIO(updated), lazy=True)
        font = TTFont(BytesIO(source), recalcTimestamp=False)
        normalize(font)
        stream = BytesIO()
        font.save(stream)
        check_cover(source, stream.getvalue(), corrections)
        print("Passed normalization for", name)
        inputs[font["OS/2"].usWeightClass] = source, corrections
    for path in candidates:
        with TTFont(path, lazy=True) as candidate:
            weight = candidate["OS/2"].usWeightClass
            if "fvar" in candidate or weight not in inputs:
                raise ValueError(f"Expected a static Regular or Bold cover at {path}")
        source, corrections = inputs[weight]
        check_cover(source, path.read_bytes(), corrections)
        print("Passed Latin comparison for", path)


if __name__ == "__main__":
    main()
