"""Print Sora SC with Chromium and compare the copied Unicode text exactly."""

import argparse
from io import BytesIO
import os
from pathlib import Path

import pypdfium2 as pdfium
from playwright.sync_api import sync_playwright
from pypdf import PdfReader


STYLES = ("normal", "italic")
WEIGHTS = (100, 200, 300, 400, 500, 550, 600, 700, 800)
# U+2026 and U+22EF must remain distinct. Keep combining tones, spacing
# and the sequence of Chinese words intact, without Unicode normalization.
SAMPLE = "山中日出……天空⋯⋯汉字 M̄ Ḿ M̌ M̀ N̄ m̄ ḿ m̌ m̀ n̄ 早上好！"
ROWS = [(style, w, f"{w} {SAMPLE}") for style in STYLES for w in WEIGHTS]


def print_sample(browser, folder, extension):
    assets = {
        f"/{style}.{extension}": folder / f"SoraSC{suffix}[wght].{extension}"
        for style, suffix in zip(STYLES, ("", "-Italic"))
    }
    css = "".join(
        f'@font-face{{font-family:"Sora SC";font-weight:100 800;font-style:{style};'
        f'src:url("/{style}.{extension}")}}' for style in STYLES
    )
    lines = "".join(
        f'<div style="font-style:{style};font-weight:{weight}">{text}</div>'
        for style, weight, text in ROWS
    )
    html = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <style>{css}
    @page {{size: 850px 1050px; margin: 20px}}
    body {{font:25px/2 "Sora SC"; font-synthesis:none; white-space:pre}}
    </style><body>{lines}</body></html>"""
    page = browser.new_page()
    try:
        page.set_default_timeout(120000)
        # The document and both fonts are served locally without network I/O.
        origin = "http://127.0.0.1"

        def serve(route):
            url = route.request.url
            if url == origin + "/":
                route.fulfill(body=html, content_type="text/html; charset=utf-8")
            elif url.startswith(origin) and url[len(origin):] in assets:
                route.fulfill(path=assets[url[len(origin):]], content_type=f"font/{extension}")
            else:
                route.abort()

        page.route("**/*", serve)
        page.goto(origin + "/")
        page.evaluate("document.fonts.ready")
        session = page.context.new_cdp_session(page)
        session.send("DOM.enable")
        session.send("CSS.enable")
        root = session.send("DOM.getDocument")["root"]["nodeId"]
        nodes = session.send("DOM.querySelectorAll", {"nodeId": root, "selector": "div"})["nodeIds"]
        for node, (style, weight, _) in zip(nodes, ROWS, strict=True):
            fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            if not fonts or any(not f["isCustomFont"] or f["familyName"] != "Sora SC"
                                or ("Italic" in f["postScriptName"]) != (style == "italic") for f in fonts):
                raise ValueError(f"Unexpected font at {style} {weight}: {fonts}")
        return page.pdf(prefer_css_page_size=True, tagged=True)
    finally:
        page.close()


def check_text(engine, text):
    lines = text.splitlines()
    if len(lines) != len(ROWS):
        raise ValueError(f"{engine} extracted {len(lines)} lines instead of {len(ROWS)}")
    for (style, weight, expected), line in zip(ROWS, lines):
        if line != expected:
            raise ValueError(f"{engine}, {style} {weight}: {line!r} != {expected!r}")


def verify(data):
    reader = PdfReader(BytesIO(data))
    if len(reader.pages) != 1:
        raise ValueError("Expected one page")
    check_text("pypdf", reader.pages[0].extract_text())
    with pdfium.PdfDocument(data) as doc:
        page = doc[0]
        check_text("PDFium", page.get_textpage().get_text_bounded())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=Path("fonts"))
    parser.add_argument("--format", choices=["ttf", "woff2"], help="Check just one format")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM"), timeout=120000)
        for extension, folder in (("ttf", "variable"), ("woff2", "woff2")):
            if args.format and args.format != extension:
                continue
            verify(print_sample(browser, args.fonts / folder, extension))
            print(f"{extension} passed in Chromium {browser.version}, {len(ROWS)} rows in pypdf and PDFium")
        browser.close()
