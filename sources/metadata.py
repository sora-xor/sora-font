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


def style(weight, italic):
    if not italic:
        return WEIGHTS[weight]
    return "Italic" if weight == 400 else WEIGHTS[weight] + " Italic"


def static_name(weight, italic):
    return "Sora-" + style(weight, italic).replace(" ", "")


def variable_name(italic):
    return "Sora-Italic[wght]" if italic else "Sora[wght]"


def add_stat(font, italic, weight=None):
    weights = [dict(value=value, name=name) for value, name in WEIGHTS.items()]
    weights[3].update(flags=2, linkedValue=700)
    if weight is not None:
        # Static faces expose exactly one value per axis to Windows.
        weights = [entry for entry in weights if entry["value"] == weight]
    slant = dict(value=1, name="Italic") if italic else dict(value=0, name="Roman", flags=2, linkedValue=1)
    buildStatTable(font, [
        dict(tag="wght", name="Weight", values=weights),
        dict(tag="ital", name="Italic", values=[slant]),
    ], elidedFallbackName="Regular", macNames=False)


def finish(font, weight, italic):
    variable = "fvar" in font
    names = font["name"]
    # Keep one source for legacy (RIBBI) and typographic family names.
    legacy = "Sora" if weight in (400, 700) else "Sora " + WEIGHTS[weight]
    subfamily = style(700 if weight == 700 else 400, italic)
    ps = static_name(weight, italic)
    family = {
        0: "Copyright 2019 The Sora Project Authors (https://github.com/sora-xor/sora-font)\n"
           "Copyright 2022 The Noto Project Authors (https://github.com/notofonts/cuneiform)\n"
           "Copyright 2022 The Noto Project Authors (https://github.com/notofonts/old-persian)\n"
           "Copyright 2022 The Noto Project Authors (https://github.com/notofonts/ugaritic)",
        1: legacy, 2: subfamily, 3: f"{VERSION};NONE;{ps}",
        4: "Sora " + style(weight, italic), 5: "Version " + VERSION,
        6: ps, 8: "Barnbrook Fonts", 11: "https://fonts.barnbrook.net",
        13: "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
            "This license is available with a FAQ at: https://openfontlicense.org",
        14: "https://openfontlicense.org",
    }
    if legacy != "Sora":
        family.update({16: "Sora", 17: style(weight, italic)})
    if variable:
        family[25] = "SoraItalic" if italic else "Sora"
    names.names = [r for r in names.names if r.nameID in (0, 9, 12) and r.platformID == 3]
    for key, value in family.items():
        names.setName(value, key, 3, 1, 0x409)

    if variable:
        fvar = font["fvar"]
        fvar.axes[0].axisNameID = names.addName("Weight", platforms=((3, 1, 0x409),))
        for instance in fvar.instances:
            w = int(instance.coordinates["wght"])
            instance.subfamilyNameID = names.addName(style(w, italic), platforms=((3, 1, 0x409),))
            instance.postscriptNameID = names.addName(static_name(w, italic), platforms=((3, 1, 0x409),))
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
    os2.achVendID = "NONE"
    os2.fsType = 0
    font["meta"] = newTable("meta")
    scripts = "Latn, Cyrl, Xsux, Pcun, Ugar, Xpeo"
    font["meta"].data = {"dlng": "Latn, Cyrl", "slng": scripts}
    os2.fsSelection = 0x80 | (0x20 if weight == 700 else 0 if italic else 0x40) | int(italic)
    line_metrics = (970, -290, 0)
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = line_metrics
    os2.usWinAscent, os2.usWinDescent = 1220, 320
    os2.recalcUnicodeRanges(font)
    os2.recalcCodePageRanges(font)
    hhea = font["hhea"]
    hhea.ascent, hhea.descent, hhea.lineGap = line_metrics
    hhea.caretSlopeRise, hhea.caretSlopeRun = (1000, 158) if italic else (1, 0)
    font["post"].italicAngle = -9 if italic else 0
    font["head"].fontRevision = float(VERSION)
    font["head"].macStyle = (weight == 700) | (2 if italic else 0)
    if "CFF " in font:
        cff = font["CFF "].cff
        cff.fontNames[0] = ps
        top = cff.topDictIndex[0]
        top.FullName, top.FamilyName, top.Weight = family[4], "Sora", WEIGHTS[weight]
        top.Copyright = "Copyright 2019 The Sora Project Authors. Copyright 2022 The Noto Project Authors."
    elif variable:
        font["gasp"] = newTable("gasp")
        font["gasp"].gaspRange = {65535: 15}
        # Smart dropout control keeps thin strokes visible at small sizes.
        font["prep"] = newTable("prep")
        font["prep"].program = Program()
        font["prep"].program.fromAssembly(["PUSHW[ ] 511", "SCANCTRL[ ]", "PUSHB[ ] 4", "SCANTYPE[ ]"])
        font["maxp"].maxStackElements = max(1, font["maxp"].maxStackElements)
        font["avar"] = newTable("avar")
        font["avar"].segments = {"wght": {-1.0: -1.0, 0.0: 0.0, 1.0: 1.0}}
