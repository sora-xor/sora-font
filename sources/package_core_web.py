"""Bundle both complete Sora core variable webfonts with opt-in CSS and a coverage proof."""

import argparse
import hashlib
import os
import re
import time
from html import escape
from importlib.metadata import version
from pathlib import Path
from unicodedata import category, name
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from fontTools.ttLib import TTFont
from gfsubsets import CodepointsInSubset

from check_googlefonts import REVIEWED_GAPS
from metadata import CORE_VERSION as RELEASE

ROOT = Path(__file__).resolve().parent.parent
SUBSETS = "2025.11.4"
COVERAGE = 683
PACKAGE = f"Sora-{RELEASE}-Web"
# Use the same release timestamp as the desktop packages.
STAMP = time.gmtime(int(os.environ.get("SOURCE_DATE_EPOCH", "1798243200")))[:6]
STYLES = (("normal", "Sora", "Sora-Regular"), ("italic", "Sora-Italic", "Sora-Italic"))


def check_inputs(fonts, family):
    """Require both full core fonts, with the coverage and style of the review files."""
    if version("gfsubsets") != SUBSETS:
        raise ValueError(f"Use gfsubsets=={SUBSETS} to reproduce the Sora {RELEASE} coverage comparison")
    metadata = (family / "METADATA.pb").read_text(encoding="utf-8")
    subsets = set(re.findall(r'^subsets:\s*"([^"]+)"', metadata, re.MULTILINE)) - {"menu"}
    if subsets != {"latin", "latin-ext", "cyrillic", "cyrillic-ext", "vietnamese"}:
        raise ValueError("Review the proposed Google Fonts web subsets before packaging")
    hosted = set().union(*(CodepointsInSubset(s) for s in subsets))
    codes = None
    for _, stem, postscript in STYLES:
        path = fonts / "woff2" / f"{stem}[wght].woff2"
        with TTFont(path) as web, TTFont(family / f"{stem}[wght].ttf") as ttf:
            current = set(web.getBestCmap())
            if len(current) != COVERAGE or current != ttf.getBestCmap().keys() or (codes is not None and current != codes):
                raise ValueError(f"Unexpected core coverage in {path}")
            codes = current
            axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in web["fvar"].axes]
            if web.flavor != "woff2" or axes != [("wght", 100, 400, 800)]:
                raise ValueError(f"Expected the variable core WOFF2 in {path}")
            for font in (web, ttf):
                names = font["name"]
                if names.getDebugName(6) != postscript or names.getDebugName(5) != f"Version {RELEASE}":
                    raise ValueError(f"Incorrect release or style for {stem}")
    missing = sorted(codes - hosted)
    new_gaps = set(missing) - REVIEWED_GAPS
    if new_gaps:
        raise ValueError("New Google Fonts web coverage gaps " +
                         ", ".join(f"U+{cp:04X}" for cp in sorted(new_gaps)))
    return missing


def stylesheet():
    return "\n".join(f"""@font-face {{
  font-family: "Sora Core";
  src: url("./{stem}.woff2") format("woff2");
  font-style: {style};
  font-weight: 100 800;
  font-display: swap;
}}
""" for style, stem, _ in STYLES)


def proof_row(code):
    char = chr(code)
    title = "Private-use Sora sign" if code == 0xE000 else name(char).capitalize()
    title = title.replace("capital letter e ", "capital letter E ")
    # The dotted circle makes nonspacing marks visible and avoids accidental
    # composition. Space samples have a digit on each side.
    sample = {"Mn": "◌" + char, "Zs": "1" + char + "2"}.get(category(char), char)
    return f"""    <tr data-code="{code:04X}">
      <th scope="row"><b>U+{code:04X}</b> {escape(title)}</th>
      <td class="upright">{escape(sample)}</td><td class="italic">{escape(sample)}</td>
    </tr>"""


def proof(codes):
    rows = "\n".join(map(proof_row, codes))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sora {RELEASE} · Web coverage proof</title>
<link rel="stylesheet" href="sora.css">
<style>
  :root {{ --weight: 400; background: #faf9f6; color: #191918; font: 400 100%/1.55 "Sora Core", sans-serif; font-synthesis: none; }}
  body {{ max-width: 65rem; margin: auto; padding: 0 clamp(1rem, 5vw, 5rem) 3rem; }}
  header {{ padding: clamp(2rem, 5vw, 5rem) 0 1.75rem; border-top: .5rem solid #df202a; }}
  h1 {{ margin: 1.25rem 0; font-weight: 600; font-size: clamp(2.2rem, 6vw, 5rem); line-height: 1.08; letter-spacing: -.04em; }}
  p {{ max-width: 49rem; margin: .7rem 0; }}
  small, #status {{ font-size: .9rem; }}
  label, b, small {{ font-weight: 600; }}
  small, a {{ color: #ba1821; }}
  .control {{ position: sticky; top: 0; display: flex; gap: 1rem; align-items: center;
    height: 4.5rem; background: #faf9f6; border-top: 1px solid #d7d6d1; }}
  label {{ display: flex; flex: 1; align-items: center; gap: 1rem; max-width: 30rem; min-width: 0; }}
  #status {{ margin-left: auto; }}
  output {{ min-width: 2.3em; text-align: right; }}
  input {{ flex: 1; min-width: 0; accent-color: #df202a; }}
  output, b {{ font-variant-numeric: tabular-nums; }}
  table {{ width: 100%; border-collapse: collapse; table-layout: fixed; }}
  thead {{ position: sticky; top: 4.5rem; background: #191918; color: white; }}
  th, td {{ text-align: center; padding: .7rem .5rem; border-bottom: 1px solid #d7d6d1; }}
  th {{ font-size: .9rem; font-weight: 500; }}
  th:first-child {{ width: 48%; text-align: left; padding-left: 1rem; }}
  tbody th {{ font-weight: 400; overflow-wrap: anywhere; }}
  b {{ display: inline-block; width: 6.5rem; }}
  td {{ font-size: clamp(1.55rem, 4vw, 3.25rem); line-height: 1.3; font-weight: var(--weight); white-space: pre; }}
  .italic {{ font-style: italic; }}
  footer {{ margin-top: 2rem; font-size: .875rem; }}
  @media (max-width: 47rem) {{
    .control {{ flex-direction: column; gap: 0; justify-content: center; padding: .5rem 0; }}
    #status {{ font-size: .8rem; margin: 0; }}
    label {{ flex: none; width: 100%; font-size: .9rem; }}
    th, td {{ padding-inline: .15rem; }}
    th {{ font-size: .8rem; }}
    th:first-child {{ padding-left: .4rem; }}
    b {{ display: block; }}
  }}
</style>
</head>
<body>
<header>
  <small>Sora {RELEASE} · Core webfonts</small>
  <h1>Web coverage proof</h1>
  <p>Both complete files include {COVERAGE} code points. These {len(codes)} fall outside the proposed Latin,
    Vietnamese and Cyrillic web subsets in gfsubsets {SUBSETS}. This comparison uses local subset definitions.</p>
  <p>Combining marks appear on a dotted circle. Spaces sit between 1 and 2.
    Check each column for missing characters at different weights.</p>
</header>
<div class="control">
  <label>Weight <input id="weight" type="range" min="100" max="800" value="400">
    <output for="weight">400</output></label>
  <span id="status" role="status">Enable JavaScript to change the weight.</span>
</div>
<table aria-label="Code points outside the five proposed web subsets">
  <thead><tr><th scope="col">Character</th><th scope="col">Upright</th><th scope="col">Italic</th></tr></thead>
  <tbody>
{rows}
  </tbody>
</table>
<footer>Jonathan Barnbrook and Julián Moncada · <a href="OFL.txt">SIL Open Font License</a></footer>
<script>
  const slider = document.querySelector("input");
  function updateWeight() {{
    document.documentElement.style.setProperty("--weight", slider.value);
    document.querySelector("output").value = slider.value;
  }}
  slider.addEventListener("input", updateWeight);
  updateWeight();
  const statusLine = document.getElementById("status");
  statusLine.textContent = "Loading both local files…";
  Promise.all(["normal", "italic"].map(style => document.fonts.load(style + ' 400 32px "Sora Core"')))
    .then(groups => {{
      if (groups.some(faces => faces.length === 0)) throw Error("Missing font face");
      statusLine.textContent = "Both local webfonts loaded.";
    }})
    .catch(() => {{ statusLine.textContent = "Check sora.css and both WOFF2 files."; }});
</script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / ".build/core", help="Sora --core build directory")
    parser.add_argument("--family", type=Path, default=ROOT / "dist/googlefonts/ofl/sora",
                        help="staged Google Fonts directory with both TTFs, METADATA.pb and OFL.txt")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    codes = check_inputs(args.fonts, args.family)
    files = {
        "sora.css": stylesheet().encode(),
        "test.html": proof(codes).encode(),
        "OFL.txt": (args.family / "OFL.txt").read_bytes(),
        "README.md": (ROOT / "documentation/CoreWeb.md").read_bytes(),
    }
    for _, stem, _ in STYLES:
        files[f"{stem}.woff2"] = (args.fonts / "woff2" / f"{stem}[wght].woff2").read_bytes()

    folder = args.output / PACKAGE
    folder.mkdir(parents=True, exist_ok=True)
    archive = args.output / f"{PACKAGE}.zip"
    with ZipFile(archive, "w") as output:
        for name, data in sorted(files.items()):
            (folder / name).write_bytes(data)
            info = ZipInfo(name, STAMP)
            info.external_attr = 0o100644 << 16
            output.writestr(info, data, compress_type=ZIP_STORED if name.endswith(".woff2") else ZIP_DEFLATED)
    print(f"Packaged {archive} ({archive.stat().st_size:,} bytes)")
    checksum = f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}"
    print(checksum)
    manifest = args.output / "SHA256SUMS"
    previous = manifest.read_text().splitlines() if manifest.is_file() else []
    # Replacing a web package must not change other packages' checksums.
    lines = [line for line in previous if not line.endswith("  " + archive.name)]
    manifest.write_text("\n".join([*lines, checksum]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
