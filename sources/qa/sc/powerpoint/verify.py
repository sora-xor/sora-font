"""Check the saved PowerPoint print and reproduce its copyable PDF.

The spacing corrections apply only to the pinned slide and Quartz print.
The PPTX supplies the exact spelling, spaces and style for every sample.
"""
import argparse
from collections import defaultdict
from ctypes import create_string_buffer
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from unicodedata import normalize
from xml.etree import ElementTree
from zipfile import ZipFile

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject
import pypdfium2 as pdfium
import pypdfium2.raw as raw


ROOT = Path(__file__).resolve().parents[4] / "output/SoraSC-2.100-PowerPoint"
SLIDE = ROOT / "SoraSC-PowerPoint.pptx"
ORIGINAL = ROOT / "PowerPoint-original.pdf"
COPY = ROOT / "SoraSC-PowerPoint-copy.pdf"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, digest):
    data = path.read_bytes()
    check(sha256(data).hexdigest() == digest, f"Unexpected input {path.name}")
    print(path.name, digest)
    return data


def compact(s):
    return "".join(normalize("NFC", s).split())


def read_slide():
    data = pinned(SLIDE, "b11a2104b1964d0b77bedfa92b89964453fce81d60b99802f5fe40ac298fb638")
    with ZipFile(BytesIO(data)) as doc:
        slide = ElementTree.fromstring(doc.read("ppt/slides/slide1.xml"))
    text = []
    faces = defaultdict(str)
    for run in slide.iter(A + "r"):
        props = run.find(A + "rPr")
        check(all(props.find(A + k).get("typeface") == "Sora SC" for k in ("latin", "ea", "cs")),
              "Unexpected PPTX font")
        style = ("Bold" if props.get("b") == "1" else "") + ("Italic" if props.get("i") == "1" else "")
        value = run.findtext(A + "t")
        faces["SoraSC-" + (style or "Regular")] += compact(value)
        text.append(value)
    check(text == (ROOT / "Expected.txt").read_text(encoding="utf-8").splitlines(), "Slide changed")
    # Each label and its adjacent example share one printed line.
    lines = [text[0]] + [text[i] + " " + text[i+1] for i in range(1, 9, 2)] + text[9:]
    return [normalize("NFC", s) for s in lines], faces


def check_fonts(text, expected):
    faces = defaultdict(str)
    for i in range(text.count_chars()):
        char = chr(raw.FPDFText_GetUnicode(text, i))
        if char.isspace():
            continue
        size = raw.FPDFText_GetFontInfo(text, i, None, 0, None)
        check(size, "Missing PDF font")
        buf = create_string_buffer(size)
        raw.FPDFText_GetFontInfo(text, i, buf, size, None)
        faces[buf.value.decode().split("+")[-1]] += char
    # The raw API returns UTF-16 surrogate pairs for the nine rare characters.
    decoded = {k: compact(v.encode("utf-16", "surrogatepass").decode("utf-16"))
               for k, v in faces.items()}
    check(decoded == expected and len(decoded) == 4, "Printed styles do not match the PPTX")
    print("All non-whitespace text matched the requested faces", {k: len(v) for k, v in decoded.items()})


def make_copy(original, expected):
    writer = PdfWriter(clone_from=BytesIO(original))
    page = writer.pages[0]
    data = page.get_contents().get_data()
    blocks = list(re.finditer(rb"\bBT\b.*?\bET\b", data, re.S))
    check(len(blocks) == 43, "Unexpected Quartz output")
    # PowerPoint advances to the next position without emitting these blanks.
    # Append only to the end of a text object, using its style's space glyph.
    spaces = {3: 4, 7: 6, 11: 8, 15: 10}
    spaces.update(dict.fromkeys((19, 21, 22, 23, 24, 26, 27), 12))
    spaces.update(dict.fromkeys(range(33, 42), 14))
    tones = expected[5].split()[-10:]
    for i, block in reversed(list(enumerate(blocks))):
        value = block[0]
        if i in spaces:
            value = value[:-2] + b" /TT%d 1 Tf ( ) Tj ET" % spaces[i]
        if 19 <= i <= 28:
            label = tones[i-19] + (" " if i < 28 else "")
            encoded = label.encode("utf-16-be").hex().encode("ascii")
            value = b"/Span << /ActualText <FEFF" + encoded + b"> >> BDC " + value + b" EMC"
        data = data[:block.start()] + value + data[block.end():]
    stream = DecodedStreamObject()
    stream.set_data(data)
    page.replace_contents(stream.flate_encode())
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def report(data, doc, expected, original=False):
    reader = PdfReader(BytesIO(data))
    check(len(reader.pages) == 1 and reader.metadata.creator == "PowerPoint", "Wrong print")
    page = reader.pages[0]
    for font in page["/Resources"]["/Font"].values():
        check("/FontFile2" in font.get_object()["/FontDescriptor"], "Missing embedded font")
    for engine, text in [("pypdf", page.extract_text()), ("PDFium", doc[0].get_textpage().get_text_bounded())]:
        lines = normalize("NFC", text).splitlines()
        check([compact(s) for s in lines] == [compact(s) for s in expected], f"{engine} content changed")
        differences = [i for i, (a, b) in enumerate(zip(expected, lines), 1) if a != b]
        print("Original" if original else "Copy", engine, "lines with spacing changes", differences)
        check(original or not differences, "Copy still has incorrect spacing")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path, help="Write a verified copy to a new path")
    args = parser.parse_args()
    expected, faces = read_slide()
    original = pinned(ORIGINAL, "4242a9c22a924c54db8a8bc15312ac5285ea55ed2fbcf39a650917cbe1c0cbb9")
    rebuilt = make_copy(original, expected)
    copy = rebuilt if args.write else COPY.read_bytes()
    if not args.write:
        def content(data):
            return PdfReader(BytesIO(data)).pages[0].get_contents().get_data()
        check(content(copy) == content(rebuilt), "Saved proof differs from regenerated content")
    with pdfium.PdfDocument(original) as a, pdfium.PdfDocument(copy) as b:
        check_fonts(a[0].get_textpage(), faces)
        report(original, a, expected, original=True)
        report(copy, b, expected)
        for scale in (1, 2, 4):
            left = a[0].render(scale=scale).to_pil()
            right = b[0].render(scale=scale).to_pil()
            check(left.size == right.size and left.tobytes() == right.tobytes(), "Rendering changed")
            print(f"Identical PDFium render at {72*scale} dpi")
    if args.write:
        with args.write.open("xb") as f:
            f.write(copy)
    print("PASS all seven copy lines and four printed faces")


if __name__ == "__main__":
    main()
