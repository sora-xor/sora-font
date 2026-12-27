"""Check the zipped Sora Egyptian Core fonts against the full variable faces."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import ots
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from package_egyptian import COMMON, EXTENDED, STYLES, variations


def check_cmap(font):
    """Verify the native probes separately and return only text coverage."""
    cmap = font.getBestCmap()
    codes = set(cmap) - set(range(0xD800, 0xE000))
    probes = {int.from_bytes(chr(cp).encode("utf-16-be")[:2], "big")
              for cp in codes if cp in COMMON or cp in EXTENDED or 0x13430 <= cp <= 0x13455}
    for table in font["cmap"].tables:
        units = {cp: name for cp, name in table.cmap.items() if 0xD800 <= cp <= 0xDFFF}
        native = not font.flavor and (table.platformID, table.platEncID, table.format) == (3, 10, 12)
        if units != (dict.fromkeys(probes, cmap[0x25CC]) if native else {}):
            raise ValueError("Unexpected UTF-16 probe mappings")
    if not font.flavor:
        placeholder = cmap[0x25CC]
        if (not probes <= cmap.keys() or font["hmtx"][placeholder][0]
                or font["glyf"][placeholder].numberOfContours):
            raise ValueError("Missing or visible CoreText probes")
    return codes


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
        cmap = check_cmap(original)
        if not (COMMON | EXTENDED) <= cmap or check_cmap(small) != cmap - EXTENDED:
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
        for name in ("Static/SoraEgyptianCover-Regular.ttf", "Static/SoraEgyptianCover-Bold.ttf",
                     *(f"Web/SoraEgyptian{style}[wght].woff2" for style in STYLES)):
            with archive.open("Sora Egyptian/" + name) as stream, TTFont(stream, lazy=True) as font:
                if not (COMMON | EXTENDED) <= check_cmap(font):
                    raise ValueError(f"Missing signs in {name}")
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
