"""Build a verified, offline Bashkir edition of Sora from the core release."""

import argparse
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import ROOT, check_font, files, require
from check_bashkir import check_family
from metadata import CORE_VERSION, variable_name
from package import archive
from specimen import bundle


def bashkir(html):
    require('<html lang="en">' in html, "Unexpected specimen template")
    return (html.replace('<html lang="en">', '<html lang="en" data-sample="ba">')
            .replace('Sora — Interactive type specimen', 'Sora — Bashkir')
            .replace('Try Sora in Latin and Cyrillic', 'Try Sora in Bashkir, Latin and Cyrillic')
            .replace('value="Sora" maxlength=', 'lang="ba" value="Йондоҙҙар аҫтында" maxlength=')
            .replace('01 / 07', '05 / 07')
            .replace('All formats <span>GitHub', 'Source repository <span>GitHub'))


def stylesheet():
    rules = []
    for italic in (False, True):
        filename = quote(variable_name(italic) + ".woff2")
        rules.append(f'''@font-face {{
  font-family: "Sora";
  src: url("fonts/woff2/{filename}") format("woff2");
  font-style: {"italic" if italic else "normal"};
  font-weight: 100 800;
  font-display: swap;
}}
''')
    return "\n".join(rules).encode()


def checksums(entries):
    return "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                   for name, data in sorted(entries.items())).encode()


def package(fonts, output, proof):
    paths = list(files())
    with TTFont(fonts / paths[0][0], lazy=True) as first:
        require(first["meta"].data["slng"] == "Latn, Cyrl", "Use a --core build for this package")
        coverage = set(first.getBestCmap())
    for rel, italic, weight in paths:
        check_font(fonts / rel, italic, weight, coverage)
    check_family(fonts)

    license_file = ROOT / "documentation/googlefonts/OFL.txt"
    html, _, assets = bundle(fonts, license_file)
    require('["Йондоҙҙар аҫтында", "ba"]' in html, "Missing Bashkir sample")
    tester = bashkir(html).encode()
    assets["docs/index.html"] = bashkir(assets["docs/index.html"].decode()).encode()
    readme = (ROOT / "documentation/Release.md").read_text(encoding="utf-8")
    readme += """
## Bashkir · Башҡорт теле

The family includes all 42 Bashkir letters in both cases. This edition uses the
same family name as other editions of Sora. Install only one edition at a time.

To self-host the variable fonts, copy [sora.css](sora.css) and the two variable
WOFF2 files with their paths intact. Link the stylesheet from your page.

```html
<link rel="stylesheet" href="sora.css">
<p lang="ba" style="font-family: Sora, sans-serif">Йондоҙҙар аҫтында</p>
```
"""
    entries = {**assets, "OFL.txt": license_file, "FONTLOG.txt": ROOT / "FONTLOG.txt",
               "AUTHORS.txt": ROOT / "AUTHORS.txt", "README.md": readme.encode(),
               "documentation/Office.md": ROOT / "documentation/Office.md",
               "Sora-Bashkir.png": ROOT / "docs/sora-bashkir.png", "sora.css": stylesheet()}
    if proof:
        data = proof.read_bytes()
        require(data.startswith(b"%PDF-"), "Expected a PDF reading proof")
        entries[f"Sora-{CORE_VERSION}-Proof.pdf"] = data
    for rel, _, _ in paths:
        entries["fonts/" + rel.as_posix()] = fonts / rel
    contents = {name: src if isinstance(src, bytes) else src.read_bytes() for name, src in entries.items()}
    contents["SHA256SUMS"] = checksums(contents)

    output.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output) as tmp:
        target = Path(tmp) / "Sora-Bashkir.zip"
        preview = Path(tmp) / "Sora-Bashkir.html"
        manifest = Path(tmp) / "Sora-Bashkir-SHA256SUMS"
        archive(target, contents)
        with ZipFile(target) as zipped:
            require(sorted(zipped.namelist()) == sorted(contents), "Unexpected ZIP contents")
            for name, data in contents.items():
                require(zipped.read(name) == data, f"Packaged file differs from source in {name}")
        preview.write_bytes(tester)
        manifest.write_bytes(checksums({target.name: target.read_bytes(), preview.name: tester}))
        for path in (target, preview, manifest):
            path.replace(output / path.name)
    print(f"Verified {len(paths)} font files in {output / target.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True, help="Directory built with --core")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--proof", type=Path, help="Include a reviewed PDF of this build's reading proof")
    args = parser.parse_args()
    package(args.fonts, args.output, args.proof)
