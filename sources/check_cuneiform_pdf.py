"""Check the Gilgamesh proof for text loss and font substitution in print."""

import argparse
from html.parser import HTMLParser
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent


class Reading(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = []
        self.in_cell = False

    def handle_starttag(self, tag, attrs):
        if tag == "td":
            self.cells.append("")
            self.in_cell = True

    def handle_endtag(self, tag):
        if tag == "td":
            self.in_cell = False

    def handle_data(self, data):
        if self.in_cell:
            self.cells[-1] += data


def check_pdf(path):
    reader = PdfReader(path)
    if len(reader.pages) != 1 or "/StructTreeRoot" not in reader.root_object:
        raise ValueError("Expected one tagged page")
    page = reader.pages[0]
    names = set()
    for ref in page["/Resources"]["/Font"].values():
        font = ref.get_object()
        names.add(font["/BaseFont"].split("+")[-1].lstrip("/"))
        descriptor = font["/DescendantFonts"][0].get_object()["/FontDescriptor"]
        if "/FontFile2" not in descriptor or "/ToUnicode" not in font:
            raise ValueError(f"Missing embedded font or Unicode mapping for {font['/BaseFont']}")
    if names != {"Sora-Regular", "Sora-Medium", "Sora-SemiBold"}:
        raise ValueError(f"Unexpected typefaces in the proof: {names}")
    source = Reading()
    source.feed((ROOT / "docs/gilgamesh.html").read_text(encoding="utf-8"))
    if len(source.cells) != 16:
        raise ValueError("Expected eight Akkadian and English pairs")
    text = " ".join(page.extract_text().split())
    for i, cell in enumerate(source.cells):
        _, match, text = text.partition(" ".join(cell.split()))
        if not match:
            raise ValueError(f"Missing or corrupted text in line {i // 2 + 1}: {cell}")
    print("Verified one tagged page, three embedded Sora fonts and all eight bilingual lines.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, nargs="?", default=ROOT / "output/pdf/Gilgamesh-Sora.pdf")
    check_pdf(parser.parse_args().pdf)
