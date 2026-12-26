"""Build the small Sora Egyptian Text desktop editions for the specimen and catalog."""

import argparse
from pathlib import Path

from egyptian_subset import SIGNS, build, select
from package import ROOT, archive


def text_files(root, label="Text"):
    """Keep the two families separate when auditing with FontBakery."""
    for style in ("", "-Italic"):
        yield root / "variable" / f"SoraEgyptian{style}[wght].ttf", f"SoraEgyptian{label}{style}[wght].ttf"
    for weight in ("Regular", "Bold"):
        yield root / "static" / f"Sora-{weight}.ttf", f"SoraEgyptianCover{label}-{weight}.ttf"


def editions(ranges):
    """A Unicode page fits in each style even with the full Latin repertoire."""
    if ranges:
        for page in sorted({cp >> 8 for cp in SIGNS}):
            yield f"{page:X}", {cp for cp in SIGNS if cp >> 8 == page}
    else:
        yield "Text", select((ROOT / "documentation/Egyptian-Text.txt").read_text(encoding="utf-8"))


def package(source, output, *, ranges=False):
    """Produce separately installable families with their exact repertoires."""
    edition = "Ranges" if ranges else "Text"
    entries = {
        "OFL.txt": ROOT / "OFL.txt",
        "Egyptian-Unicode-License.txt": ROOT / "documentation/Egyptian-Unicode-License.txt",
        "Readme.txt": ROOT / f"documentation/Egyptian-{edition}-Readme.txt",
    }
    for label, signs in editions(ranges):
        folder = label + "/" if ranges else ""
        ordered = "".join(map(chr, sorted(signs)))
        entries[folder + "Signs.txt"] = "".join(
            ordered[i:i + 20] + "\n" for i in range(0, len(ordered), 20)).encode()
        for src, name in text_files(source, label):
            data = build(src, signs, label=label)
            path = output / folder / src.parent.name / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            entries[f"{folder}{src.parent.name.title()}/{name}"] = data
            print(f"{name}   {len(signs)} signs   {len(data):,} bytes", flush=True)
    archive(output / f"Sora-Egyptian-{edition}.zip",
            {f"Sora Egyptian {edition}/" + key: value for key, value in entries.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="full build directory")
    parser.add_argument("--output", required=True, type=Path, help="separate Text release directory")
    parser.add_argument("--ranges", action="store_true", help="cover all signs by Unicode page")
    args = parser.parse_args()
    package(args.source, args.output, ranges=args.ranges)
