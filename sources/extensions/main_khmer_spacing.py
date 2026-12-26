"""Keep Khmer RO subscripts and upper signs clear at text boundaries."""

from .multilingual_spacing import _context


def _before_marks(font, index):
    """Reserve the end bearing before Core Text attaches the lower UA sign."""
    from fontTools import subset  # Registers subset_lookups on GPOS.

    if index == 0:
        return False
    # Retain every lookup and its dependencies. The subsetter rewrites
    # feature and contextual references to follow the reordered indices.
    gpos = font["GPOS"]
    order = list(range(gpos.table.LookupList.LookupCount))
    order.insert(0, order.pop(index))
    gpos.subset_lookups(order)
    return True


def apply(font):
    """Add Khmer dist rules once, including on inherited static instances."""
    if 0x179A not in font.getBestCmap():
        return False
    table = font["GPOS"].table
    text = None
    for index, lookup in enumerate(table.LookupList.Lookup):
        for sub in lookup.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            ahead = getattr(sub, "LookAheadCoverage", ())
            if not ahead:
                continue
            base = sub.InputCoverage[0].glyphs
            if "uni179A17B6" in base and "uni17D2179C" in ahead[-1].glyphs:
                return _before_marks(font, index)
            # Use the same text-boundary class as kmEndSpace in khmer.fea.
            if (len(ahead) == 2 and "uni179A" in base and "uni179C" in base
                    and "uni17B8.r" in ahead[0].glyphs and "space" in ahead[1].glyphs):
                text = ahead[1].glyphs

    if not text:
        raise ValueError("Missing Khmer end-spacing context")
    # The punctuation may fall in another run. Give initial RO + subscript
    # VO space on the left and final UA space on the right. Move both the
    # RO origin and pen for the second upper sign in ហឺរីរ៉ូ.
    start = len(table.LookupList.Lookup)
    _context(table, font, {"khmr"}, "dist", """
        @Text = [""" + " ".join(text) + """];
        @Ro = [uni179A uni179A17B6];
        ignore pos @Text @Ro' uni17C9.r uni17D2179C;
        ignore pos @Text @Ro' uni17D2179C;
        pos @Ro' <48 0 48 0> uni17C9.r uni17D2179C;
        pos @Ro' <48 0 48 0> uni17D2179C;
        ignore pos uni179A' uni17BD @Text;
        pos uni179A' <0 0 32 0> uni17BD;
        pos [uni17B7.r uni17B8.r uni17B9.r uni17BA.r] uni179A' <28 0 28 0> uni17C9.r;
    """)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    return _before_marks(font, start)
