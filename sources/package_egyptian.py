"""Package Sora Egyptian desktop and web fonts with the SVG and PNG tools."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import ots
from egyptian_subset import remove_coretext_probes
from fontTools import subset
from fontTools.ttLib import TTFont
from package import ROOT, archive

STYLES = ("", "-Italic")
EXTENDED = set(range(0x13460, 0x143FB))
COMMON = set(range(0x13000, 0x13430))


def variations(font):
    """Select every variation sequence whose base survives the web subset."""
    return {(cp, selector)
            for table in font["cmap"].tables if table.format == 14
            for selector, pairs in table.uvsDict.items()
            for cp, _ in pairs if cp not in EXTENDED}


def check_web_source(desktop, web):
    """Keep stale webfonts with matching filenames out of the archive."""
    with TTFont(desktop, lazy=True) as full, TTFont(web, lazy=True) as compressed:
        if compressed.flavor != "woff2":
            raise ValueError(f"Expected WOFF2 data in {web}")
        # Require the exact same character map except for the desktop
        # lead-unit probes, including all format 14 variation sequences.
        remove_coretext_probes(full)
        if full.getTableData("cmap") != compressed.reader["cmap"]:
            raise ValueError(f"Unexpected cmap difference between {desktop.name} and {web.name}")
        for tag in ("name", "GSUB", "GPOS", "GDEF", "fvar", "gvar", "meta"):
            if full.reader[tag] != compressed.reader[tag]:
                raise ValueError(f"{tag} differs between {desktop.name} and {web.name}")


def web_subset(source, dest, *, prebuilt=False):
    """Retain the original Latin, transliteration, controls and their layout."""
    with TTFont(source, recalcTimestamp=False) as font:
        remove_coretext_probes(font)
        codes = set(font.getBestCmap())
        if not (COMMON | EXTENDED) <= codes or "fvar" not in font:
            raise ValueError(f"Expected the full variable repertoire in {source}")
        wanted = codes - EXTENDED
        sequences = variations(font)
        name = font["name"].getDebugName(6)
        if not prebuilt:
            options = subset.Options(layout_features=["*"], name_IDs=["*"], name_languages=["*"],
                                     notdef_outline=True)
            options.no_subset_tables = [*options.no_subset_tables, "meta"]
            subsetter = subset.Subsetter(options)
            # Variation selectors live only in cmap format 14, outside getBestCmap.
            subsetter.populate(unicodes=wanted | {selector for _, selector in sequences})
            subsetter.subset(font)
            # Removing the extended signs changes the mean advance of this face.
            font["OS/2"].recalcAvgCharWidth(font)
            font.flavor = "woff2"
            font.save(dest)
    with TTFont(dest) as web:
        os2 = web["OS/2"]
        if os2.xAvgCharWidth != os2.recalcAvgCharWidth(web):
            raise ValueError(f"Stale average advance in {dest}")
        if (web.flavor != "woff2" or web["name"].getDebugName(6) != name
                or web.getBestCmap().keys() != wanted or variations(web) != sequences
                or not {"GSUB", "GPOS", "fvar", "gvar", "meta"} <= set(web.keys())):
            raise ValueError(f"Missing characters, variation sequences or layout in {dest}")
    ots.sanitize(str(dest), check=True, capture_output=True)


def package(source, output, web_root, *, prebuilt_core=False):
    """Stage and validate the complete archive before publishing the web subsets."""
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as directory:
        stage = Path(directory)
        entries = {
            "Readme.txt": ROOT / "documentation/Egyptian-Readme.txt",
            "OFL.txt": ROOT / "OFL.txt",
            "Egyptian-Unicode-License.txt": ROOT / "documentation/Egyptian-Unicode-License.txt",
            "Preview.png": ROOT / "docs/sora-egyptian.png",
            "Tools/egyptian_typeset.py": ROOT / "sources/egyptian_typeset.py",
            "Tools/egyptian_subset.py": ROOT / "sources/egyptian_subset.py",
            "Tools/egyptian_raster.py": ROOT / "sources/egyptian_raster.py",
            "documentation/Egyptian-Typesetting.md": ROOT / "documentation/Egyptian-Typesetting.md",
        }
        for style in ("Regular", "Bold"):
            path = source / "static" / f"Sora-{style}.ttf"
            with TTFont(path, lazy=True) as face:
                family = face["name"].getDebugName(16) or face["name"].getDebugName(1)
                if family != "Sora Egyptian Cover" or not (COMMON | EXTENDED) <= face.getBestCmap().keys():
                    raise ValueError(f"Expected the separate Sora Egyptian Cover family in {path}")
            entries[f"Static/SoraEgyptianCover-{style}.ttf"] = path
        for style in STYLES:
            name = f"SoraEgyptian{style}[wght]"
            entries[f"Variable/{name}.ttf"] = source / "variable" / f"{name}.ttf"
            entries[f"Web/{name}.woff2"] = source / "woff2" / f"{name}.woff2"
        for path in entries.values():
            if not path.is_file():
                raise FileNotFoundError(path)

        subsets = []
        for style in STYLES:
            stem = f"SoraEgyptian{style}[wght]"
            check_web_source(entries[f"Variable/{stem}.ttf"], entries[f"Web/{stem}.woff2"])
            folder = source / "woff2" if prebuilt_core else stage
            path = folder / f"SoraEgyptianCore{style}[wght].woff2"
            web_subset(entries[f"Variable/{stem}.ttf"], path, prebuilt=prebuilt_core)
            if path.stat().st_size >= entries[f"Web/{stem}.woff2"].stat().st_size:
                raise ValueError(f"No size reduction for {path.name}")
            entries[f"Web/{path.name}"] = path
            subsets.append(path)
            print(f"Verified {path.name} ({path.stat().st_size:,} bytes)", flush=True)

        (stage / "Sora-Egyptian.png").write_bytes(entries["Preview.png"].read_bytes())
        release = stage / "Sora-Egyptian.zip"
        contents = {f"Sora Egyptian/{key}": value for key, value in entries.items()}
        archive(release, contents)
        with ZipFile(release) as z:
            if set(z.namelist()) != contents.keys() or z.testzip() is not None:
                raise ValueError(f"Archive verification failed for {release}")

        for path in subsets:
            for folder in ("fonts/woff2", "docs/fonts"):
                dest = web_root / folder / path.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(path.read_bytes())
        (stage / "Sora-Egyptian.png").replace(output / "Sora-Egyptian.png")
        release.replace(output / release.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="directory with static, variable and woff2")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--web-root", type=Path, default=ROOT, help="destination root for fonts/woff2 and docs/fonts")
    parser.add_argument("--prebuilt-core", action="store_true",
                        help="check and use Core WOFF2s already built in the source woff2 directory")
    args = parser.parse_args()
    package(args.source, args.output, args.web_root, prebuilt_core=args.prebuilt_core)
