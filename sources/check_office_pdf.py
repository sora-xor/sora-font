"""Verify the Word and PowerPoint PDFs from check_office_windows.ps1."""

import argparse
import re
from io import BytesIO
from pathlib import Path

from fontTools.ttLib import TTFont
from pypdf import PdfReader


FAMILIES = ("Thin", "ExtraLight", "Light", "Medium")
STYLES = ("Regular", "Italic", "Bold", "Bold Italic")
SAMPLE = "Wide windows, Wi-Fi, Illinois, willow, 1111"
STROKES = "wWiIl"
ROOT = Path(__file__).resolve().parent.parent


def signature(font, name):
    """Compare simple outlines independent of subset glyph IDs or hint bytes."""
    glyph = font["glyf"][name]
    if glyph.numberOfContours <= 0:
        return None
    return (tuple(glyph.endPtsOfContours), tuple(glyph.coordinates),
            bytes(flag & 1 for flag in glyph.flags))


def compact(text):
    return "".join(text.split())


def face_name(name):
    # Office can write either PostScript or Windows full names. A regular
    # face can omit the role. Ignore only PDF subset tags and name separators.
    name = re.sub(r"^/?(?:[A-Z]{6}\+)?", "", str(name))
    return compact(name.replace("-", "")).casefold()


def check_page(page, reference, family, style):
    expected = face_name(family + style)
    allowed = {expected}
    if style == "Regular":
        allowed.add(face_name(family))
    used = {}

    def visit(text, _matrix, _text_matrix, font, _size):
        if not text.strip():
            return
        if font is None:
            raise ValueError("text uses an unidentified font")
        base = font["/BaseFont"]
        if face_name(base) not in allowed:
            raise ValueError(f"unexpected font {base} on text {text[:32]!r}")
        descendant = font["/DescendantFonts"][0].get_object() if "/DescendantFonts" in font else font
        descriptor = descendant["/FontDescriptor"]
        if face_name(descriptor["/FontName"]) not in allowed:
            raise ValueError(f"wrong embedded font descriptor {descriptor['/FontName']}")
        if "/FontFile2" not in descriptor:
            raise ValueError(f"no embedded TrueType font for {base}")
        stream = descriptor["/FontFile2"]
        used[id(stream)] = stream

    text = compact(page.extract_text(visitor_text=visit))
    for line in (f"{family} / {style}", "AV To WA Yo 0123456789"):
        if compact(line) not in text:
            raise ValueError(f"missing or incorrect text {line!r}")
    if text.count(compact(SAMPLE)) != 2:
        raise ValueError("the two copies of the sample did not survive PDF export as searchable text")

    # Office can split a face into multiple font subsets. Only consider those
    # actually used to paint text on this page, never the entire resource list.
    with TTFont(reference) as source:
        cmap = source.getBestCmap()
        missing = {ch: signature(source, cmap[ord(ch)]) for ch in STROKES}
        for stream in used.values():
            with TTFont(BytesIO(stream.get_data())) as embedded:
                if embedded["head"].unitsPerEm != source["head"].unitsPerEm:
                    raise ValueError("unexpected units per em in the embedded face")
                shapes = {signature(embedded, name) for name in embedded.getGlyphOrder()}
                missing = {ch: outline for ch, outline in missing.items() if outline not in shapes}
        if missing:
            raise ValueError(f"missing or mismatched embedded outlines for {', '.join(missing)}")


def verify(path, fonts):
    cases = [(f"Sora {weight} Office", style) for weight in FAMILIES for style in STYLES]
    with path.open("rb") as file:
        pdf = PdfReader(file)
        if len(pdf.pages) != len(cases):
            raise ValueError(f"{path} has {len(pdf.pages)} pages, expected {len(cases)}")
        for number, (page, (family, style)) in enumerate(zip(pdf.pages, cases), 1):
            reference = fonts / family / (f"{family}-{style}".replace(" ", "") + ".ttf")
            try:
                check_page(page, reference, family, style)
            except Exception as error:
                raise ValueError(f"{path}, page {number}, {family} {style}: {error}") from error
    print(f"PASS {path} (16 pages, all face names, sample text and {STROKES} outlines)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdfs", type=Path, nargs="+", help="one or more native Office PDF exports")
    parser.add_argument("--fonts", type=Path, default=ROOT / "dist" / "Office",
                        help="directory containing the four unzipped Office family folders")
    args = parser.parse_args()
    for path in args.pdfs:
        verify(path, args.fonts)


if __name__ == "__main__":
    main()
