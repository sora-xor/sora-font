"""Contextual half-em spacing of adjacent full-width punctuation in Sora TC."""

from fontTools.otlLib.builder import (
    ChainContextPosBuilder, ChainContextualRule, SinglePosBuilder, buildValue,
)
from fontTools.varLib.featureVars import buildFeatureRecord, sortFeatureList

OPEN = "「『（【〔《〈〖〘〚［｛｟〝“‘"
CLOSE = "」』）】〕》〉〗〙〛］｝｠〞〟”’"
# CSS Text 4 §8.6.2–3 classifies centered Taiwan dots and colons as middle
# punctuation. They keep a whole cell, as does the ideographic space.
MIDDLE = "、。，．：；·‧・　"


def substitutions(font, tag):
    """Resolve full-width quotes and rotated brackets before GPOS runs."""
    table = font["GSUB"].table
    return {a: b for feature in table.FeatureList.FeatureRecord if feature.FeatureTag == tag
            for i in feature.Feature.LookupListIndex for sub in table.LookupList.Lookup[i].SubTable
            for a, b in getattr(getattr(sub, "ExtSubTable", sub), "mapping", {}).items()}


def add(font):
    """Append chws and vchw to an assembled, 1000-unit main TC face."""
    cmap = font.getBestCmap()
    wide = substitutions(font, "fwid")
    rotated = substitutions(font, "vert")
    table = font["GPOS"].table
    features = table.FeatureList.FeatureRecord
    lookups = table.LookupList.Lookup
    languages = []
    for record in table.ScriptList.ScriptRecord:
        script = record.Script
        if script.DefaultLangSys:
            languages.append(script.DefaultLangSys)
        languages.extend(item.LangSys for item in script.LangSysRecord)
    if font["head"].unitsPerEm != 1000 or any(f.FeatureTag in ("chws", "vchw") for f in features):
        raise ValueError("Expected a 1000-unit Sora TC face without contextual punctuation spacing")

    def group(chars, vertical):
        names = {wide.get(cmap[ord(c)], cmap[ord(c)]) for c in chars}
        if vertical:
            names = {rotated.get(name, name) for name in names}
        return names

    for tag in ("chws", "vchw"):
        vertical = tag == "vchw"
        opening, closing, middle = (group(chars, vertical) for chars in (OPEN, CLOSE, MIDDLE))
        # Adjust the bracket itself, not a preceding centered dot. A one-glyph
        # input with context lets each adjacent boundary in a cluster match.
        trim = SinglePosBuilder(font, None)
        for name in sorted(opening | closing):
            value = {"YAdvance": -500} if vertical else {"XAdvance": -500}
            if name in opening:
                value.update({"YPlacement": 500} if vertical else {"XPlacement": -500})
            trim.add_pos(None, name, buildValue(value))
        trim.lookup_index = len(lookups)
        lookups.append(trim.build())

        context = ChainContextPosBuilder(font, None)
        context.rules = [
            ChainContextualRule([sorted(opening | closing | middle)], [sorted(opening)], [], [[trim]]),
            ChainContextualRule([], [sorted(closing)], [sorted(closing | middle)], [[trim]]),
        ]
        index = len(features)
        features.append(buildFeatureRecord(tag, [len(lookups)]))
        lookups.append(context.build())
        for lang in languages:
            lang.FeatureIndex.append(index)
            lang.FeatureCount = len(lang.FeatureIndex)
    table.LookupList.LookupCount = len(lookups)
    table.FeatureList.FeatureCount = len(features)
    sortFeatureList(table)
    for lang in languages:
        lang.FeatureIndex.sort()


def check(font):
    """Check actual HarfBuzz output at the caller's current weight."""
    import uharfbuzz as hb

    def run(text, language, vertical, active):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.language = language
        buf.direction = "ttb" if vertical else "ltr"
        buf.script = "Latn" if language == "en" else "Hani"
        hb.shape(font, buf, {"vchw" if vertical else "chws": active})
        return [(g.codepoint, p.x_offset, p.y_offset, p.x_advance, p.y_advance)
                for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)]

    english = "“‘Sora’” (123.45)"
    if run(english, "en", False, True) != run(english, "en", False, False):
        raise ValueError("Contextual spacing changed proportional Latin punctuation")
    for vertical in (False, True):
        for language in ("zh-TW", "zh-HK", "zh-MO"):
            for text, condensed in (
                ("臺灣「你好。」", ()), ("、、。，：；！？", ()), ("（漢）", ()),
                ("「『臺灣』」", (1, 4)), ("）（", (1,)), ("　「漢」　", (1, 3)),
                ("」。「", (0, 2)), ("漢“‘天’”", (2, 4)), ("】〕》「『（", (0, 1, 3, 4, 5)),
                *((f"）{c}（", (0, 2)) for c in MIDDLE),
            ):
                normal = run(text, language, vertical, False)
                compact = run(text, language, vertical, True)
                if len(normal) != len(text) or len(compact) != len(text):
                    raise ValueError(f"Unexpected punctuation count in {text!r}")
                for i, (gid, x, y, dx, dy) in enumerate(normal):
                    if not gid or (dx, dy) != ((0, -1000) if vertical else (1000, 0)):
                        raise ValueError(f"Expected a full cell for {text[i]!r}")
                    if i in condensed:
                        if vertical:
                            dy += 500
                            if text[i] in OPEN:
                                y += 500
                        else:
                            dx -= 500
                            if text[i] in OPEN:
                                x -= 500
                    if compact[i] != (gid, x, y, dx, dy):
                        tag = "vchw" if vertical else "chws"
                        raise ValueError(f"Incorrect {tag} for {text!r} at {i} ({language}): {compact[i]}")
