"""Build the self-contained browser print helper from both Sora KR desktop fonts."""

import argparse
from base64 import b64encode
from io import BytesIO
import json
from pathlib import Path
from struct import pack, unpack_from
import zlib

from fontTools.otlLib.builder import buildLigatureSubstSubtable, buildLookup
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
import uharfbuzz as hb

from extensions.old_hangul import repertoire
from metadata import variable_name


# With 125 initials, 95 vowels, 138 endings and three tone settings, a
# complete list of syllables would exceed TrueType's 65,535 glyph IDs.
# Reserve extension lookups for the distinct blocks actually on a page.
PAGES = 24
TONES = (0x302E, 0x302F)


def word(data, offset):
    return unpack_from(">H", data, offset)[0]


def extension_offsets(data, index):
    """Locate the replaceable GSUB extension offsets after fontTools packing."""
    lookups = word(data, 8)
    lookup = lookups + word(data, lookups + 2 + 2 * index)
    assert word(data, lookup) == 7 and word(data, lookup + 4) > PAGES
    offsets = []
    for i in range(PAGES):
        ext = lookup + word(data, lookup + 6 + 2 * i)
        assert word(data, ext) == 1 and word(data, ext + 2) == 4
        offsets.append(ext)
    assert len(set(offsets)) == PAGES
    return offsets


def layout(font):
    """Extract the actual shape classes and composition rules from Sora KR."""
    cmap = font.getBestCmap()
    nominal = {glyph: chr(cp) for cp, glyph in cmap.items() if repertoire(cp)}
    gid = font.getGlyphID
    gsub = font["GSUB"].table
    lookups = gsub.LookupList.Lookup
    language = next(r.Script.DefaultLangSys for r in gsub.ScriptList.ScriptRecord if r.ScriptTag == "hang")
    records = [gsub.FeatureList.FeatureRecord[i] for i in language.FeatureIndex]
    features = {r.FeatureTag: r.Feature.LookupListIndex for r in records}
    ccmp = next(i for i in features["ccmp"] if lookups[i].LookupType == 4)
    old = lookups[ccmp].SubTable
    joins = {}
    for sub in old:
        for first, rules in sub.ligatures.items():
            for rule in rules:
                if rule.LigGlyph in nominal:
                    seq = "".join(nominal[g] for g in [first, *rule.Component])
                    joins[seq] = nominal[rule.LigGlyph]

    # The first six rules choose an initial based on the vowel and coda.
    # The final rules look back at the substituted medial glyph.
    initials, medials, finals = [], {}, []
    by_vowel = {}
    for tag in ("ljmo", "vjmo", "tjmo"):
        for index in features[tag]:
            rule, = lookups[index].SubTable
            action, = rule.SubstLookupRecord
            sub, = lookups[action.LookupListIndex].SubTable
            mapping = {nominal[g]: gid(dest) for g, dest in sub.mapping.items()}
            if tag == "ljmo":
                closed = int(len(rule.LookAheadCoverage) > 1)
                for vowel in rule.LookAheadCoverage[0].glyphs:
                    by_vowel.setdefault(nominal[vowel], [None] * 3)[closed] = len(initials)
                mapping["ᅟ"] = gid(cmap[0x115F])
                initials.append(mapping)
            elif tag == "vjmo":
                medials[int(bool(rule.LookAheadCoverage))] = mapping
            else:
                covered = {gid(g) for g in rule.BacktrackCoverage[0].glyphs}
                for vowel, code in medials[1].items():
                    if code in covered:
                        by_vowel[vowel][2] = len(finals)
                finals.append(mapping)
    assert len(by_vowel) == 95 and all(None not in r for r in by_vowel.values())

    # Empty slots use unreachable first inputs: contextual forms are made
    # only *after* ccmp. Unlisted clusters still get the ordinary fallback.
    slots = []
    for dest in list(initials[0].values())[:PAGES]:
        name = font.getGlyphName(dest)
        slots.append(buildLigatureSubstSubtable({(name, ".notdef"): name}))
    lookups[ccmp] = buildLookup(slots + old, table="GSUB", extension=True)
    return dict(joins=joins, initial=initials, medial=medials, final=finals,
                classes=by_vowel, codes={ch: gid(g) for g, ch in nominal.items()},
                tones=[gid(cmap[cp]) for cp in TONES], modern=[gid(cmap[cp]) for cp in range(0xAC00, 0xD7A4)]), ccmp


def print_masters(font, data):
    """Prepare a static TrueType template and the two sets of component deltas.

    Chromium emits Type 3 subsets for variable fonts. PDFKit sometimes infers
    line breaks between their glyphs. A static instance at the requested
    weight lets Chromium embed a single CID TrueType font instead.
    """
    axis, = font["fvar"].axes
    assert (axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue) == ("wght", 100, 400, 800)
    assert all(a == b for a, b in font["avar"].segments["wght"].items())
    glyf = font["glyf"]
    variations = font["gvar"].variations
    space = font.getBestCmap()[32]
    data["space"] = [font.getGlyphID(space), *[v.coordinates[-3][0] for v in variations[space]]]
    data["spaceWidth"] = font["hmtx"][space][0]
    masters = [bytearray(), bytearray()]
    simple = {name for name in font.getGlyphOrder() if not glyf[name].isComposite()}
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        changes = variations[name]
        if glyph.isComposite():
            # Existing syllables are untranslated references to simple outlines.
            assert not changes
            assert all((c.x, c.y) == (0, 0) and not hasattr(c, "transform")
                       and c.glyphName in simple for c in glyph.components)
            continue
        if not glyph.numberOfContours:
            assert not changes or name == space
            continue
        if ([v.axes for v in changes] != [{"wght": (-1, -1, 0)}, {"wght": (0, 1, 1)}]
                or any(None in v.coordinates or any(x != (0, 0) for x in v.coordinates[-4:])
                       for v in changes)):
            raise ValueError(f"Unsupported Sora KR variation data in {name}")

        # Fixed-width coordinates let the browser interpolate in place.
        # TrueType stores relative points, while gvar deltas are absolute.
        assert not glyph.program and all(not flag & ~0x41 for flag in glyph.flags)
        raw = bytearray(pack(">5h", glyph.numberOfContours, glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax))
        raw.extend(pack(f">{glyph.numberOfContours + 1}H", *glyph.endPtsOfContours, 0))
        raw.extend(glyph.flags)
        for dim in (0, 1):
            last = 0
            for point in glyph.coordinates:
                raw.extend(pack(">h", point[dim] - last))
                last = point[dim]
            for stream, variation in zip(masters, changes):
                for point in variation.coordinates[:-4]:
                    value = point[dim]
                    if -127 <= value <= 127:
                        stream.append(value & 255)
                    else:
                        stream.extend(pack(">bh", -128, value))
        glyf.glyphs[name] = Glyph(bytes(raw))
    for tag in ("avar", "fvar", "gvar", "MVAR", "STAT"):
        del font[tag]
    return masters


def template(path):
    """Keep the weight masters, metrics, license and Hangul layout only."""
    plan = hb.SubsetInput()
    plan.unicode_set.update(cp for cp in range(0x10000) if repertoire(cp) or cp in TONES or cp == 32
                            or 0xAC00 <= cp <= 0xD7A3)
    face = hb.subset(hb.Face(path.read_bytes()), plan)
    with TTFont(BytesIO(face.blob.data), recalcTimestamp=False, recalcBBoxes=False) as font:
        data, index = layout(font)
        for record in font["name"].names:
            if record.nameID in (1, 4, 16):
                record.string = record.toUnicode().replace("Sora KR", "Sora KR Print")
            elif record.nameID in (3, 6, 25) or record.nameID >= 256:
                record.string = record.toUnicode().replace("SoraKR", "SoraKRPrint")
        maxp = font["maxp"]
        maxp.maxComponentElements = 4
        maxp.maxComponentDepth += 1
        maxp.maxCompositePoints = max(maxp.maxCompositePoints, 4 * maxp.maxPoints)
        maxp.maxCompositeContours = max(maxp.maxCompositeContours, 4 * maxp.maxContours)
        font["OS/2"].usMaxContext = 10
        font["head"].xMax = max(1400, font["head"].xMax)
        font["hhea"].advanceWidthMax = 1250
        masters = print_masters(font, data)
        # Print-only characters for whitespace ligatures. Neither the
        # line feed nor the zero-width space has ink or advance.
        for code, key in ((10, "lf"), (0x200B, "zwsp")):
            name = f"uni{code:04X}"
            font.setGlyphOrder([*font.getGlyphOrder(), name])
            font["glyf"].glyphs[name] = Glyph()
            font["hmtx"][name] = (0, 0)
            for table in font["cmap"].tables:
                if table.isUnicode():
                    table.cmap[code] = name
            data[key] = font.getGlyphID(name)
        buf = BytesIO()
        font.save(buf, reorderTables=False)
    binary = buf.getvalue()
    with TTFont(BytesIO(binary), lazy=True) as final:
        assert final["head"].indexToLocFormat == 1
        data["extensions"] = extension_offsets(final.getTableData("GSUB"), index)
    return data, [b64encode(buf).decode("ascii") for buf in (binary, *masters)]


def helper(fonts):
    rules, regular = template(fonts / (variable_name(False, korean=True) + ".ttf"))
    italic_rules, italic = template(fonts / (variable_name(True, korean=True) + ".ttf"))
    if rules != italic_rules:
        raise ValueError("Korean styles must have identical layout and glyph order")
    code = Path(__file__).with_name("korean_print.js").read_text(encoding="utf-8")
    download = Path(__file__).with_name("korean_download.js").read_text(encoding="utf-8")
    if code.count("/* SORA_KR_DOWNLOAD */") != 1:
        raise ValueError("Missing or duplicate Korean PDF download placeholder")
    code = code.replace("/* SORA_KR_DOWNLOAD */", download)
    return code.replace("/* SORA_KR_PRINT_DATA */ []", json.dumps(
        [rules, regular, italic], ensure_ascii=False, separators=(",", ":"))).encode()


def editor(fonts, *, script=None, notice=""):
    """Embed the original fonts and HarfBuzz so PDF downloads work offline."""
    sources = Path(__file__).parent
    vendor = sources / "vendor" / "harfbuzzjs"
    html = (sources / "korean_print.html").read_bytes()
    marker = b"<!-- SORA_KR_PDF_ASSETS -->"
    if html.count(marker) != 1:
        raise ValueError("Missing or duplicate Korean PDF asset placeholder")
    if script is not None:
        html = html.replace(b'<script defer src="SoraKR-print.js"></script>',
                            b'<script>' + script + b'</script>')
        html = html.replace(b'<link rel="stylesheet" href="SoraKR.css">',
                            b'<meta name="kr-embedded" content="true">')
    assets = []

    def embed(name, binary):
        assets.append(f'<script type="application/octet-stream" id="kr-{name}">'.encode())
        assets.append(b64encode(binary))
        assets.append(b'</script>\n')

    for italic, label in ((False, "regular"), (True, "italic")):
        path = fonts / (variable_name(italic, korean=True) + ".ttf")
        embed(label, zlib.compress(path.read_bytes(), 3))
    embed("shape", (vendor / "harfbuzz.wasm").read_bytes())
    embed("subset", (vendor / "harfbuzz-subset.wasm").read_bytes())
    for label, filename in (("harfbuzzjs", "LICENSE"), ("harfbuzz", "COPYING.harfbuzz")):
        assets.append(f'<script type="text/plain" id="license-{label}">'.encode())
        assets.append((vendor / filename).read_bytes())
        assets.append(b'</script>\n')
    if notice:
        assets.append(b'<script type="text/plain" id="license">' + notice.encode() + b'</script>\n')
    before, after = html.split(marker)
    return b"".join((before, *assets, after))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=Path(__file__).resolve().parents[1] / "fonts/variable")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(helper(args.fonts))
