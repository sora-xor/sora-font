"""Verify the packaged Sora Egyptian desktop families in native CoreText."""

import argparse
import json
import random
from io import BytesIO
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import ots
import uharfbuzz as hb
from check_egyptian_editorial import shape
from fontTools.ttLib import TTFont

# Derive the expected UTF-16 lead units independently from the tested ranges.
PROBES = {int.from_bytes(chr(cp).encode("utf-16-be")[:2], "big")
          for cp in range(0x13000, 0x143FB)}


def samples():
    """Cover the syllable split and offsets on both sides of the UTF-16 boundary."""
    for unit in ("𓂑︀𓑀𓑇", "𓑃︀𓑀𓑇", "𓂑︀𓑀𓑕", "𓀀𓑀𓑇", "𓂑︀𓑇", "𓂑︀𓑀", "𓀀"):
        row = "𓐱".join([unit] * 3)
        yield "𓐰".join([row] * 3)
    yield "𓂑︀𓑀𓑇" * 18
    yield "𓂑︀" * 30
    yield "𓂑︀" + "𓂑" * 31
    yield "𓀀𓑀𓑇𓐰𓉐 𓉐𓏤𓑕𓉐"
    for cp in (0x13000, 0x13460, 0x13800, 0x13C00, 0x143FA):
        for count in (29, 30, 31):
            yield "𓂑︀" + "𓂑" * count + chr(cp) + "𓑀𓑇"


def dense_samples(font):
    """Exercise every rotation and loss variant, mixed marks, and the boundary at each offset."""
    pairs = [chr(cp) + chr(vs) for table in font["cmap"].tables if table.format == 14
             for vs, entries in table.uvsDict.items() for cp, _ in entries]
    if len(pairs) != 146:
        raise ValueError("Missing Egyptian variation sequences")

    def grid(units):
        return "𓐰".join("𓐱".join(units[n:n + 3]) for n in (0, 3, 6))

    for i, pair in enumerate(pairs):
        yield grid([pair + "𓑀" + chr(0x13447 + i % 15)] * 9)
    rng = random.Random(13)
    for _ in range(40):
        yield grid([rng.choice(pairs) + rng.choice(["𓑀", "𓑀", "", "𓑀"]) + chr(0x13447 + rng.randrange(15))
                    for _ in range(9)])
    for offset in range(65):
        yield " " * offset + grid(["𓂑︀𓑀𓑇"] * 9)


def compare(executable, path):
    """Compare a shipping TTF to OpenType shaping without the internal probes."""
    ots.sanitize(str(path), capture_output=True, check=True)
    with TTFont(path, lazy=True, recalcTimestamp=False, recalcBBoxes=False) as font:
        family = "Sora Egyptian" if "fvar" in font else "Sora Egyptian Cover"
        if font["name"].getDebugName(1) != family:
            raise ValueError(f"Unexpected family in {path.name}")
        examples = [*samples(), *dense_samples(font)]
        cmap = font.getBestCmap()
        for unit in PROBES:
            if cmap.pop(unit, None) != cmap[0x25CC]:
                raise ValueError(f"Missing CoreText lookup {unit:04X} in {path.name}")
        reference = BytesIO()
        font.save(reference)
    ref = hb.Font(hb.Face(reference.getvalue()))
    visible, width = shape(ref, examples[0], "ltr")
    if len(visible) != 18 or width != 740:
        raise ValueError("Expected nine signs and nine damage masks in one quadrat")
    cases = [{"text": text, "rtl": rtl} for text in examples for rtl in (False, True)]
    for options in ([], ["--registered"]):
        output = check_output([executable, path, *options], input=json.dumps(cases).encode())
        verify_positions(path, ref, cases, json.loads(output))
    print(f"Passed {path.name} ({2 * len(cases)} native CoreText lines, private and registered)")


def verify_positions(path, ref, cases, results):
    """Match every visible CoreText glyph against the OpenType reference."""
    for case, result in zip(cases, results, strict=True):
        direction = "rtl" if case["rtl"] else "ltr"
        expected, advance = shape(ref, case["text"], direction)
        # CoreText redistributes advances and can put a mark before its base.
        # Match each occurrence at its absolute origin with a rounding tolerance.
        remaining = list(expected)
        for gid, x, y in result["glyphs"]:
            box = ref.get_glyph_extents(int(gid))
            if not box or not box.height:
                continue
            found = next((p for p in remaining if p[0] == gid and
                          abs(p[1] - x) <= 1 and abs(p[2] - y) <= 1), None)
            if found is None:
                raise ValueError(f"{path.name} {case} unexpected glyph {(gid, x, y)}, expected {remaining[:3]}")
            remaining.remove(found)
        if remaining or abs(advance - result["advance"]) > 1:
            raise ValueError(f"{path.name} {case} missing {remaining}, advance {result['advance']} vs {advance}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Standard Sora-Egyptian.zip")
    parser.add_argument("--probe", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as temp, ZipFile(args.archive) as archive:
        probe = args.probe
        if probe is None:
            probe = Path(temp) / "coretext"
            check_output(["swiftc", Path(__file__).with_suffix(".swift"), "-o", probe])
        for name in ("Static/SoraEgyptianCover-Regular.ttf", "Static/SoraEgyptianCover-Bold.ttf",
                     "Variable/SoraEgyptian[wght].ttf", "Variable/SoraEgyptian-Italic[wght].ttf"):
            path = Path(temp) / Path(name).name
            path.write_bytes(archive.read("Sora Egyptian/" + name))
            compare(probe, path)


if __name__ == "__main__":
    main()
