"""Additional FontBakery checks for Sora's full desktop release.

Run alongside the unmodified Universal profile. The stored baseline comes from
the 4,349-character release, never from the fonts being tested.
"""

import json
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontbakery.prelude import FAIL, PASS, WARN, Message, check

PROFILE = {
    "name": "Sora multilingual desktop",
    "check_definitions": [__file__],
    "sections": {
        "Sora release regressions": [
            "sora/desktop_growth",
            "sora/multilingual_coverage",
            "sora/ink_topology",
        ],
    },
}
BASELINE = json.loads(Path(__file__).with_name("sora-desktop-baseline.json").read_text(encoding="utf-8"))


def required_characters(lines):
    result = set()
    for token in " ".join(lines).split():
        first, _, last = token.partition("-")
        result.update(range(int(first, 16), int(last or first, 16) + 1))
    return result


REQUIRED = required_characters(BASELINE["ranges"])

# Filled regions and counters after combining overlapping strokes. A contour
# count alone cannot tell a closed eye from a detached piece of ink.
TOPOLOGY = {
    0x0903: (3, 0),  # headline and two dots
    0x0916: (1, 1),
    0x091B: (1, 0),
    0x0959: (2, 1),
    0x0967: (1, 1),
    0x097F: (1, 1),
    0x0E10: (2, 0),  # independent descender
    0x0E4F: (2, 1),  # ring with solid centre
    0x0E55: (1, 1),
}


@check(id="sora/desktop_growth")
def desktop_growth(font):
    """Detect a size increase above 1% for each exact desktop style and format."""
    path = Path(font.file)
    previous = BASELINE["bytes"].get(path.name)
    if previous is None:
        yield FAIL, Message("unknown-file", f"No release baseline for {path.name}")
        return
    actual = path.stat().st_size
    detail = f"{path.name} uses {actual:,} bytes against {previous:,} bytes in {BASELINE['release']}."
    if actual * 100 > previous * 101:
        yield WARN, Message("desktop-growth", detail)
    else:
        yield PASS, detail


@check(id="sora/multilingual_coverage")
def multilingual_coverage(ttFont):
    """Keep the entire multilingual repertoire, including supplementary-plane characters."""
    missing = REQUIRED.difference(ttFont.getBestCmap() or {})
    if missing:
        sample = ", ".join(f"U+{cp:04X}" for cp in sorted(missing)[:12])
        yield FAIL, Message("lost-coverage", f"Missing character count {len(missing)}. Affected code points include {sample}.")
    else:
        yield PASS, f"All {len(REQUIRED):,} required characters are present."


def ink_topology(face, cp):
    gid = face.get_nominal_glyph(cp)
    if not gid:
        return None
    path = pathops.Path()
    face.draw_glyph_with_pen(gid, path.getPen())
    # Normalize contour direction across CFF, TrueType and variable outlines.
    path.simplify(clockwise=False)
    parts = list(path.contours)
    if not parts or any(not p.area for p in parts):
        return None
    holes = sum(p.clockwise for p in parts)
    return len(parts) - holes, holes


@check(id="sora/ink_topology")
def check_ink_topology(font, ttFont):
    """Check the nine distinctive Devanagari and Thai forms throughout the weight axis."""
    face = hb.Font(hb.Face(Path(font.file).read_bytes()))
    weights = range(100, 801) if "fvar" in ttFont else [ttFont["OS/2"].usWeightClass]
    for weight in weights:
        if "fvar" in ttFont:
            face.set_variations({"wght": weight})
        for cp, expected in TOPOLOGY.items():
            actual = ink_topology(face, cp)
            if actual != expected:
                yield FAIL, Message(
                    "ink-topology",
                    f"U+{cp:04X} at weight {weight} expected {expected[0]} filled regions and {expected[1]} counters, got {actual}.",
                )
                return
    yield PASS, f"Verified {len(TOPOLOGY) * len(weights):,} glyph outlines."
