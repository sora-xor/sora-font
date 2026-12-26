"""Check the zipped Sora Egyptian Core fonts against the full variable faces."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import ots
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from package_egyptian import COMMON, EXTENDED, STYLES, variations


def shaped(font, text, direction):
    """Glyph numbers change after subsetting. Compare placed ink and advances."""
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    buffer.direction = direction
    hb.shape(font, buffer)
    if not buffer.glyph_infos or any(not item.codepoint for item in buffer.glyph_infos):
        raise ValueError(f"Missing glyph in {text!r}")
    return [(info.cluster, pos.x_advance, pos.x_offset, pos.y_offset, font.get_glyph_extents(info.codepoint))
            for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions)]


def check_pair(full, core):
    with TTFont(full) as original, TTFont(core) as small:
        cmap = set(original.getBestCmap())
        if not (COMMON | EXTENDED) <= cmap or small.getBestCmap().keys() != cmap - EXTENDED:
            raise ValueError(f"Unexpected subset coverage in {core}")
        os2 = small["OS/2"]
        if os2.xAvgCharWidth != os2.recalcAvgCharWidth(small):
            raise ValueError(f"Stale average advance in {core}")
        sequences = variations(original)
        if not sequences or sequences != variations(small):
            raise ValueError(f"Missing variation sequences in {core}")
    with TemporaryDirectory() as folder:
        ttf = Path(folder) / "decoded.ttf"
        ots.sanitize(str(core), str(ttf), capture_output=True, check=True)
        a, b = (hb.Font(hb.Face(p.read_bytes())) for p in (full, ttf))
    for weight in (100, 400, 800):
        for font in (a, b):
            font.set_variations({"wght": weight})
        for cp in sorted(cmap - EXTENDED):
            left, right = a.get_nominal_glyph(cp), b.get_nominal_glyph(cp)
            if (not left or not right
                    or a.get_glyph_h_advance(left) != b.get_glyph_h_advance(right)
                    or a.get_glyph_extents(left) != b.get_glyph_extents(right)):
                raise ValueError(f"{core.name} changes U+{cp:04X} at {weight}")
        cases = [("AV To", "ltr"), ("𓀀𓐰𓉐", "ltr"), ("𓀀𓐰𓉐", "rtl"), ("𓅓𓑀", "ltr"),
                 ("𓈖𓐰𓈖𓐰𓈖", "ltr"), ("𓐷𓀀𓐰𓉐𓐸𓐱𓅓", "rtl"),
                 ("𓑁𓐰𓀀", "ltr"), ("𓀀𓐰𓑂", "rtl")]
        cases.extend((chr(cp) + chr(selector), "ltr") for cp, selector in sorted(sequences))
        for text, direction in cases:
            if shaped(a, text, direction) != shaped(b, text, direction):
                raise ValueError(f"{core} differs at {weight} in {direction} {text!r}")


def check_package(path):
    with ZipFile(path) as archive, TemporaryDirectory() as directory:
        folder = Path(directory)
        for style in STYLES:
            before = f"SoraEgyptian{style}[wght].ttf"
            after = f"SoraEgyptianCore{style}[wght].woff2"
            (folder / before).write_bytes(archive.read("Sora Egyptian/Variable/" + before))
            (folder / after).write_bytes(archive.read("Sora Egyptian/Web/" + after))
            check_pair(folder / before, folder / after)
            print(f"Passed {after} (coverage, joins, direction, reflection, kerning and variants)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    check_package(parser.parse_args().archive)
