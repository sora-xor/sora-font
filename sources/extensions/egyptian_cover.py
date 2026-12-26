"""Prepare the static Sora 2.000 cover masters for Egyptian layout."""

from io import BytesIO
from pathlib import Path
from subprocess import check_output

from fontTools import subset
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.ttLib.tables.otTables import FeatureParamsStylisticSet
from fontTools.ttLib.tables.ttProgram import Program


def _restore_text_forms(font):
    """Use Sora 2.100's single capital eszett and joined text asterisk."""
    # Sora 2.000 drew U+1E9E as two S's. Pin the two corrected drawings
    # independently of any other families currently being built in fonts/.
    revision = "c00c43e1cc5fa4a69c316f58daf2867e97f1fa5a"
    style = {400: "Regular", 700: "Bold"}[font["OS/2"].usWeightClass]
    source = check_output(["git", "show", f"{revision}:fonts/ttf/Sora-{style}.ttf"],
                          cwd=Path(__file__).resolve().parents[2])
    with TTFont(BytesIO(source)) as donor:
        for name in ("asterisk", "uni1E9E"):
            glyph = donor["glyf"][name]
            glyph.removeHinting()
            font["glyf"][name] = glyph
            font["hmtx"][name] = donor["hmtx"][name]


def _alternates(font):
    """Keep the original split asterisk and apply the capital turned comma."""
    table = font["GSUB"].table
    for record in table.FeatureList.FeatureRecord:
        if record.FeatureTag == "ss01":
            params = FeatureParamsStylisticSet()
            params.Version = 0
            params.UINameID = font["name"].addName(
                "Alternate letters, seven and asterisk", platforms=((3, 1, 0x409),))
            record.Feature.FeatureParams = params
        if record.FeatureTag in ("aalt", "salt", "ss01"):
            for index in record.Feature.LookupListIndex:
                lookup = table.LookupList.Lookup[index]
                if lookup.LookupType == 1:
                    lookup.SubTable[0].mapping["asterisk"] = "asterisk.salt"

    # Complete the existing ccmp rules for marks after capitals and in
    # stacks. The i/j dot-removal rules already include U+0312.
    for lookup in table.LookupList.Lookup:
        for sub in lookup.SubTable:
            if lookup.LookupType == 1 and "uni0302" in sub.mapping:
                sub.mapping["uni0312"] = "uni0312.case"
            if lookup.LookupType == 6 and sub.Format == 3:
                for coverage in sub.InputCoverage + sub.BacktrackCoverage + sub.LookAheadCoverage:
                    for suffix in ("", ".case"):
                        if ("uni0302" + suffix in coverage.glyphs
                                and "uni0312" + suffix not in coverage.glyphs):
                            coverage.glyphs.append("uni0312" + suffix)
                            coverage.glyphs.sort(key=font.getGlyphID)


def enable_dropout_control(font):
    """Use the same small-size scan conversion settings as Sora Variable."""
    font["prep"] = newTable("prep")
    font["prep"].program = Program()
    font["prep"].program.fromAssembly(["PUSHW[ ] 511", "SCANCTRL[ ]", "PUSHB[ ] 4", "SCANTYPE[ ]"])
    font["maxp"].maxStackElements = max(1, font["maxp"].maxStackElements)


def normalize(font):
    """Remove cover hints and flatten reflected and nested Latin components.

    Run on the static masters before adding the Egyptian composites. Retaining
    the original glyph order keeps all existing kerning and substitutions valid.
    """
    if "fvar" in font:
        raise ValueError("Expected a static Sora cover master")
    # Discretionary breaks belong to the layout engine. Remove the soft
    # hyphen from cmap and both sides of GPOS kerning before reusing its slot.
    order = font.getGlyphOrder().copy()
    options = subset.Options(hinting=False, glyph_names=True, notdef_outline=True,
                             retain_gids=True, layout_features=["*"])
    subsetter = subset.Subsetter(options)
    subsetter.populate(glyphs=set(order) - {"uni00AD"})
    subsetter.subset(font)
    # Drop the autohinter credit from the version as we discard its bytecode.
    for record in font["name"].names:
        if record.nameID == 5:
            record.string = f"Version {font['head'].fontRevision:.3f}"
    font["head"].flags &= ~0xC  # no point-size programs or forced integer ppem
    glyf, hmtx = font["glyf"], font["hmtx"]
    del glyf["uni00AD"], hmtx["uni00AD"]
    glyf["asterisk.salt"] = glyf["asterisk"]
    hmtx["asterisk.salt"] = hmtx["asterisk"]
    order[order.index("uni00AD")] = "asterisk.salt"
    font.setGlyphOrder(order)
    _restore_text_forms(font)
    _alternates(font)
    removeOverlaps(font, ["Eth", "Dcroat", "dcroat", "hbar", "tbar",
                          "aogonek", "eogonek", "Uogonek", "uogonek"])

    # Keep the operator outlines intact, sharing the advance of the plus.
    width = hmtx["plus"][0]
    for name in ("equal", "lessequal", "logicalnot", "plusminus"):
        glyph = glyf[name]
        shift = round((width - glyph.xMin - glyph.xMax) / 2)
        glyph.coordinates.translate((shift, 0))
        glyph.recalcBounds(glyf)
        hmtx[name] = width, glyph.xMin

    # Collect the affected components before rewriting any of their children.
    redraw = [name for name in font.getGlyphOrder()
              if glyf[name].isComposite() and any(
                  hasattr(part, "transform") or glyf[part.glyphName].isComposite()
                  for part in glyf[name].components)]
    glyphs = font.getGlyphSet()
    for name in redraw:
        outline = DecomposingRecordingPen(glyphs, reverseFlipped=True)
        glyphs[name].draw(outline)
        pen = TTGlyphPen(glyf)
        outline.replay(pen)
        glyph = pen.glyph()
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
    font["maxp"].recalc(font)
    enable_dropout_control(font)
