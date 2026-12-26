"""Build and verify compact Sora Tibetan variable fonts from the desktop edition."""

import argparse
from collections import Counter, defaultdict
from copy import copy
from hashlib import sha256
from io import BytesIO
from itertools import permutations, product
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otTables import Coverage
from fontTools.ttLib.woff2 import WOFF2FlavorData

from check import ROOT, require
from check_tibetan import check_file, deep_samples, shape, source_stacks
from metadata import WEIGHTS, variable_name
from package import STAMP

LIMIT = 1_000_000
KIT = "Sora-Tibetan-Compact"
COMMAND = "Sora Tibetan.command"


def merge_rows(sequences, order, ids):
    """Combine rules that differ at exactly one position in the input."""
    rows = [tuple((glyph,) for glyph in seq) for seq in sequences]
    for i in order:
        groups = defaultdict(list)
        for row in rows:
            groups[row[:i] + row[i + 1:]].extend(row[i])
        rows = [rest[:i] + (tuple(sorted(group, key=ids.__getitem__)),) + rest[i:]
                for rest, group in groups.items()]
    return rows


def compact_stacks(font):
    # In the two long contextual lookups, leave the exceptions at the front
    # in place. Every remaining rule invokes the same ligature lookup at 0.
    # Only group equal-length rules with no surrounding context.
    ids = font.getReverseGlyphMap()
    count = 0
    for lookup in font["GSUB"].table.LookupList.Lookup:
        if lookup.LookupType != 6 or len(lookup.SubTable) < 250:
            continue
        skip = next(i for i, sub in enumerate(lookup.SubTable) if sub.SubstLookupRecord)
        rules = lookup.SubTable[skip:]
        first = rules[0]
        length = len(first.InputCoverage)
        target = first.SubstLookupRecord[0].LookupListIndex
        require(length in (2, 3) and all(
            s.Format == 3 and not s.BacktrackCoverage and not s.LookAheadCoverage
            and len(s.InputCoverage) == length and all(len(c.glyphs) == 1 for c in s.InputCoverage)
            and [(r.SequenceIndex, r.LookupListIndex) for r in s.SubstLookupRecord] == [(0, target)]
            for s in rules), "Unexpected Tibetan stack rules")
        original = [tuple(c.glyphs[0] for c in s.InputCoverage) for s in rules]
        require(len(set(original)) == len(original), "Duplicate Tibetan stack rule")

        def cost(rows):
            coverages = {c for row in rows for c in row}
            return (16 + 2 * length) * len(rows) + sum(4 + 2 * len(c) for c in coverages)

        rows = min((merge_rows(original, order, ids) for order in permutations(range(length))), key=cost)
        require(Counter(seq for row in rows for seq in product(*row)) == Counter(original),
                "Stack compression changed the set of accepted sequences")
        new = lookup.SubTable[:skip]
        for row in rows:
            rule = copy(first)
            rule.InputCoverage = []
            for glyphs in row:
                coverage = Coverage()
                coverage.glyphs = list(glyphs)
                rule.InputCoverage.append(coverage)
            new.append(rule)
        lookup.SubTable = new
        lookup.SubTableCount = len(new)
        count += len(rules)
    require(count == 1068, "Review the contextual rules for the new Tibetan source")


def verify(source, compressed):
    # Decompress independently of the sanitizer. Preserve the exact outline,
    # variation, metric and positioning tables, then test the compiled GSUB.
    original = source.read_bytes()
    with TTFont(compressed, lazy=True, recalcTimestamp=False, recalcBBoxes=False) as font:
        font.flavor = None
        font["head"].flags &= ~0x800
        buf = BytesIO()
        font.save(buf)
    restored = buf.getvalue()
    with TTFont(BytesIO(original), lazy=True) as old, TTFont(BytesIO(restored), lazy=True) as new:
        require(set(old.reader.keys()) == set(new.reader.keys()), "Unexpected table set")
        for tag in old.reader.keys():
            if tag != "GSUB":
                a, b = old.reader[tag], new.reader[tag]
                if tag == "head":
                    a, b = a[:8] + a[12:], b[:8] + b[12:]
                require(a == b, f"Compact edition changed {tag}")
        require(len(new.reader["GSUB"]) < len(old.reader["GSUB"]), "GSUB did not shrink")
    faces = [hb.Font(hb.Face(data)) for data in (original, restored)]
    samples = source_stacks() + deep_samples()
    for weight in [*WEIGHTS, 375, 625]:
        for face in faces:
            face.set_variations({"wght": weight})
        for lang in ("bo", "dz"):
            for text in samples:
                a, b = (shape(face, text, language=lang) for face in faces)
                require(a == b, f"Changed {lang} shaping at {weight} in {text!r}")
    check_file(compressed, deep=True)
    return restored


def compress(source, dest):
    with TTFont(source, lazy=True, recalcTimestamp=False, recalcBBoxes=False) as font:
        compact_stacks(font)
        font.flavor = "woff2"
        font.flavorData = WOFF2FlavorData(transformedTables={"glyf", "loca", "hmtx"})
        font.save(dest)
    require(dest.stat().st_size < LIMIT, f"{dest.name} exceeds the 1 MB limit")
    desktop = verify(source, dest)
    print(f"Verified {dest.name} ({dest.stat().st_size:,} bytes)", flush=True)
    return desktop


def manifest(folder):
    return "".join(f"{sha256(file.read_bytes()).hexdigest()}  {file.name}\n"
                   for file in sorted(folder.iterdir()) if file.name != "SHA256SUMS")


def bundle(folder):
    (folder / "OFL.txt").write_bytes((ROOT / "OFL.txt").read_bytes())
    command = folder / COMMAND
    command.write_bytes((ROOT / "sources" / "tibetan" / COMMAND).read_bytes())
    command.chmod(0o755)
    (folder / "Read me.txt").write_text("""Sora Tibetan · བོད་ཡིག

Both fonts cover weights 100–800, all 1,075 named Tibetan stacks and the localized Dzongkha forms.

On macOS, extract the whole folder and double-click “Sora Tibetan.command” to activate both fonts for this login. Reopen your app and choose Sora. Keep the folder in place while the fonts are active. Run the command again to deactivate them, or log out. The command uses the built-in macOS font manager. It does not install a permanent copy. Use one edition of Sora at a time.

For the web, use the WOFF2 files directly. Set the weight range to 100 800 and use the italic file for font-style italic. Use normal letter spacing and lang="bo" or lang="dz". Leave room for deep signs below the final baseline.

For permanent installation in Font Book, in Windows or in apps that require a TrueType file, use the desktop TTF edition instead. The 1 MB limit applies to each WOFF2 file and each individual desktop download. Extracted TTF files are larger.
""", encoding="utf-8")
    (folder / "SHA256SUMS").write_text(manifest(folder), encoding="utf-8")
    target = folder.with_suffix(".zip")
    with ZipFile(target, "w") as archive:
        for file in sorted(folder.iterdir()):
            info = ZipInfo(f"{folder.name}/{file.name}", STAMP)
            info.create_system = 3
            info.external_attr = (0o100755 if file == command else 0o100644) << 16
            archive.writestr(info, file.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(target) as archive:
        for file in folder.iterdir():
            name = f"{folder.name}/{file.name}"
            require(archive.read(name) == file.read_bytes(), f"Archive mismatch in {name}")
            if file == command:
                require(archive.getinfo(name).external_attr >> 16 == 0o100755, "Lost executable mode")
    return target


def desktop_archive(name, desktop, folder, italic):
    """One conventional desktop font and its license per lossless download."""
    title = "Sora-Tibetan-" + ("Italic" if italic else "Upright")
    target = folder / (title + ".tar.xz")
    entries = {name: desktop, "OFL.txt": (ROOT / "OFL.txt").read_bytes()}
    entries["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in entries.items()
    ).encode()
    with tarfile.open(target, "w:xz", preset=6) as archive:
        for name, data in entries.items():
            info = tarfile.TarInfo(f"{title}/{name}")
            info.size = len(data)
            archive.addfile(info, BytesIO(data))
    with tarfile.open(target, "r:xz") as archive:
        for name, data in entries.items():
            require(archive.extractfile(f"{title}/{name}").read() == data, f"Corrupt {name}")
    require(target.stat().st_size < LIMIT, f"{title} download exceeds 1 MB")
    print(f"Verified {target.name} ({target.stat().st_size:,} bytes)", flush=True)
    return target


def build(fonts, staging):
    folder = staging / KIT
    folder.mkdir()
    downloads = []
    for italic in (False, True):
        name = variable_name(italic)
        source = fonts / "variable" / (name + ".ttf")
        # Use the verified decompression as the desktop file so both
        # distributions contain exactly the same layout and variation data.
        desktop = compress(source, folder / (name + ".woff2"))
        downloads.append(desktop_archive(source.name, desktop, staging, italic))
    downloads.append(bundle(folder))
    return folder, downloads


def publish(folder, downloads, output):
    target = output / folder.name
    target.mkdir(exist_ok=True)
    for entry in folder.iterdir():
        entry.replace(target / entry.name)
    for archive in downloads:
        archive.replace(output / archive.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True, help="built Sora Tibetan edition")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output) as tmp:
        folder, downloads = build(args.fonts, Path(tmp))
        publish(folder, downloads, args.output)


if __name__ == "__main__":
    main()
