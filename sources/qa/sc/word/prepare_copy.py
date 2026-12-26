"""Add ActualText to standalone Sora SC nasal tones in simple Word for Mac prints.

Leave the input intact. Write a separate PDF only if both readers agree on
the lines, including internal spaces, and PDFium renders the same pixels.
"""
import argparse
from io import BytesIO
from pathlib import Path
import re
from unicodedata import normalize

import pypdfium2 as pdfium
from pypdf import PageObject, PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject


TONES = set("M̄ Ḿ M̌ M̀ N̄ m̄ ḿ m̌ m̀ n̄".split())
TEXT = re.compile(rb"\bBT\b.*?\bET\b", re.S)


def lines(text):
    return [normalize("NFC", s.rstrip(" ")) for s in text.splitlines()]


def add_labels(page):
    stream = page.get_contents()
    data = stream.get_data()
    ops = stream.operations
    if any(op in {b"BDC", b"BMC", b"EMC", b"INLINE IMAGE", b"Do"} for _, op in ops):
        raise ValueError("Expected a simple, untagged Word print")
    blocks = list(TEXT.finditer(data))
    if len(blocks) != sum(op == b"BT" for _, op in ops):
        raise ValueError("Ambiguous text boundaries")

    fonts = page["/Resources"]["/Font"]
    scratch = PageObject.create_blank_page(width=612, height=792)
    scratch[NameObject("/Resources")] = page["/Resources"]
    changes = []
    for block in blocks:
        body = DecodedStreamObject()
        body.set_data(block[0])
        scratch[NameObject("/Contents")] = body
        commands = scratch.get_contents().operations
        if any(op not in {b"BT", b"ET", b"Tm", b"Td", b"Tc", b"Tf", b"Tj"} for _, op in commands):
            continue
        used = [fonts[args[0]]["/BaseFont"].split("+")[-1] for args, op in commands if op == b"Tf"]
        if not used or any(not name.lstrip("/").startswith("SoraSC-") for name in used):
            continue
        cluster = normalize("NFC", scratch.extract_text())
        if cluster in TONES:
            value = cluster.encode("utf-16-be").hex().encode("ascii")
            label = b"/Span << /ActualText <FEFF" + value + b"> >> BDC "
            changes.append((block.start(), block.end(), label + block[0] + b" EMC"))

    for start, end, label in reversed(changes):
        data = data[:start] + label + data[end:]
    if changes:
        replacement = DecodedStreamObject()
        replacement.set_data(data)
        page.replace_contents(replacement.flate_encode())
    return len(changes)


def prepare(source, dest):
    if dest.exists():
        raise FileExistsError(dest)
    original = source.read_bytes()
    reader = PdfReader(BytesIO(original))
    if (reader.is_encrypted or not reader.metadata or reader.metadata.creator != "Word"
            or "Quartz" not in (reader.metadata.producer or "")
            or any(k in reader.root_object for k in ("/AcroForm", "/Perms", "/StructTreeRoot"))):
        raise ValueError("Expected an unencrypted, unsigned, untagged Word for Mac print")
    writer = PdfWriter(clone_from=reader)
    count = sum(add_labels(p) for p in writer.pages)
    if not count:
        raise ValueError("No supported Sora SC nasal tones found")
    output = BytesIO()
    writer.write(output)
    result = output.getvalue()
    after = PdfReader(BytesIO(result))
    with pdfium.PdfDocument(original) as a, pdfium.PdfDocument(result) as b:
        for i, page in enumerate(reader.pages):
            expected = lines(page.extract_text())
            if (lines(after.pages[i].extract_text()) != expected
                    or lines(b[i].get_textpage().get_text_bounded()) != expected):
                raise ValueError(f"Readers disagree on page {i + 1}")
            left = a[i].render(scale=2).to_pil()
            right = b[i].render(scale=2).to_pil()
            if left.size != right.size or left.tobytes() != right.tobytes():
                raise ValueError(f"Rendering changed on page {i + 1}")
    with dest.open("xb") as f:
        f.write(result)
    print(f"Labelled {count} tone clusters. Both readers agree and page pixels match.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    prepare(args.source, args.dest)
