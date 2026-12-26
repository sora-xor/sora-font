"""Check the saved Sora SC 2.100 Word for Mac prints and their copyable proof."""
import ctypes
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
from unicodedata import normalize
from xml.etree import ElementTree
from zipfile import ZipFile

from pypdf import PdfReader
import pypdfium2 as pdfium
import pypdfium2.raw as raw


ROOT = Path(__file__).resolve().parents[4] / "output/SoraSC-2.100-Word"
FACES = {"SoraSC-" + style for style in ("Regular", "Italic", "Bold", "BoldItalic")}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def lines(s):
    # Word prints a blank at the paragraph end. Preserve all internal spaces.
    return [normalize("NFC", line.rstrip(" ")) for line in s.splitlines()]


def get_source(folder, name, mode):
    with ZipFile(folder / name) as doc:
        root = ElementTree.fromstring(doc.read("word/document.xml"))
        settings = ElementTree.fromstring(doc.read("word/settings.xml"))
    modes = [e.get(W + "val") for e in settings.iter(W + "compatSetting")
             if e.get(W + "name") == "compatibilityMode"]
    check(modes == [mode], "Unexpected Word compatibility mode")
    for r in root.iter(W + "r"):
        font = r.find(W + "rPr/" + W + "rFonts")
        check(font is not None and all(font.get(W + key) == "Sora SC"
                                      for key in ("ascii", "hAnsi", "eastAsia", "cs")),
              "Unexpected typeface in DOCX")
    paragraphs = ["".join(t.text or "" for t in p.iter(W + "t")) for p in root.iter(W + "p")]
    check(paragraphs == (folder / "Expected.txt").read_text(encoding="utf-8").splitlines(),
          "Source text differs from the DOCX")
    return lines("\n".join(paragraphs))


def inspect_fonts(text):
    counts = Counter()
    for i in range(text.count_chars()):
        c = chr(raw.FPDFText_GetUnicode(text, i))
        if c.isspace():
            continue
        size = raw.FPDFText_GetFontInfo(text, i, None, 0, None)
        check(size, f"No font information for {c!r}")
        buf = ctypes.create_string_buffer(size)
        raw.FPDFText_GetFontInfo(text, i, buf, size, None)
        face = buf.value.decode().split("+")[-1]
        check(face in FACES, f"Unexpected font {face} for {c!r}")
        counts[face] += 1
    check(set(counts) == FACES, "Missing style")
    print("PDFium non-whitespace characters by face", dict(counts))


def verify(path, expected, *, tagged=False):
    pdf = PdfReader(path)
    check(len(pdf.pages) == 1 and pdf.metadata.creator == "Word", "Expected a one-page Word print")
    page = pdf.pages[0]
    if not tagged:
        for obj in page["/Resources"]["/Font"].values():
            font = obj.get_object()
            if "SoraSC-" in font["/BaseFont"]:
                check("/FontFile2" in font["/FontDescriptor"], "Missing TrueType embedding")
    print(path.relative_to(ROOT), sha256(path.read_bytes()).hexdigest())
    extracted = lines(page.extract_text())
    check(extracted == expected, "pypdf copy mismatch")
    with pdfium.PdfDocument(str(path)) as doc:
        text = doc[0].get_textpage()
        if not tagged:
            inspect_fonts(text)
        actual = lines(text.get_text_bounded())
    check(len(actual) == len(expected), "Unexpected PDFium line count")
    different = []
    for number, (a, b) in enumerate(zip(expected, actual), 1):
        check(a.replace(" ", "") == b.replace(" ", ""), f"Text mismatch on line {number}")
        if a != b:
            different.append(number)
    print("Lines", len(expected), "pypdf mismatches 0, PDFium internal spacing differences", different)
    if tagged:
        check(not different, "Copy proof still has spacing differences")
    return page.get_contents().get_data()


def main():
    compat = ROOT / "compatibility"
    verify(compat / "Word-original.pdf", get_source(compat, "SoraSC-Compatibility.docx", "14"))
    expected = get_source(ROOT, "SoraSC-Word.docx", "15")
    original = ROOT / "Word-original.pdf"
    tagged = ROOT / "SoraSC-Word-copy.pdf"
    first = verify(original, expected)
    second = verify(tagged, expected, tagged=True)
    stripped, count = re.subn(rb"/Span << /ActualText <FEFF[0-9a-f]+> >> BDC (BT\b.*?\bET) EMC",
                              rb"\1", second, flags=re.S)
    check(count == 30 and stripped == first, "Unexpected drawing changes")
    with pdfium.PdfDocument(str(original)) as a, pdfium.PdfDocument(str(tagged)) as b:
        for scale in (1, 2, 4):
            left = a[0].render(scale=scale).to_pil()
            right = b[0].render(scale=scale).to_pil()
            check(left.size == right.size and left.tobytes() == right.tobytes(), "Rendering changed")
            print(f"Identical PDFium render at {72 * scale} dpi")
    print("PASS 30 marked letters, all visible text unchanged")


if __name__ == "__main__":
    main()
