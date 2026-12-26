"""Check the ink on eight single-line Sora TC proof pages using PDFium.

Use alongside check_tc_word_pdf.py for independent outline checks.
A reference copy keeps glyph codes and positions but removes paint and clip state.
It can show text that was white, transparent, clipped, or covered in the original.
No input or VM file is modified. Optional preview is cropped to the proof lines.
"""
import argparse
from contextlib import closing
from io import BytesIO
import json
from math import ceil, floor, isfinite
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageOps
import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ByteStringObject, DecodedStreamObject

CASES = Path(__file__).resolve().with_name("tc_word_cases.json")
SCALE = 4  # 288 dpi
KEEP = set(b"q Q cm BT ET Tc Tw Tz TL Tf Ts Td TD Tm T* Tj TJ ' \"".split())
SHOW = {b"Tj", b"TJ", b"'", b'"'}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def reference(data):
    """Repaint text alone with PDF default black fill on a fresh graphics state."""
    document = PdfReader(BytesIO(data))
    require(len(document.pages) == 8, "expected 8 PDF pages")
    out = PdfWriter()
    for number, page in enumerate(document.pages, 1):
        require(not page.rotation and float(page.get("/UserUnit", 1)) == 1,
                f"page {number} requires an unrotated 1:1 coordinate system")
        stream = page.get_contents()
        require(stream is not None, f"page {number} is empty")
        ops = []
        for args, op in stream.operations:
            if op == b"Do":
                obj = page["/Resources"]["/XObject"][args[0]]
                require(obj["/Subtype"] != "/Form", f"page {number} contains a nested PDF form")
            if op == b"gs":
                gs = page["/Resources"]["/ExtGState"][args[0]]
                require("/Font" not in gs, f"page {number} has an indirect font selection")
            if op not in KEEP:
                continue
            if op in SHOW:
                # Retain the original subset codes even for strings parsed as Unicode.
                sequence = args[0] if op == b"TJ" else args
                for i, token in enumerate(sequence):
                    if isinstance(token, (str, bytes)):
                        sequence[i] = ByteStringObject(token.original_bytes)
            ops.append((args, op))
        stream.operations = ops
        fresh = DecodedStreamObject()
        fresh.set_data(stream.get_data())
        copy = out.add_page(page, excluded_keys=("/Annots", "/Contents"))
        copy.replace_contents(fresh)
    buffer = BytesIO()
    out.write(buffer)
    return buffer.getvalue()


def characters(textpage):
    """Collapse a surrogate pair sharing one ink rectangle into one scalar."""
    i = 0
    while i < textpage.count_chars():
        cp = pdfium.raw.FPDFText_GetUnicode(textpage, i)
        box = textpage.get_charbox(i)
        i += 1
        if 0xD800 <= cp <= 0xDBFF:
            require(i < textpage.count_chars(), "incomplete supplementary pair")
            low = pdfium.raw.FPDFText_GetUnicode(textpage, i)
            require(0xDC00 <= low <= 0xDFFF and box == textpage.get_charbox(i),
                    "invalid supplementary pair or split ink rectangle")
            cp = 0x10000 + ((cp - 0xD800) << 10) + low - 0xDC00
            i += 1
        require(0 < cp <= 0x10FFFF and not 0xD800 <= cp <= 0xDFFF, "unmapped character")
        if not chr(cp).isspace():
            yield chr(cp), box


def raster(page):
    bitmap = page.render(scale=SCALE, grayscale=True, draw_annots=True)
    try:
        return bitmap.to_pil().copy()
    finally:
        bitmap.close()


def check_page(actual, nominal, case, preview):
    expected = "".join(case["Text"].split())
    require(actual.get_bbox() == nominal.get_bbox(), "reference bounds changed")
    left, bottom, right, top = nominal.get_bbox()
    require(0 < right - left <= 1100 and 0 < top - bottom <= 1100, "unexpected page size")
    with closing(nominal.get_textpage()) as text:
        chars = list(characters(text))
    require("".join(ch for ch, _ in chars) == expected,
            "PDFium did not find the expected text in the unclipped reference")
    image, reference_image = raster(actual), raster(nominal)
    require(image.size == reference_image.size, "reference image size changed")
    difference = ImageChops.difference(image, reference_image)
    ink = ImageOps.invert(reference_image)
    previous = None
    for n, (ch, box) in enumerate(chars, 1):
        label = f"glyph {n} U+{ord(ch):04X}"
        x0, y0, x1, y1 = box
        require(all(map(isfinite, box)) and left <= x0 < x1 <= right and bottom <= y0 < y1 <= top,
                f"{label} falls outside the printable page")
        require(previous is None or x0 > previous, f"{label} is not in reading order")
        previous = x0
        # Use the tight glyph bounds and allow for rasterizer hinting at each edge.
        bounds = (max(0, floor((x0-left)*SCALE)-1), max(0, floor((top-y1)*SCALE)-1),
                  min(image.width, ceil((x1-left)*SCALE)+1), min(image.height, ceil((top-y0)*SCALE)+1))
        dark = ink.crop(bounds)
        require(sum(dark.histogram()[128:]) >= 8, f"{label} has no substantial reference ink")
        loss = difference.crop(bounds)
        require(loss.getextrema()[1] < 48, f"{label} has missing, obscured or clipped ink")
    require(difference.getextrema()[1] < 48, "unexpected ink change outside measured character boxes")
    if preview is not None:
        box = ink.getbbox()
        preview.append(ImageOps.expand(image.crop(box), 18, fill=255))
    return len(chars)


def verify(data, cases, preview=None):
    require(len(cases) == 8, "expected 8 proof cases")
    samples = [] if preview else None
    total = 0
    with pdfium.PdfDocument(data) as actual, pdfium.PdfDocument(reference(data)) as nominal:
        require(len(actual) == len(nominal) == 8, "expected 8 pages")
        for idx, case in enumerate(cases):
            try:
                with closing(actual[idx]) as page, closing(nominal[idx]) as ref:
                    total += check_page(page, ref, case, samples)
            except Exception as exc:
                raise ValueError(f"page {idx+1}, {case['File']}: {exc}") from exc
    require(total == 132, f"expected 132 visible glyphs, found {total}")
    if samples:
        contact = Image.new("L", (max(p.width for p in samples), sum(p.height for p in samples)), 255)
        y = 0
        for p in samples:
            contact.paste(p, (0, y))
            y += p.height
        with Path(preview).open("xb") as out:
            contact.save(out, format="PNG")
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--cases", type=Path, default=CASES)
    parser.add_argument("--preview", type=Path, help="Optional new PNG containing all eight rendered proof lines")
    args = parser.parse_args()
    try:
        count = verify(args.pdf.read_bytes(), json.loads(args.cases.read_text(encoding="utf-8-sig")), args.preview)
    except Exception as e:
        sys.exit(f"CHECK REQUIRED: {e}")
    print(f"PASS PDFium raster, 8 pages, {count} visible glyphs at {SCALE * 72} dpi")
