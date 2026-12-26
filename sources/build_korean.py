"""Build Sora KR with modern and historical Hangul and Korean Hanja."""

from hashlib import sha256
from io import BytesIO
from math import radians, tan
from pathlib import Path
from urllib.request import urlopen

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation

from extensions import hanja, korean_symbols, old_hangul
from extensions.hangul import BRACKETS, FINALS, INITIALS, VOWELS, Drawing, bowl_model, positions


ROOT = Path(__file__).resolve().parent.parent
# Sora KR has its own patch number so font managers can distinguish the
# production build from the 2.100 modern-only and historical previews.
KR_VERSION = "2.102"
REVISION = "f8d157532fbfaeda587e826d4cd5b21a49186f7c"
SOURCE = "NotoSansCJKkr-VF.ttf"
URL = f"https://raw.githubusercontent.com/notofonts/noto-cjk/{REVISION}/Sans/Variable/TTF/{SOURCE}"
DIGEST = "7715af52f5fe77153ce5678546258993982d2da61abea8d25fb89eb5aaec5ca6"


def korean_source():
    path = ROOT / ".build" / "kr" / SOURCE
    if path.exists():
        data = path.read_bytes()
    else:
        print(f"Fetching {SOURCE} from notofonts/noto-cjk", flush=True)
        with urlopen(URL, timeout=120) as response:
            data = response.read()
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError(f"Expected Noto Sans CJK KR 2.004, check {path} and {URL}")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return path


def name_family(font, source):
    names = font["name"]
    font["head"].fontRevision = float(KR_VERSION)
    for record in names.names:
        if record.nameID in (1, 4, 16):
            record.string = record.toUnicode().replace("Sora", "Sora KR")
        elif record.nameID in (6, 25) or record.nameID >= 256:
            record.string = record.toUnicode().replace("Sora", "SoraKR")
    for key, value in {
        0: names.getDebugName(0) + "\n" + source["name"].getDebugName(0),
        3: f"{KR_VERSION};{font['OS/2'].achVendID};{names.getDebugName(6)}",
        5: "Version " + KR_VERSION,
        9: names.getDebugName(9) + ", Adobe (Hanja, historical jamo and symbols from Noto Sans CJK KR)",
        10: "Sora KR includes original modern Hangul, historical Hangul and Korean Hanja "
            "with forms adapted from Noto Sans CJK KR.",
    }.items():
        names.setName(value, key, 3, 1, 0x409)
    font["meta"].data = {"dlng": "Kore, Latn, Cyrl", "slng": "Hang, Kore, Hani, Latn, Cyrl"}


def extend(font, italic, source_path):
    with TTFont(BytesIO(source_path.read_bytes()), lazy=True) as source:
        build(font, italic, source)


def build(font, italic, source):
    """Share variable positional forms across all 19 × 21 × 28 blocks."""
    if font["head"].unitsPerEm != 1000:
        raise ValueError("Sora KR requires 1000 units per em")
    name_family(font, source)
    skew = tan(radians(9)) if italic else 0
    bowls = {w: bowl_model(font.getGlyphSet(location={"wght": w}), skew) for w in (100, 400, 800)}
    cmap = font.getBestCmap().copy()
    glyf, hmtx = font["glyf"], font["hmtx"]
    gvar = font["gvar"].variations
    # The original variable advances live in gvar's phantom points. Avoid
    # applying the last HVAR advance to appended fixed-width syllables.
    if "HVAR" in font:
        del font["HVAR"]

    def add(name, glyph, variations, width=1000):
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        hmtx[name] = width, glyph.xMin
        gvar[name] = variations
        return name

    parts = {}

    def component(draw, *args):
        key = (draw, *args)
        if key in parts:
            return parts[key]
        masters = []
        for weight, bowl in bowls.items():
            pen = Drawing(weight, bowl)
            draw(pen, *args)
            masters.append(pen.glyph(skew))
        thin, regular, heavy = masters
        variations = []
        for peak, other in ((-1, thin), (1, heavy)):
            if other.endPtsOfContours != regular.endPtsOfContours or other.flags != regular.flags:
                raise ValueError(f"Incompatible Hangul drawings for {args}")
            delta = other.coordinates - regular.coordinates
            region = {"wght": (min(0, peak), peak, max(0, peak))}
            variations.append(TupleVariation(region, list(delta) + [(0, 0)] * 4))
        width = 500 if draw == Drawing.bracket else 1000
        name = add(f"kr.{len(parts)}", regular, variations, width)
        parts[key] = name
        return name

    # Conjoining jamo and their compatibility equivalents share isolated
    # drawings. Modern NFD runs compose to the same blocks as NFC in shapers.
    for start, letters in ((0x1100, INITIALS), (0x1161, VOWELS), (0x11A8, FINALS)):
        for cp, letter in enumerate(letters, start):
            cmap[cp] = cmap[ord(letter)] = component(Drawing.standalone, letter)

    for ch in BRACKETS:
        cmap[ord(ch)] = component(Drawing.bracket, ch)
    for cp in (0x3000, 0x3164):
        cmap[cp] = add(f"kr.space{cp:04X}", TTGlyphPen(None).glyph(), [])

    for lead, initial in enumerate(INITIALS):
        for middle, vowel in enumerate(VOWELS):
            layout, center = positions(vowel)
            for tail, final in enumerate(" " + FINALS):
                cp = 0xAC00 + (lead * 21 + middle) * 28 + tail
                pen = TTGlyphPen(glyf)
                names = [component(Drawing.initial, initial, layout, bool(tail)),
                         component(Drawing.medial, vowel, bool(tail))]
                if tail:
                    names.append(component(Drawing.final, final, center))
                for name in names:
                    pen.addComponent(name, (1, 0, 0, 1, 0, 0))
                cmap[cp] = add(f"uni{cp:04X}", pen.glyph(), [])

    variants = hanja.extend(source, cmap, add, skew)
    old_hangul.extend(font, source, cmap, add, skew, bowls)
    korean_symbols.extend(font, source, cmap, add, skew)
    hanja.separate_aliases(font, cmap)
    # Preserve names for print workflows that recover text from PostScript.
    post = font["post"]
    post.formatType = 2.0
    post.extraNames = []
    post.mapping = {}
    for cp, glyph in sorted(cmap.items()):
        if glyph.startswith("kr."):
            post.mapping[glyph] = f"uni{cp:04X}" if cp <= 0xFFFF else f"u{cp:X}"
    FontBuilder(font=font).setupCharacterMap(cmap, variants)
    old_hangul.print_layout(font)
    os2 = font["OS/2"]
    os2.recalcUnicodeRanges(font)
    os2.recalcCodePageRanges(font)
    os2.recalcAvgCharWidth(font)
    os2.usLastCharIndex = 0xFFFF
