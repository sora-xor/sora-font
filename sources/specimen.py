"""Bundle the Sora cuneiform tester and its offline assets."""

from base64 import b64encode
from pathlib import Path
from urllib.parse import quote

from metadata import variable_name

DOCS = Path(__file__).resolve().parent.parent / "docs"


def bundle(fonts, license_file, *, cuneiform=True):
    """Return the standalone tester, reading proof and files for the full ZIP."""
    if not cuneiform:
        raise ValueError("This edition includes cuneiform")
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    css = (DOCS / "specimen.css").read_text(encoding="utf-8")
    js = (DOCS / "specimen.js").read_text(encoding="utf-8")
    proof = (DOCS / "proof.html").read_text(encoding="utf-8")
    logo = DOCS / "sora.svg"
    files = {"docs/specimen.css": css.encode(), "docs/specimen.js": js.encode(),
             "docs/proof.html": proof.encode(), "docs/sora.svg": logo}

    # WebKit can block downloads from adjacent file URLs. Embed the download
    # targets in both versions, keeping relative CSS and JS links in the ZIP.
    terms = license_file.read_text(encoding="utf-8")
    license_uri = "data:text/plain;charset=utf-8," + quote(terms)
    if 'download="OFL.txt" href="../OFL.txt"' not in html:
        raise ValueError("Missing license download")
    html = html.replace('href="../OFL.txt"', f'href="{license_uri}"')
    for italic in (False, True):
        name = variable_name(italic) + ".woff2"
        asset = fonts / "woff2" / name
        files["docs/fonts/" + name] = asset
        path = "fonts/" + quote(name)
        link = f'download href="{path}"'
        if link not in html or path not in css or path not in proof:
            raise ValueError(f"Missing webfont reference to {path}")
        uri = "data:font/woff2;base64," + b64encode(asset.read_bytes()).decode()
        html = html.replace(link, f'download="{name}" href="{uri}"')
        css = css.replace(path, uri)
        proof = proof.replace(path, uri)
    files["docs/index.html"] = html.encode()

    notice = '<script type="text/plain" id="license">' + terms + "</script>\n"
    html = html.replace('<link rel="stylesheet" href="specimen.css">', "<style>" + css + "</style>")
    html = html.replace('<script defer src="specimen.js"></script>', "")
    html = html.replace("sora.svg", "data:image/svg+xml;base64," + b64encode(logo.read_bytes()).decode())
    html = html.replace("</body>", notice + "<script>" + js + "</script></body>")
    proof = proof.replace("</body>", notice + "</body>")
    return html, proof, files
