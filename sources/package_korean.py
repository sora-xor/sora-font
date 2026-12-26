"""Package Sora KR and build the single-file and extracted offline testers."""

import argparse
from base64 import b64encode
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from build_korean import KR_VERSION
from check import require
from korean_print import editor, helper
from metadata import variable_name
from package import ROOT, archive
from specimen import DOCS, inline_specimen, read_core

README = f"""Sora KR · 한글 · 漢字
Version {KR_VERSION}

Desktop
Replace any older Sora KR copies before installing this version.
Install both TTF files in the Desktop folder and select Sora KR.
Choose any weight from 100 to 800. Regular is 400 and Bold is 700.
To try it offline without installing it, extract the whole archive.
Open SoraKR.html with the Web folder alongside it.

Web
Use the variable WOFF2 files and SoraKR.css from the Web folder.
Set lang="ko" on the Korean text. For smaller initial downloads, the
separate SoraKR-Web-{KR_VERSION}.zip serves Hanja ranges on demand.

Coverage
11,172 modern Hangul syllables, 357 conjoining jamo, 94 compatibility
jamo and both Hangul tone marks. Also includes 30,289 Hanja code
points covering all 4,888 KS X 1001 entries, 306 variation sequences,
52 half-width Hangul characters, Korean title brackets, enclosed letters,
full-width forms, unit signs, Latin, Cyrillic and the won sign.

Try 訓民正音, 훈민정음, ᄒᆞᄂᆞᆯ and 하늘.
Select Historical Hangul under Glyphs for examples that you can copy.
In an app with OpenType Hangul shaping, ᄒᆞᆫ (U+1112 U+119E U+11AB)
forms a single block. The compatibility letters ㅎㆍㄴ remain separate.
Use fallback for rare Hanja outside this repertoire.

Searchable PDFs
Sora KR preserves the identity of historical jamo and keeps tone marks
after the syllable in reading order. Test ᄒᆞᆫ글, ᄆᆞᆯ〯 and 大韓民國 in
your reader. PDF writers choose which Unicode mappings to include.

For exact spelling, including different ways to type the same block,
use a UTF-8 text file and the included exporter. Run these commands
from the extracted folder with Python 3.12 in a virtual environment.

  python -m pip install -r PDF/requirements.txt
  python PDF/export_korean_pdf.py input.txt output.pdf

Use --italic, --weight 625 or --size 16 to change the typesetting.
The exporter widens the page for long lines. Use --fit-a4 to reduce the
text size instead. It expands tabs and stops on missing glyphs.

Open Web/SoraKR-Print.html in Chrome and choose Print, then Save as PDF.
Turn off headers and footers. Consecutive blank rows between paragraphs
copy with the text. Download PDF also works offline. Leave Fit to A4 off
for wider pages or turn it on for fixed A4 sheets with smaller type.
Choose Other PDF readers for ordinary spaces without separators. If a
reader trims the page selection, choose Download PDF in this mode and
copy the full passage from the note on the first page.
For other sites, add this beside the stylesheet link.

  <script defer src="SoraKR-print.js"></script>

Use the same directory as SoraKR.css for both URLs. The script works
locally. It embeds the Hangul at your chosen weight so that PDFKit
preserves spaces when you copy long passages. Use data-sora-kr-lines="auto"
on one plain-text article for a wider PDF or "a4" to fit the lines to A4.

For older tagged browser PDFs with blank jamo, use this command.

  python PDF/repair_korean_pdf.py browser.pdf repaired.pdf

This works on Sora KR Type 3 text with the original Hangul in ActualText.
It cannot reconstruct untagged text or images. Existing reader-inferred
spaces or line breaks can remain. Keep the original text and PDF.

The historical Hangul and Hanja include forms and positional rules
adapted from Noto Sans CJK KR 2.004. See OFL.txt for attribution.
SIL Open Font License 1.1
https://github.com/sora-xor/sora-font
"""

# The two full webfonts account for nearly all of the standalone HTML.
# Reuse each CSS payload on download instead of embedding a second copy.
DOWNLOADS = r"""
for (const rule of document.styleSheets[0].cssRules) {
  if (rule.type !== CSSRule.FONT_FACE_RULE) continue;
  const style = rule.style.fontStyle || "normal";
  const link = document.querySelector('a[data-style="' + style + '"]');
  link.addEventListener("click", () => {
    const raw = atob(rule.style.src.match(/base64,([A-Za-z0-9+/=]+)/)[1]);
    const bytes = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
    link.href = URL.createObjectURL(new Blob([bytes], {type: "font/woff2"}));
  }, {once: true});
}
"""


def stylesheet():
    css = ""
    for italic in (False, True):
        name = variable_name(italic, korean=True) + ".woff2"
        css += f"""@font-face {{
  font-family: "Sora KR";
  src: url("{name}") format("woff2");
  font-weight: 100 800;
"""
        if italic:
            css += "  font-style: italic;\n"
        css += "  font-display: swap;\n}\n"
    return css + ':lang(ko) { font-family: "Sora KR", sans-serif; }\n'


def specimen(terms, *, embed_from=None, script=None):
    """Render the same tester with relative URLs in the ZIP or embedded fonts."""
    html = read_core("index.html", korean=True)
    css = read_core("specimen.css", korean=True)
    js = read_core("specimen.js", korean=True)
    html = html.replace('<html lang="en">', '<html lang="en" data-sample="ko">')
    html = re.sub(r'<meta name="description" .*?>',
                  '<meta name="description" content="Try Sora in modern and historical Hangul, '
                  'Hanja, Latin and Cyrillic with eight weights and italics.">', html)
    html = re.sub(r'<title>.*?</title>', '<title>Sora · 한글 · 漢字</title>', html)
    html = re.sub(r'<span id="counter">.*?</span>', '<span id="counter">01 / 16</span>', html)
    html = re.sub(r'(<section id="styles"[^>]*>.*?<p>).*?</p>',
                  r'\1Compare the o in Sora with ㅇ in 강 and the historical letter ㆁ. '
                  'Try ᄒᆞᆫ글, 한글 and 漢字 in any of the eight weights, upright or italic.</p>',
                  html, count=1, flags=re.S)

    # The tester measures text using the CSS alias Sora, including in canvas.
    # Point that alias at Sora KR and use the actual family name in the UI.
    sources = {}
    for italic in (False, True):
        original = "fonts/" + quote(variable_name(italic) + ".woff2")
        name = variable_name(italic, korean=True) + ".woff2"
        path = "Web/" + quote(name)
        style = "italic" if italic else "normal"
        anchor = f'download href="{original}"'
        require(anchor in html and css.count(original) == 1, f"Missing specimen reference to {original}")
        css = css.replace(original, path)
        if embed_from:
            sources[path] = embed_from / "woff2" / name
            target = f'data-style="{style}" href="#download"'
        else:
            target = f'href="{path}"'
        html = html.replace(anchor, f'download="{name}" {target}')
    html = re.sub(r"\bSora\b", "Sora KR", html)
    html = html.replace('value="Sora KR"', 'lang="ko" value="Sora 한글"')
    require('data-sample="ko"' in html and 'data-lang="ko"' in html and 'ᄒᆞᆫ' in js and '訓民正音' in js,
            "Incomplete Korean specimen")
    if embed_from:
        js += DOWNLOADS + "\n" + script.decode("utf-8")
    else:
        html = html.replace("</head>", '<script defer src="Web/SoraKR-print.js"></script>\n</head>')
    page = inline_specimen(html, css, js, terms).encode()
    for path, asset in sources.items():
        require(page.count(path.encode()) == 1, f"Expected one embedded copy of {asset}")
        page = page.replace(path.encode(), b"data:font/woff2;base64," + b64encode(asset.read_bytes()))
    return page


def package(fonts, output, proof=None):
    script = helper(fonts / "variable")
    entries = {"Web/SoraKR-print.js": script, "Web/SoraKR-Print.html": editor(fonts / "variable"),
               "README.txt": README.encode(), "Sora KR.png": DOCS / "sora-kr.png",
               "Web/SoraKR.css": stylesheet().encode(),
               "PDF/requirements.txt": ROOT / "requirements-korean-pdf.txt"}
    for tool in ("export_korean_pdf.py", "repair_korean_pdf.py"):
        entries[f"PDF/{tool}"] = ROOT / "sources" / tool
    if proof:
        entries["PDF/SoraKR-Hangul.pdf"] = proof
    credits = None
    for italic in (False, True):
        name = variable_name(italic, korean=True)
        for folder, extension, target in (("variable", ".ttf", "Desktop"), ("woff2", ".woff2", "Web")):
            path = fonts / folder / (name + extension)
            with TTFont(path, lazy=True) as font:
                names = font["name"]
                require(names.getDebugName(1) == "Sora KR", f"Unexpected family in {path}")
                require(names.getDebugName(5) == "Version " + KR_VERSION, f"Unexpected version in {path}")
                require(bool(font["head"].macStyle & 2) == italic, f"Unexpected style in {path}")
                credits = credits or names.getDebugName(0) or ""
                require("Sora Project Authors" in credits and "Adobe" in credits and names.getDebugName(0) == credits,
                        f"Missing or inconsistent Sora KR credits in {path}")
            entries[f"{target}/{path.name}"] = path

    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    notice = credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]
    entries["OFL.txt"] = notice.encode()
    entries["SoraKR.html"] = specimen(notice)

    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as folder:
        page = Path(folder) / "SoraKR.html"
        page.write_bytes(specimen(notice, embed_from=fonts, script=script))
        printable = Path(folder) / "SoraKR-Print.html"
        printable.write_bytes(editor(fonts / "variable", script=script, notice=notice))
        path = Path(folder) / f"SoraKR-{KR_VERSION}.zip"
        archive(path, entries)
        with ZipFile(path) as release:
            require(release.testzip() is None, "Invalid Korean archive")
        path.replace(output / path.name)
        page.replace(output / page.name)
        printable.replace(output / printable.name)
        (output / "SoraKR-print.js").write_bytes(script)
        print(f"Created {output / path.name} and {output / page.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--proof", type=Path, help="Include a selectable Sora KR PDF proof")
    args = parser.parse_args()
    package(args.fonts, args.output, args.proof)
