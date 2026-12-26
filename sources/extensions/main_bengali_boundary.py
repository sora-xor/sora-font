"""Protect Bengali vowel tails when closing punctuation belongs to another run."""

from fontTools.otlLib.builder import buildCoverage, buildLookup, buildSinglePos, buildValue
from fontTools.ttLib.tables import otTables as ot

from .multilingual_spacing import _attach


# Bases whose attached U or UU reaches beyond the headline in at least one
# master. Include the relevant conjuncts and alternate-width forms.
_BASES = frozenset("""
    b_dabeng b_jabeng babeng babeng.side bhabeng cabeng cabeng.side d_dabeng
    dabeng dabeng.side ddhabeng dhabeng gabeng gabeng.side ghabeng j_jabeng
    jabeng k_sabeng khabeng l_ghabeng l_rabeng l_sabeng labeng m_dabeng
    mabeng mabeng.side mabeng.side2 n_jabeng n_rabeng n_sabeng nabeng
    ng_gabeng nnabeng ny_jabeng p_sabeng pabeng sabeng shabeng ssabeng
    t_thabeng thabeng ttabeng tthabeng yabeng
""".split())


def _rule(bases, marks, following=None, lookup=None):
    rule = ot.ChainContextPos()
    rule.Format = 3
    rule.BacktrackCoverage = [bases]
    rule.InputCoverage = [marks]
    rule.LookAheadCoverage = [] if following is None else [following]
    rule.PosLookupRecord = []
    if lookup is not None:
        record = ot.PosLookupRecord()
        record.SequenceIndex = 0
        record.LookupListIndex = lookup
        rule.PosLookupRecord.append(record)
    rule.BacktrackGlyphCount = 1
    rule.InputGlyphCount = 1
    rule.LookAheadGlyphCount = len(rule.LookAheadCoverage)
    rule.PosCount = len(rule.PosLookupRecord)
    return rule


def apply(font):
    """Reserve an end bearing only when a low vowel ends the shaping run."""
    cmap = font.getBestCmap()
    if 0x09C1 not in cmap or "GPOS" not in font:
        return False
    table = font["GPOS"].table
    lookups = table.LookupList.Lookup
    glyphs = font.getReverseGlyphMap()
    bases = _BASES.intersection(glyphs)
    marks = {name for name in glyphs if name.startswith(("uMatrabeng", "uuMatrabeng"))}
    if not bases or not marks:
        return False

    for lookup in lookups:
        for sub in lookup.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            if (sub.LookupType == 8 and sub.Format == 3 and len(sub.InputCoverage) == 1
                    and not sub.LookAheadCoverage and len(sub.BacktrackCoverage) == 1
                    and set(sub.BacktrackCoverage[0].glyphs) == bases
                    and set(sub.InputCoverage[0].glyphs) == marks):
                return False

    # Leave the nominal advance and anchor untouched. Add the end bearing
    # after attachment. Advancing the base instead moves the vowel in Core
    # Text. If the run continues, the first rule skips the adjustment so
    # headlines stay joined and existing punctuation pairs take over.
    index = len(lookups)
    value = buildValue({"XAdvance": 100})
    adjustment = buildSinglePos({g: value for g in marks}, glyphs)
    base_cov = buildCoverage(bases, glyphs)
    mark_cov = buildCoverage(marks, glyphs)
    lookups.append(buildLookup(adjustment))
    lookups.append(buildLookup([
        _rule(base_cov, mark_cov, following=buildCoverage(glyphs, glyphs)),
        _rule(base_cov, mark_cov, lookup=index),
    ]))
    _attach(table, {"beng", "bng2"}, "dist", [index + 1])
    table.LookupList.LookupCount = len(lookups)
    return True
