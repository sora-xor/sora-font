"""Package the Tibetan edition of Sora with an offline bilingual specimen."""

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import ROOT, check_font, files, require
from check_tibetan import REQUIRED, check_file
from metadata import variable_name
from package import archive
from specimen import bundle


def stylesheet():
    # Leave room for upper marks and deep stacks on adjacent lines,
    # including the descent of the last line in a control.
    faces = []
    for italic in (False, True):
        filename = quote(variable_name(italic) + ".woff2")
        faces.append(f"""@font-face {{
  font-family: "Sora Tibetan";
  src: url("./woff2/{filename}") format("woff2");
  font-weight: 100 800;
  font-style: {"italic" if italic else "normal"};
  font-display: swap;
  ascent-override: 142%;
  descent-override: 168%;
  line-gap-override: 0%;
}}""")
    faces.append(""":lang(bo), :lang(dz) {
  font-family: "Sora Tibetan", sans-serif;
  font-synthesis: none;
  letter-spacing: normal;
  line-height: 3.1;
}
""")
    return "\n\n".join(faces).encode()


def check_webfont(desktop, web):
    # The WOFF2 encoder sets head flag 11, adjusts checksums and can drop
    # padding between outlines. Compare each glyph at its own loca offsets.
    with TTFont(desktop, lazy=True) as ttf, TTFont(web, lazy=True) as woff:
        require(woff.flavor == "woff2", f"Not a WOFF2 font: {web}")
        require(set(ttf.keys()) == set(woff.keys()), f"Different tables in {web}")
        require(woff["head"].flags == (ttf["head"].flags | 0x800),
                f"Unexpected WOFF2 flags in {web}")
        ttf_head, web_head = ttf.reader["head"], woff.reader["head"]
        require(ttf_head[:8] + ttf_head[12:16] + ttf_head[18:] ==
                web_head[:8] + web_head[12:16] + web_head[18:], f"Stale head table in {web}")
        for tag in set(ttf.reader.keys()) - {"head", "glyf", "loca"}:
            require(ttf.reader[tag] == woff.reader[tag], f"Stale {tag} table in {web}")
        a, b = ttf.reader["glyf"], woff.reader["glyf"]
        offsets, web_offsets = ttf["loca"].locations, woff["loca"].locations
        require(len(offsets) == len(web_offsets), f"Wrong glyph count in {web}")
        for i in range(len(offsets) - 1):
            glyph = a[offsets[i]:offsets[i + 1]]
            web_glyph = b[web_offsets[i]:web_offsets[i + 1]]
            require(glyph.rstrip(b"\0") == web_glyph.rstrip(b"\0"), f"Stale glyph {i} in {web}")


def release_files(folder, variable_only, include_otf):
    entries = {}
    repertoire = None
    for rel, italic, weight in files(variable_only):
        if rel.suffix == ".otf" and not include_otf:
            continue
        path = folder / rel
        if rel.parent.name != "variable":
            require(path.stat().st_size <= 1024 * 1024, f"Font exceeds the 1 MiB budget: {rel}")
        with TTFont(path, lazy=True) as font:
            cmap = set(font.getBestCmap())
            require(REQUIRED <= cmap, f"Missing Tibetan characters in {rel}")
            require(repertoire is None or cmap == repertoire, f"Mixed character coverage in {rel}")
            repertoire = cmap
        check_font(path, italic, weight, repertoire)
        check_file(path, deep=True)
        if rel.suffix == ".woff2":
            kind = "variable" if weight is None else "ttf"
            check_webfont(folder / kind / (rel.stem + ".ttf"), path)
        entries[rel.as_posix()] = path
    return entries


def write_verified(folder, name, entries):
    """Check each payload after compression, before publishing any file."""
    hashes = {key: sha256(value if isinstance(value, bytes) else value.read_bytes()).hexdigest()
              for key, value in sorted(entries.items())}
    manifest = "".join(f"{digest}  {key}\n" for key, digest in hashes.items()).encode()
    files = {**entries, "SHA256SUMS": manifest}
    target = folder / f"{name}.zip"
    archive(target, {f"{name}/{key}": data for key, data in files.items()})
    with ZipFile(target) as result:
        require(result.read(f"{name}/SHA256SUMS") == manifest, "Damaged checksum manifest")
        for key, expected in hashes.items():
            require(sha256(result.read(f"{name}/{key}")).hexdigest() == expected,
                    f"Archive verification failed for {key}")
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--variable-only", action="store_true", help="omit static fonts")
    options.add_argument("--include-otf", action="store_true", help="also ship the 16 static CFF fonts")
    args = parser.parse_args()

    entries = release_files(args.fonts, args.variable_only, args.include_otf)
    license_file = ROOT / "OFL.txt"
    entries["OFL.txt"] = license_file
    entries["Tibetan.png"] = ROOT / "docs/sora-tibetan.png"
    entries["sora-tibetan.css"] = stylesheet()
    desktop = {}
    install = "Install both files in variable/ for weights from 100 to 800, upright and italic."
    if not args.variable_only:
        folders = "either ttf/ or otf/" if args.include_otf else "ttf/"
        install = (f"Install the 16 styles in {folders} for desktop use. "
                   "For continuous weight adjustment on the desktop, use the two files in "
                   "the companion Sora-Tibetan-Variable.zip instead.")
        for italic in (False, True):
            path = "variable/" + variable_name(italic) + ".ttf"
            desktop[path] = entries.pop(path)
        desktop["OFL.txt"] = license_file
        desktop["Read me.txt"] = (
            "Install both variable TrueType files in variable/ for upright and italic weights "
            "from 100 to 800. Use one Sora edition and one desktop format at a time.\n\n"
            "These are the uncompressed desktop versions of the two variable webfonts. "
            "They include all 1,075 Tibetan stacks. For websites use the smaller WOFF2 files "
            "and stylesheet in Sora-Tibetan.zip.\n"
        ).encode()
    entries["Read me.txt"] = f"""Sora · བོད་ཡིག

Open “Try Sora.html” to type Tibetan, browse the 211 characters and compare Sora in Tibetan and English. The tester works offline.

{install} Use one edition of Sora at a time. This edition shares the family name Sora with the multilingual edition.

For web use, copy sora-tibetan.css and the woff2/ folder together and load the stylesheet. It uses the two variable webfonts. Set lang="bo" for Tibetan or lang="dz" for the localized Dzongkha forms.

<link rel="stylesheet" href="sora-tibetan.css">
<p lang="bo">ནམ་མཁའ་སྔོན་པོ།</p>

Use OpenType shaping and normal letter spacing. The stylesheet uses a line height of 3.1 to leave room for tall marks and deep stacks on adjacent lines. Keep 1.68em below the last baseline in fixed-height controls. Regular is a good starting point for small text.

Sora was designed by Jonathan Barnbrook and Julián Moncada. The Tibetan outlines, marks and layout were adapted from Noto Serif Tibetan 2.103 by the Noto Project Authors. Sora includes new Tibetan digits and punctuation. See OFL.txt for the credits and the SIL Open Font License 1.1.
""".encode()
    html, _, _ = bundle(args.fonts, license_file, tibetan=True)
    entries["Try Sora.html"] = html.encode()
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output) as staging:
        sample = Path(staging) / "Sora-Tibetan.html"
        sample.write_bytes(entries["Try Sora.html"])
        outputs = [sample, write_verified(Path(staging), "Sora-Tibetan", entries)]
        if desktop:
            outputs.append(write_verified(Path(staging), "Sora-Tibetan-Variable", desktop))
        for path in outputs:
            path.replace(args.output / path.name)
            print(f"Verified {args.output / path.name}")


if __name__ == "__main__":
    main()
