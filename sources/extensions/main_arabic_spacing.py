"""Keep opening punctuation clear of vowel marks in the main Sora family."""

from .multilingual_spacing import _context


# In an RTL run the opening parenthesis has already been mirrored to
# parenright. Move its origin and advance together so the preceding text,
# cursive joins and mark-to-base offsets remain intact. The wider shadda
# and dammatan need more room than the ordinary short vowel signs.
_RULES = """
    @High = [uni0626.init uni062A.init uni062B.init uni0646.init
             uni067B.init.ur uni067C.init.ur uni06C1.init.ur];
    @Low = [uni0628.init uni0631 uni0649.init];
    @UrduTeeth = [uni0628.init.ur uni064A.init.ur uni067E.init.ur
                  uni06BA.init.ur uni06CC.init.ur];

    pos parenright' <58 0 58 0> @High [uni064C uni0651];
    pos parenright' <24 0 24 0> @High [uni064B uni064D uni064E uni064F uni0650];
    pos parenright' <32 0 32 0> @UrduTeeth [uni064C uni0651];
    pos parenright' <24 0 24 0> [uni0644.init uni0649.init] uni064D;
    pos parenright' <24 0 24 0> uni0632 uni064C;
    pos parenright' <16 0 16 0> uni06C2.init.ur
        [uni064B uni064C uni064D uni064E uni064F uni0650 uni0651 uni0652];
    pos [bracketright braceright]' <32 0 32 0> [@High @Low] [uni064C uni0651];
    pos [quoteleft quotedblleft]' <28 0 28 0> @Low [uni064C uni0651];
"""


def apply(font):
    """Add the contextual correction once, including on a static rebuild."""
    table = font["GPOS"].table
    # Static TrueType instances can inherit the contextual lookup from
    # the variable font. Also recognise a lookup wrapped in ExtensionPos.
    for lookup in table.LookupList.Lookup:
        for sub in lookup.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            ahead = getattr(sub, "LookAheadCoverage", ())
            if (len(ahead) == 2 and "uni0646.init" in ahead[0].glyphs
                    and "uni064F" in ahead[1].glyphs
                    and "parenright" in sub.InputCoverage[0].glyphs):
                return False
    _context(table, font, {"arab"}, "kern", _RULES)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    return True
