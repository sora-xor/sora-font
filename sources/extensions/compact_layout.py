"""Share identical layout subtables in the largest static Sora files."""

import json
from io import BytesIO
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable

from extensions.dzongkha_packing import positioning_graph
from extensions.variable_packing import pack_reverse
from extensions.substitution_packing import compact_substitutions


BASELINE = json.loads((Path(__file__).resolve().parents[1] / "sora-desktop-baseline.json")
                      .read_text(encoding="utf-8"))["bytes"]


def repack(source, target):
    """Pack a completed static export only if it exceeds the 1% growth budget.

    Either path may be a staging file. Reopen the result and check the complete
    layout graphs and all untouched tables before replacing the target.
    """
    source, target = Path(source), Path(target)
    baseline = BASELINE.get(target.name) or BASELINE.get(source.name)
    if baseline is None:
        raise ValueError(f"Missing Sora desktop baseline for {source.name} and {target.name}")
    original = source.read_bytes()
    if len(original) * 100 <= baseline * 101:
        if source != target:
            target.write_bytes(original)
        return

    graphs = {}
    with TTFont(BytesIO(original), lazy=True) as before:
        # A second lazy reader keeps CFF, glyph instructions and all other
        # tables in their original binary form, including packed name data.
        with TTFont(BytesIO(original), lazy=True, recalcTimestamp=False, recalcBBoxes=False) as font:
            for tag in ("GPOS", "GSUB"):
                if tag == "GSUB":
                    graph, packed = compact_substitutions(before)
                else:
                    graph = positioning_graph(before, tag)
                    packed = pack_reverse(*graph)
                if len(packed) < before.reader.tables[tag].length:
                    graphs[tag] = graph
                    font[tag] = DefaultTable(tag)
                    font[tag].data = packed
            stream = BytesIO()
            font.save(stream)
        result = stream.getvalue()
        if len(result) >= len(original):
            if source != target:
                target.write_bytes(original)
            return

        with TTFont(BytesIO(result), lazy=True, checkChecksums=2) as after:
            if set(before.reader.keys()) != set(after.reader.keys()):
                raise ValueError(f"{source.name}: packing changed the table set")
            for tag, graph in graphs.items():
                if positioning_graph(after, tag) != graph:
                    raise ValueError(f"{source.name}: packing changed the {tag} layout graph")
            for tag in set(before.reader.keys()) - graphs.keys():
                a, b = before.reader[tag], after.reader[tag]
                if tag == "head":  # checkSumAdjustment is specific to the saved file.
                    a, b = a[:8] + a[12:], b[:8] + b[12:]
                if a != b:
                    raise ValueError(f"{source.name}: packing changed {tag}")
    target.write_bytes(result)
