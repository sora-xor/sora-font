#!/usr/bin/env python3
# Copyright 2020 Google Sans Authors

# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at

#     http://www.apache.org/licenses/LICENSE-2.0

# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Naming, style linking and STAT for the full family."""

from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.otTables import FeatureParamsStylisticSet
from fontTools.ttLib.tables.ttProgram import Program

WEIGHTS = dict(zip(range(100, 801, 100),
                   ("Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold")))
VERSION = "2.100"
# The Latin and Cyrillic edition submitted to Google Fonts.
CORE_VERSION = "2.101"
MULTILINGUAL_VERSION = "2.104"
EXPANDED_VERSION = "2.202"
EXPANDED_VERSIONS = ("2.200", "2.201", EXPANDED_VERSION)
MULTILINGUAL_VERSIONS = (VERSION, "2.102", MULTILINGUAL_VERSION, *EXPANDED_VERSIONS)
URDU_VERSION = "2.104"
# Space for the joined run, including stacked damma and low kasratan, plus
# a little clearance for integer pixel rounding at small text sizes.
URDU_ASCENT, URDU_DESCENT = 1820, 680
# Inherited from the original Sora release. Set this once the distributor
# confirms its registered Microsoft vendor ID, preserving capitalization.
VENDOR_ID = "NONE"


def rename_companion(names, family):
    """Rename Sora while preserving the original version and vendor in name ID 3."""
    postscript = family.replace(" ", "")
    for record in names.names:
        if record.nameID in (1, 4, 16):
            record.string = record.toUnicode().replace("Sora", family)
        elif record.nameID == 3:
            prefix, separator, ps = record.toUnicode().rpartition(";")
            record.string = prefix + separator + ps.replace("Sora", postscript)
        elif record.nameID in (6, 25) or record.nameID >= 256:
            record.string = record.toUnicode().replace("Sora", postscript)


def style(weight, italic):
    if not italic:
        return WEIGHTS[weight]
    return "Italic" if weight == 400 else WEIGHTS[weight] + " Italic"


def static_name(weight, italic, family_name="Sora"):
    return family_name.replace(" ", "") + "-" + style(weight, italic).replace(" ", "")


def variable_name(italic, japanese=False, korean=False, simplified_chinese=False, traditional_chinese=False,
                  egyptian=False):
    family = ("SoraEgyptian" if egyptian else "SoraTC" if traditional_chinese else
              "SoraSC" if simplified_chinese else "SoraKR" if korean else "SoraJP" if japanese else "Sora")
    return family + ("-Italic[wght]" if italic else "[wght]")


def add_stat(font, italic, weight=None):
    weights = [dict(value=value, name=name) for value, name in WEIGHTS.items()]
    weights[3].update(flags=2, linkedValue=700)
    if weight is not None:
        # Static faces expose exactly one value per axis to Windows.
        weights = [entry for entry in weights if entry["value"] == weight]
    slant = dict(value=1, name="Italic") if italic else dict(value=0, name="Roman", flags=2, linkedValue=1)
    axes = [
        dict(tag="wght", name="Weight", values=weights),
        dict(tag="ital", name="Italic", values=[slant]),
    ]
    if "fvar" in font and any(a.axisTag == "opsz" for a in font["fvar"].axes):
        axes.insert(1, dict(tag="opsz", name="Optical Size", values=[
            dict(value=3, name="Tiny"), dict(value=5, name="Mini"), dict(value=7, name="Micro"),
            dict(value=10, name="Small Text"), dict(value=14, name="Text", flags=2)]))
    buildStatTable(font, axes, elidedFallbackName="Regular", macNames=False)


def is_multilingual(codes):
    """Identify the full edition without changing core or companion versions."""
    return {0x12000, 0x1000, 0x1780}.issubset(codes)


def is_core(codes):
    """Only the Latin and Cyrillic core edition has the macron below."""
    return 0x0331 in codes and not is_multilingual(codes)


def multilingual_version(font):
    """Read one supported revision before checking the whole input family against it."""
    revision = f"{font['head'].fontRevision:.3f}"
    if revision not in MULTILINGUAL_VERSIONS:
        raise ValueError(f"Unsupported Sora Multilingual revision {revision}")
    return revision


def finish(font, weight, italic, family_name="Sora", *, mongolian_text=False):
    version = URDU_VERSION if family_name == "Sora Urdu" else VERSION
    multilingual = family_name == "Sora" and is_multilingual(font.getBestCmap())
    if multilingual:
        version = MULTILINGUAL_VERSION
    elif family_name == "Sora" and is_core(font.getBestCmap()):
        version = CORE_VERSION
    variable = "fvar" in font
    names = font["name"]
    # Keep one source for legacy (RIBBI) and typographic family names.
    legacy = family_name if weight in (400, 700) else family_name + " " + WEIGHTS[weight]
    subfamily = style(700 if weight == 700 else 400, italic)
    ps = static_name(weight, italic, family_name)
    family = {
        0: "Copyright 2019 The Sora Project Authors (https://github.com/sora-xor/sora-font)\n"
           "Copyright 2022 The Noto Project Authors (https://github.com/notofonts/cuneiform)\n"
           "Copyright 2022 The Noto Project Authors (https://github.com/notofonts/old-persian)\n"
           "Copyright 2022 The Noto Project Authors (https://github.com/notofonts/ugaritic)",
        1: legacy, 2: subfamily, 3: f"{version};{VENDOR_ID};{ps}",
        4: family_name + " " + style(weight, italic), 5: "Version " + version,
        6: ps, 8: "Barnbrook Fonts", 11: "https://fonts.barnbrook.net",
        13: "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
            "This license is available with a FAQ at: https://openfontlicense.org",
        14: "https://openfontlicense.org",
    }
    if 0x12000 not in font.getBestCmap():
        # The Latin/Cyrillic distribution uses only Sora's own drawings.
        family[0] = names.getDebugName(0)
    ethiopic = 0x1200 in font.getBestCmap()
    if ethiopic and "notofonts/ethiopic" not in family[0]:
        family[0] += "\nCopyright 2022 The Noto Project Authors (https://github.com/notofonts/ethiopic)"
    bengali = 0x0995 in font.getBestCmap()
    if bengali and "notofonts/bengali" not in family[0]:
        family[0] += "\nCopyright 2022, 2025 The Noto Project Authors (https://github.com/notofonts/bengali)"
    burmese = 0x1000 in font.getBestCmap()
    if burmese and "notofonts/myanmar" not in family[0]:
        family[0] += "\nCopyright 2022 The Noto Project Authors (https://github.com/notofonts/myanmar)"
    devanagari = 0x0915 in font.getBestCmap()
    if devanagari and "notofonts/devanagari" not in family[0]:
        family[0] += "\nCopyright 2022 The Noto Project Authors (https://github.com/notofonts/devanagari)"
    khmer = 0x1780 in font.getBestCmap()
    if khmer and "notofonts/khmer" not in family[0]:
        family[0] += "\nCopyright 2022 The Noto Project Authors (https://github.com/notofonts/khmer)"
    thai = 0x0E01 in font.getBestCmap()
    if thai and "notofonts/thai" not in family[0]:
        family[0] += "\nCopyright 2022 The Noto Project Authors (https://github.com/notofonts/thai)"
    mongolian = 0x1820 in font.getBestCmap()
    if mongolian and "notofonts/mongolian" not in family[0]:
        family[0] += "\nCopyright 2022, 2023 The Noto Project Authors (https://github.com/notofonts/mongolian)"
    tibetan = 0x0F40 in font.getBestCmap()
    if tibetan and "notofonts/tibetan" not in family[0]:
        family[0] += "\nCopyright 2022 The Noto Project Authors (https://github.com/notofonts/tibetan)"
    if legacy != family_name:
        family.update({16: family_name, 17: style(weight, italic)})
    if variable:
        family[25] = family_name.replace(" ", "") + ("Italic" if italic else "")
    names.names = [r for r in names.names if r.nameID in (0, 9, 12) and r.platformID == 3]
    for key, value in family.items():
        names.setName(value, key, 3, 1, 0x409)

    if variable:
        fvar = font["fvar"]
        fvar.axes[0].axisNameID = names.addName("Weight", platforms=((3, 1, 0x409),))
        for instance in fvar.instances:
            w = int(instance.coordinates["wght"])
            instance.subfamilyNameID = names.addName(style(w, italic), platforms=((3, 1, 0x409),))
            instance.postscriptNameID = names.addName(static_name(w, italic, family_name), platforms=((3, 1, 0x409),))
        add_stat(font, italic)
    elif "STAT" in font:
        del font["STAT"]

    for record in font["GSUB"].table.FeatureList.FeatureRecord:
        if record.FeatureTag == "ss01":
            params = FeatureParamsStylisticSet()
            params.Version = 0
            params.UINameID = names.addName("Alternate letters, seven and asterisk", platforms=((3, 1, 0x409),))
            record.Feature.FeatureParams = params

    os2 = font["OS/2"]
    os2.usWeightClass = weight
    os2.achVendID = VENDOR_ID
    os2.fsType = 0
    font["meta"] = newTable("meta")
    scripts = "Latn, Cyrl" if 0x12000 not in font.getBestCmap() else "Latn, Cyrl, Xsux, Pcun, Ugar, Xpeo"
    if 0x0531 in font.getBestCmap():
        scripts += ", Armn"
    if 0x05D0 in font.getBestCmap():
        scripts += ", Hebr"
    if 0x10D0 in font.getBestCmap():
        scripts += ", Geor"
    if 0x0627 in font.getBestCmap():
        scripts += ", Arab"
    if 0x0780 in font.getBestCmap():
        scripts += ", Thaa"
    if ethiopic:
        scripts += ", Ethi"
    if bengali:
        scripts += ", Beng"
    if burmese:
        scripts += ", Mymr"
    if devanagari:
        scripts += ", Deva"
    if khmer:
        scripts += ", Khmr"
    if thai:
        scripts += ", Thai"
    if mongolian:
        scripts += ", Mong"
    if tibetan:
        scripts += ", Tibt"
    font["meta"].data = {"dlng": "Latn, Cyrl", "slng": scripts}
    if family_name == "Sora Urdu":
        font["meta"].data["dlng"] = "Arab, Latn, Cyrl"
        # U+2011 uses the existing hyphen drawing. Line breaking depends
        # on the character in the text, so no new glyph is needed.
        for table in font["cmap"].tables:
            if table.isUnicode() and 0x002D in table.cmap:
                table.cmap[0x2011] = table.cmap[0x002D]
                # PowerPoint may display fallback labels for bidi isolates.
                # Direction is determined from text before glyph selection.
                for control in range(0x2066, 0x206A):
                    table.cmap[control] = table.cmap[0x200E]
    os2.fsSelection = 0x80 | (0x20 if weight == 700 else 0 if italic else 0x40) | int(italic)
    # Stacks reach 630 units below the baseline in Myanmar and 577 in
    # Tibetan. Allow room above for upper vowels on the following line.
    line_metrics = (1060, -640, 0) if burmese or tibetan else (970, -290, 0)
    if thai and not (burmese or tibetan):
        # Allow for a second tier of tone marks and a vowel below ฎ or ฏ.
        line_metrics = (1060, -480, 0)
    if bengali:
        line_metrics = (1060, -640, 0)
    if family_name == "Sora Devanagari":
        # Balance Latin capitals with the headline and leave space for
        # the lower Vedic accents, which descend about 550 units.
        line_metrics = (1130, -570, 0)
    if tibetan and 0x12000 not in font.getBestCmap():
        # Centre Latin capitals more closely in the mixed-script edition.
        # The combining lotus seat reaches -625 on ka in ExtraBold.
        line_metrics = (1160, -640, 0)
    if tibetan and 0x12000 in font.getBestCmap():
        # The full edition also stacks marks above Arabic and Indic letters.
        # Balance the capitals while preserving the lower register for Myanmar.
        line_metrics = (1200, -640, 0)
    if family_name == "Sora Urdu":
        line_metrics = (URDU_ASCENT, -URDU_DESCENT, 0)
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = line_metrics
    os2.usWinAscent, os2.usWinDescent = 1220, 320
    if mongolian_text:
        # Allow for the lowered Ali Gali sign without changing line spacing.
        os2.usWinDescent = 530
    if thai:
        os2.usWinDescent = 480
    if bengali or khmer or burmese or tibetan:
        # Leave room for stacked consonants without shifting the baseline.
        os2.usWinDescent = 640
    if tibetan:
        # The narrow au with candrabindu exceeds 1220. A second subjoined
        # consonant with a lower vowel can extend over 900 below the line.
        os2.usWinAscent = max(os2.usWinAscent, 1280)
        os2.usWinDescent = max(os2.usWinDescent, 960)
    if 0x0679 in font.getBestCmap():
        # GPOS lifts the initial letter in Urdu. A shadda and damma above
        # it can reach 1741 units, beyond the unpositioned glyph bounds.
        os2.usWinAscent = max(os2.usWinAscent, 1760)
        os2.usWinDescent = max(os2.usWinDescent, 640)
    if 0x0695 in font.getBestCmap():
        # ExtraBold kasratan below the V of ڕ reaches -759. Only the
        # expanded compact Arabic editions need additional clipping room.
        os2.usWinDescent = max(os2.usWinDescent, 800)
    if family_name == "Sora Urdu":
        os2.usWinAscent, os2.usWinDescent = URDU_ASCENT, URDU_DESCENT
    if devanagari:
        # Reserve the upper register for combining Vedic numbers.
        os2.usWinAscent = max(os2.usWinAscent, 1440)
        os2.usWinDescent = max(os2.usWinDescent, 640)
    # The layout closure can drop unused construction glyphs after compilation.
    os2.recalcAvgCharWidth(font)
    os2.recalcUnicodeRanges(font)
    os2.recalcCodePageRanges(font)
    hhea = font["hhea"]
    hhea.ascent, hhea.descent, hhea.lineGap = line_metrics
    hhea.caretSlopeRise, hhea.caretSlopeRun = (1000, 158) if italic else (1, 0)
    font["post"].italicAngle = -9 if italic else 0
    font["head"].fontRevision = float(version)
    font["head"].macStyle = (weight == 700) | (2 if italic else 0)
    if "CFF " in font:
        cff = font["CFF "].cff
        cff.fontNames[0] = ps
        top = cff.topDictIndex[0]
        top.FullName, top.FamilyName, top.Weight = family[4], family_name, WEIGHTS[weight]
        if family_name == "Sora Urdu" or multilingual:
            top.version = version
        if bengali:
            years = "2022, 2023, 2025" if mongolian else "2022, 2025"
            top.Copyright = f"Copyright 2019 The Sora Project Authors. Copyright {years} The Noto Project Authors."
        elif mongolian:
            top.Copyright = "Copyright 2019 The Sora Project Authors. Copyright 2022, 2023 The Noto Project Authors."
        elif 0x12000 in font.getBestCmap() or devanagari or ethiopic or burmese or khmer or thai or tibetan:
            top.Copyright = "Copyright 2019 The Sora Project Authors. Copyright 2022 The Noto Project Authors."
    elif variable:
        font["gasp"] = newTable("gasp")
        font["gasp"].gaspRange = {65535: 15}
        # Smart dropout control keeps thin strokes visible at small sizes.
        font["prep"] = newTable("prep")
        font["prep"].program = Program()
        font["prep"].program.fromAssembly(["PUSHW[ ] 511", "SCANCTRL[ ]", "PUSHB[ ] 4", "SCANTYPE[ ]"])
        font["maxp"].maxStackElements = max(1, font["maxp"].maxStackElements)
        if family_name == "Sora Urdu":
            # Android 8 misinterpolates even an identity avar. The axis is
            # linear already and needs no remapping.
            if "avar" in font:
                if any(x != y for curve in font["avar"].segments.values() for x, y in curve.items()):
                    raise ValueError("Sora Urdu requires a linear weight axis")
                del font["avar"]
        else:
            font["avar"] = newTable("avar")
            font["avar"].segments = {"wght": {-1.0: -1.0, 0.0: 0.0, 1.0: 1.0}}
