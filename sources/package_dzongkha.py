"""Build reproducible desktop and web packages from Sora's Dzongkha edition."""

import argparse
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from zlib import crc32

from fontTools.ttLib import TTFont
from zopfli.zlib import compress

from check import ROOT, check_font, files, require
from check_dzongkha import check_file
from check_tibetan import REQUIRED
from metadata import VERSION, variable_name
from package import STAMP, archive
from package_tibetan import check_webfont


NAME = "Sora-Dzongkha-Tibetan"
COMPACT_NAME = "Sora-Dzongkha-Compact"


def notice():
    header, body = (ROOT / "OFL.txt").read_text(encoding="utf-8").split("\n\n", 1)
    credits = [s for s in header.splitlines() if "sora-xor/sora-font" in s or "notofonts/tibetan" in s]
    require(len(credits) == 2, "Review the Sora and Tibetan attribution notices")
    return "\n".join(credits) + "\n\n" + body


def specimen(entries, license_text):
    html = (ROOT / "docs/dzongkha.html").read_text(encoding="utf-8")
    for italic in (False, True):
        name = variable_name(italic) + ".woff2"
        reference = "fonts/" + quote(name)
        require(html.count(reference) == 1, f"Unexpected webfont reference for {name}")
        data = b64encode(entries["woff2/" + name]).decode("ascii")
        html = html.replace(reference, "data:font/woff2;base64," + data)
    license_tag = f'<script type="text/plain" id="license">{license_text}</script>\n'
    return html.replace("</body>", license_tag + "</body>").encode()


def readme(static, compact=False):
    install = (
        "For a fixed weight, install either the TrueType files in ttf/ or the OpenType files in otf/. "
        "Use the corresponding files in woff2/ for fixed weights on the web."
        if static else
        "Install both TTF files in variable/ for weights 100 through 800, upright and italic. "
        "Open “Try Sora.html” to compare Dzongkha and Tibetan forms offline. For websites, keep sora.css "
        "beside the woff2/ folder and link it from your page."
    )
    edition = "Dzongkha Compact" if compact else "Dzongkha and Tibetan"
    coverage = (
        "This edition keeps the Dzongkha drawings and the full character set. "
        "For extended Tibetan and Sanskrit stacks, use Sora-Dzongkha-Tibetan."
        if compact else
        "This edition includes the full inventory of Tibetan stacks and all 266 local Dzongkha forms."
    )
    return f"""Sora {VERSION} · {edition}

{coverage}

{install}

These files share the Sora family name with other editions. Use one edition and one desktop format at a time.

Set the language to Dzongkha in an app with OpenType shaping, or use lang="dz" on the web. Tibetan and untagged text use the shared Tibetan forms. Use normal letter spacing and a line height of 1.8 for running text. Extended Sanskrit stacks may need more space.

The Tibetan-script layout, marks and shared forms are adapted from Noto Serif Tibetan 2.103. See OFL.txt for the credits and the SIL Open Font License 1.1.
""".encode()


def add_checksums(entries):
    entries["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {path}\n" for path, data in sorted(entries.items())
    ).encode()


def export(directory, name, entries):
    add_checksums(entries)
    with TemporaryDirectory(dir=directory) as temp:
        path = Path(temp) / (name + ".zip")
        archive(path, {name + "/" + key: value for key, value in entries.items()})
        with ZipFile(path) as zipped:
            require(zipped.testzip() is None, f"Corrupt archive {name}")
        path.replace(directory / path.name)


def desktop_download(directory, variable, italic):
    """Ship one complete, installable weight range in a standard DEFLATE ZIP."""
    name = NAME + ("-Italic" if italic else "-Upright")
    filename = variable_name(italic) + ".ttf"
    font = variable["variable/" + filename]
    entries = {
        filename: font,
        "OFL.txt": variable["OFL.txt"],
        "Read me.txt": (
            f"Sora {VERSION} · Dzongkha and Tibetan · {'Italic' if italic else 'Upright'}\n\n"
            f"Install {filename} for weights 100 through 800. This file is identical to "
            f"the one in {NAME}.zip. Both styles include all Tibetan stacks and all "
            "266 localized drawings. Set the text language to Dzongkha to use them.\n"
        ).encode(),
    }
    add_checksums(entries)
    # The regular zlib encoder leaves the italic above 1 MiB. Zopfli emits
    # standard DEFLATE. Remove the zlib framing to get the raw ZIP payload.
    payload = compress(font, numiterations=8)[2:-4]
    with TemporaryDirectory(dir=directory) as temp:
        path = Path(temp) / (name + ".zip")
        with ZipFile(path, "w") as zipped:
            # zipfile has no compressor argument. Supply the precompressed
            # first member, then let zipfile write the rest and the directory.
            info = ZipInfo(f"{name}/{filename}", STAMP)
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_DEFLATED
            info.file_size, info.compress_size = len(font), len(payload)
            info.CRC = crc32(font)
            info.header_offset = zipped.fp.tell()
            zipped.fp.write(info.FileHeader())
            zipped.fp.write(payload)
            zipped.start_dir = zipped.fp.tell()
            zipped.filelist.append(info)
            for key, data in entries.items():
                if key != filename:
                    info = ZipInfo(f"{name}/{key}", STAMP)
                    info.external_attr = 0o100644 << 16
                    zipped.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(path) as zipped:
            require(len(zipped.infolist()) == len(entries), f"Unexpected contents in {name}")
            for key, data in entries.items():
                require(zipped.read(f"{name}/{key}") == data, f"Changed {key} in {name}")
        size = path.stat().st_size
        require(size <= 1024 * 1024, f"{name}.zip exceeds 1 MiB ({size} bytes)")
        path.replace(directory / path.name)
        print(f"Verified {name}.zip ({size:,} bytes), identical {filename}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--compact", action="store_true", help="package the compact Dzongkha variable build")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    license_text = notice()
    variable = {"OFL.txt": license_text.encode(), "Read me.txt": readme(False, args.compact)}
    static = {"OFL.txt": license_text.encode(), "Read me.txt": readme(True)}
    repertoire = None
    variable_only = args.variable_only or args.compact
    for rel, italic, weight in files(variable_only):
        path = args.fonts / rel
        if args.compact or weight is not None or rel.suffix == ".woff2":
            require(path.stat().st_size <= 1024 * 1024, f"{rel} exceeds 1 MiB")
        with TTFont(path, lazy=True) as font:
            cmap = set(font.getBestCmap())
            require(REQUIRED <= cmap and set(font["meta"].data["slng"].split(", ")) == {"Tibt", "Latn", "Cyrl"},
                    f"{rel} must come from the focused --dzongkha build")
            require("notofonts/tibetan" in font["name"].getDebugName(0), f"Missing credit in {rel}")
            require((font["hhea"].ascent, font["hhea"].descent) == (1160, -640),
                    f"Expected Dzongkha line metrics in {rel}")
            require(("uni0F400F90" not in font.getGlyphOrder()) == args.compact,
                    f"Wrong stack inventory in {rel}. Check the --compact option.")
            require(repertoire is None or repertoire == cmap, f"Inconsistent coverage in {rel}")
            repertoire = cmap
        check_font(path, italic, weight, repertoire)
        check_file(path, extended=True)
        if rel.suffix == ".woff2":
            desktop = "variable" if weight is None else "ttf"
            check_webfont(args.fonts / desktop / (rel.stem + ".ttf"), path)
        target = variable if weight is None else static
        target[rel.as_posix()] = path.read_bytes()
    variable["Try Sora.html"] = specimen(variable, license_text)
    variable["sora.css"] = (ROOT / "sources/dzongkha.css").read_bytes()
    export(args.output, COMPACT_NAME if args.compact else NAME, variable)
    if not args.compact:
        for italic in (False, True):
            desktop_download(args.output, variable, italic)
    if not variable_only:
        export(args.output, NAME + "-Static", static)


if __name__ == "__main__":
    main()
