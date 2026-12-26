"""Compare explicit-direction Egyptian layout on macOS using both hb-shape backends."""

import argparse
import json
from itertools import product
from pathlib import Path
from subprocess import check_output

import uharfbuzz as hb


def placed(path, font, shaper, direction, sample):
    """Compare absolute drawing origins, since CoreText redistributes advances."""
    data = check_output([
        "hb-shape", "--shapers=" + shaper, "--script=Egyp", "--direction=" + direction,
        "--output-format=json", "--no-glyph-names", str(path), sample,
    ])
    x = 0
    result = []
    for item in json.loads(data):
        gid = item["g"]
        box = font.get_glyph_extents(gid)
        if gid == 0:
            raise ValueError(f"Missing glyph in {shaper} {direction} {sample!r}")
        if box and box.height:
            result.append((gid, x + item["dx"], item["dy"]))
        x += item["ax"]
    return result, x


def check_engines(path):
    font = hb.Font(hb.Face(path.read_bytes()))
    # Asymmetric signs expose both reversed rows and unintended reflections.
    sample = "𓀀𓐰𓉐 𓀀𓑀𓐰𓉐 𓅓𓑀 𓀀𓐱𓉐 𓇓𓐱𓆤𓐰𓏏𓐱𓏏 𓈖𓐰𓈖𓐰𓈖 𓄂𓐲𓏏 𓂝𓐶𓎛"
    # Exercise every native row pattern. A contextual positioning lookup
    # ignored by either shaper will leave the resized signs at the same origin.
    rows = ("𓀀", "𓀀𓐱𓉐", "𓀀𓐱𓉐𓐱𓅓")
    grids = ["𓐰".join(parts) for count in range(1, 4) for parts in product(rows, repeat=count)]
    controls = [0x13432, 0x13433, 0x13434, 0x13435, 0x13439, 0x1343A, 0x1343B]
    insertions = ["𓄂" + chr(cp) + "𓏏" for cp in controls]
    column = "𓐷𓀀𓐰𓉐𓐸"
    pairs = [column + "𓐱𓅓", "𓅓𓐱" + column, column + "𓐱" + column]
    blanks = [chr(cp) + "𓐰𓀀" for cp in (0x13441, 0x13442)]
    sample = " ".join([sample, "𓈖𓐰𓈖", *grids, *insertions, *pairs, *blanks])
    # This reaches CoreText's syllable limit on the seventh sign.
    dense = ["𓐰".join(["𓐱".join([unit] * 3)] * 3) for unit in ("𓂑︀𓑀𓑇", "𓑃︀𓑀𓑕")]
    for direction in ("ltr", "rtl"):
        # CoreText can emit a mark before its base in RTL. Compare the
        # multiset of absolute placements for these editorial runs.
        for marked in ("𓀀𓑇𓐰𓉐 𓀀𓐰𓉐𓑕 𓉐𓏤𓑕𓉐", "𓀀𓑀𓑇𓐱𓉐 𓑃︀𓐱𓑃︀ 𓑃︀𓐰𓑃︀", *dense):
            ot, width = placed(path, font, "ot", direction, marked)
            ct, ct_width = placed(path, font, "coretext", direction, marked)
            if marked in dense and (width != 740 or len(ot) != 18):
                raise ValueError(f"Expected nine signs and nine masks in {marked!r}")
            if not ot or sorted(ot) != sorted(ct) or width != ct_width:
                raise ValueError(f"Different {direction} editorial placements: {ot} vs {ct}")
        ot, width = placed(path, font, "ot", direction, sample)
        ct, ct_width = placed(path, font, "coretext", direction, sample)
        if not ot or len(ot) != len(ct) or abs(width - ct_width) > 1:
            raise ValueError(f"Different run lengths in {direction}: {ot}, {ct}")
        for (a, x, y), (b, u, v) in zip(ot, ct):
            if a != b or abs(x - u) > 1 or abs(y - v) > 1:
                raise ValueError(f"Different {direction} placement: {(a, x, y)} vs {(b, u, v)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", nargs="+", type=Path)
    for file in parser.parse_args().fonts:
        check_engines(file)
        print(f"Passed {file.name} (HarfBuzz OpenType and CoreText, LTR and RTL)")
