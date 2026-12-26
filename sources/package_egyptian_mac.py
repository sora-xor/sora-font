"""Build separately installable Sora Egyptian Mac faces for native CoreText."""

import argparse
from pathlib import Path

from fontTools.ttLib import TTFont
from package import ROOT, archive

# At the end of a 64-unit buffer CoreText can query just the high UTF-16
# unit of a sign before resolving the whole scalar. A missing glyph at this
# stage switches the rest of that cluster to another font. These five probes
# are *not* characters. Confine them to the Mac edition, never the source
# font or any text interchange, web or subsetting path.
PROBES = frozenset(range(0xD80C, 0xD811))


def build_mac(source, destination):
    """Add only the CoreText probe responses and a distinct family identity."""
    with TTFont(source, lazy=True, recalcBBoxes=False, recalcTimestamp=False) as font:
        cmap = font.getBestCmap()
        if not {0x25CC, 0x13000, 0x13440, 0x143FA} <= cmap.keys() or PROBES & cmap.keys():
            raise ValueError(f"Expected a complete unmodified Egyptian font at {source}")
        for table in font["cmap"].tables:
            if table.isUnicode() and table.format == 12:
                table.cmap.update(dict.fromkeys(PROBES, cmap[0x25CC]))
        for record in font["name"].names:
            if record.nameID in (1, 4, 16):
                record.string = record.toUnicode().replace("Sora Egyptian", "Sora Egyptian Mac")
            elif record.nameID in (3, 6, 25) or record.nameID >= 256:
                record.string = record.toUnicode().replace("SoraEgyptian", "SoraEgyptianMac")
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("wb") as stream:
            font.save(stream)


def package(source, output):
    """Distribute both Mac families together with their licenses."""
    folder = output / "Sora-Egyptian-Mac"
    folder.mkdir(parents=True, exist_ok=True)
    entries = {}
    for name, path in {
        "Readme.txt": ROOT / "documentation/Egyptian-Mac-Readme.txt",
        "OFL.txt": ROOT / "OFL.txt",
        "Egyptian-Unicode-License.txt": ROOT / "documentation/Egyptian-Unicode-License.txt",
    }.items():
        (folder / name).write_bytes(path.read_bytes())
        entries["Sora Egyptian Mac/" + name] = folder / name
    for style in ("", "-Italic"):
        name = f"SoraEgyptian{style}[wght].ttf"
        target = folder / "Variable" / name.replace("Egyptian", "EgyptianMac")
        build_mac(source / "variable" / name, target)
        entries["Sora Egyptian Mac/Variable/" + target.name] = target
    for style in ("Regular", "Bold"):
        target = folder / "Static" / f"SoraEgyptianMacCover-{style}.ttf"
        build_mac(source / "static" / f"Sora-{style}.ttf", target)
        entries["Sora Egyptian Mac/Static/" + target.name] = target
    archive(output / "Sora-Egyptian-Mac.zip", entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    package(args.source, args.output)
