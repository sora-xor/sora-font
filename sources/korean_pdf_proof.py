"""Build a one-page selectable Sora KR proof using the production PDF exporter."""

import argparse
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from build_korean import KR_VERSION
from export_korean_pdf import KoreanFont, desktop


def proof(fonts, output):
    regular = KoreanFont(fonts / "SoraKR[wght].ttf")
    bold = KoreanFont(fonts / "SoraKR[wght].ttf", 700, "KB")
    italic = KoreanFont(fonts / "SoraKR-Italic[wght].ttf", 500, "KI")
    width, height = A4
    red, ink, gray, paper = "#DB2638", "#201A20", "#625D62", "#FFFCF8"
    margin = 41
    page = Canvas(str(output), pagesize=A4, pageCompression=1, invariant=1, lang="ko")
    page.setTitle(f"Sora KR {KR_VERSION} · 옛한글")
    page.setAuthor("Sora KR")
    page.setFillColor(HexColor(paper))
    page.rect(0, 0, width, height, stroke=0, fill=1)
    page.setFillColor(HexColor(red))
    page.rect(0, height - 258, width, 258, stroke=0, fill=1)

    def run(text, top, size, face=regular, color=ink, *, x=margin, right=False):
        pairs = list(face.clusters(text))
        length = sum(w for _, w in pairs) * size / 1000
        if right:
            x = width - margin - length
        if x < margin - .01 or x + length > width - margin + .01:
            raise ValueError(f"Line too wide for proof: {text}")
        page.setFillColor(HexColor(color))
        face.show(page, [cid for cid, _ in pairs], x, height - top, size)

    def rule(top, color="#D8D1CC"):
        page.setStrokeColor(HexColor(color))
        page.setLineWidth(.6)
        page.line(margin, height - top, width - margin, height - top)

    run("Sora KR", 47, 22, bold, paper)
    run("Historical Hangul    /    옛한글", 45, 12, regular, paper, right=True)
    rule(67, "#F57B81")
    run("ᄒᆞᆫ글", 182, 105, bold, paper)
    run("한글", 182, 105, regular, paper, right=True)
    run("Old Hangul", 227, 11, regular, paper)
    run("Modern Hangul", 227, 11, regular, paper, right=True)

    run("01    Araea", 298, 12, bold, red)
    run("ᄒᆞᆫ글 ᄒᆞᄂᆞᆯ ᄉᆞᄅᆞᆷ ᄆᆞᆯ", 350, 37)
    run("Copy ᄒᆞᆫ to recover three letters in order     U+1112   U+119E   U+11AB", 382, 11, regular, gray)
    rule(407)

    run("02    Tone marks", 439, 12, bold, red)
    run("ᄆᆞᆯ〮 ᄆᆞᆯ〯   나랏〮말〯ᄊᆞ미", 491, 37)
    run("The dots sit to the left. In the copied text, U+302E or U+302F follows the block.", 523, 11, regular, gray)
    rule(548)

    run("03    Extended jamo", 580, 12, bold, red)
    run("ꥵᅨ ᄤᅨ ᄐᆋᇫ ᄽᅡᆶ ᅀᆎᆶ ꥠힰퟋ", 631, 37, italic)
    rule(666)

    run("04    Hangul and Hanja", 698, 12, bold, red)
    run("훈민정음 訓民正音   대한민국 大韓民國", 745, 27)
    rule(783)
    run(f"Sora KR    /    {KR_VERSION}", 810, 10, bold, red)
    run("Select a line and paste it into a Unicode text editor.", 810, 10, regular, gray, right=True)
    for face in regular, bold, italic:
        face.embed(page)
    page.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=desktop(), help="TTF folder")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    proof(args.fonts, args.output)
