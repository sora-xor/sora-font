"""Shared layout and release constants for Sora KR checks and native print tools."""

import uharfbuzz as hb


# Sora KR has its own patch number so font managers can distinguish the
# production build from the 2.100 modern-only and historical previews.
KR_VERSION = "2.104"


def block(first, last):
    return "".join(map(chr, range(first, last + 1)))


SYLLABLES = block(0xAC00, 0xD7A3)
LEADING = block(0x1100, 0x115F) + block(0xA960, 0xA97C)
VOWELS = block(0x1160, 0x11A7) + block(0xD7B0, 0xD7C6)
TRAILING = block(0x11A8, 0x11FF) + block(0xD7CB, 0xD7FB)
JAMO = LEADING + VOWELS + TRAILING + block(0x3131, 0x318E)
FILLERS = "\u115f\u1160\u3164"
TONES = "\u302e\u302f"


def layout(font, text, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = "ko"
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    return zip(buf.glyph_infos, buf.glyph_positions, strict=True)


def shape(font, text, **features):
    return [(i.codepoint, p.x_advance) for i, p in layout(font, text, **features)]


def cluster_rules(ttf):
    """Read the supported spellings from the Hangul composition feature."""
    cmap = ttf.getBestCmap()
    jamo = {cmap[ord(ch)]: ch for ch in LEADING + VOWELS + TRAILING}
    table = ttf["GSUB"].table
    lang = next(r.Script.DefaultLangSys for r in table.ScriptList.ScriptRecord if r.ScriptTag == "hang")
    features = [table.FeatureList.FeatureRecord[i] for i in lang.FeatureIndex]
    composition = next(r.Feature for r in features if r.FeatureTag == "ccmp")
    rules = {}
    for index in composition.LookupListIndex:
        for sub in table.LookupList.Lookup[index].SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            for first, items in getattr(sub, "ligatures", {}).items():
                for item in items:
                    if item.LigGlyph in jamo:
                        letters = "".join(jamo[g] for g in [first, *item.Component])
                        rules[letters] = jamo[item.LigGlyph]
    if (len(rules) != 121 or rules.get("ᆫᆫ") != "ᇿ" or rules.get("ᄀᄃ") != "ᅚ"
            or rules.get("ᅩᅣ") != "ᆦ"):
        raise ValueError("Missing Old Hangul cluster rules")
    return rules
