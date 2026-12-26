"""Check copy and paste from Chromium printing and the Sora KR PDF download.

Requires the project build dependencies, pypdf, Node.js and Playwright with
Chromium. PLAYWRIGHT can point to the installed Node module and CHROMIUM to
a local Chromium executable.
Check the short sample, the editor's four-page passage, wide lines and
consecutive blank rows in both native and downloaded PDFs. A tall sheet
checks the first page size before print formatting on newer Chromium.
The optional PDFKit check skips only the short mixed Hanja print page
because PDFKit can regroup Hanja and Hangul into separate lines there.
"""

import argparse
from html import escape
from itertools import zip_longest
from pathlib import Path
from subprocess import check_output, run
from tempfile import TemporaryDirectory

from pypdf import PdfReader

from check_korean import LEADING, TONES, TRAILING, VOWELS


HANGUL = (
    "ᄒᆞᆫ글 ᄒᆞᄂᆞᆯ ᄉᆞᄅᆞᆷ ᄆᆞᆯ",
    "ꥵᅨ ᄤᅨ ᄐᆋᇫ ᄽᅡᆶ ᅀᆎᆶ ꥠힰퟋ",
    "나랏〮말〯ᄊᆞ미",
    "ᄒᆞᆫ〮ᄆᆞᆯ〯 ᄒᆞ〯ᄒᆞ〮 가〮한〯",
    "ᄒᆞᆫᄒᆞᆫᄒᆞᆫ ᄆᆞᆯ〯ᄀᆞᆯ〮ᄆᆞᆯ〯",
    "ᄒᆞᆫᆫ ᄒᆞᇿ 가ퟋ 가ퟋᄒᆞᆫ",
    "가ퟋ 가ퟋ 말〯 말〯",
)
HANJA = (
    "대한민국 大韓民國 훈민정음 訓民正音",
    "民⺠ 音⾳ 大⼤ 金金 𠀋",
)
STYLES = (("normal", 400), ("italic", 625))


def long_passage():
    # All 357 conjoining letters, with and without each tone. Ten blocks
    # fit on one line at 14 pt so every newline must come from the input.
    stems = ([c + "ᆞᆫ" for c in LEADING] + ["ᅙ" + c + "ᇫ" for c in VOWELS]
             + ["ᄒᆞ" + c for c in TRAILING])
    blocks = [stem + mark for stem in stems for mark in ("", *TONES)]
    return "\n".join(" ".join(blocks[i:i + 10]) for i in range(0, len(blocks), 10))


def blank_passage():
    # Reuse the same first glyph both with and without extra line breaks.
    # A mapping keyed only by the glyph ID will lose or duplicate newlines.
    # Leave consecutive occupied rows between groups for pagination.
    rows = [HANGUL[0], "ᄒᆞᆫ〮ᄆᆞᆯ〯" * 12]
    for gap in (1, 2, 3, 1, 2, 3):
        rows.extend([""] * gap)
        rows.extend([HANGUL[0], HANGUL[2], HANGUL[3], "훈민정음 訓民正音",
                     "Sora KR, ᄒᆞᆫ글 (Old Hangul).", HANGUL[5], HANGUL[6]])
    return "\n".join(rows)


def native_passage():
    # Force multiple pages with gaps before different scripts, a leading
    # tone-bearing cluster, and a repeated one-block paragraph.
    return (blank_passage() + "\n\n\nᄆᆞᆯ〯\n\n\nᄆᆞᆯ〯\n\n訓民正音"
            "\n\n\nSora KR\n\n\n\nᄒᆞᆫ글 ᄉᆞᄅᆞᆷ")


def html(css, style, weight):
    pages = []
    for lines in (HANGUL, HANJA):
        rows = "".join(f"<div>{escape(text)}</div>" for text in lines)
        pages.append(f"<section>{rows}</section>")
    helper = css.with_name("SoraKR-print.js")
    script = f'<script defer src="{escape(helper.resolve(strict=True).as_uri())}"></script>'
    return f"""<!doctype html><html lang="ko"><meta charset="utf-8">
<link rel="stylesheet" href="{escape(css.as_uri())}">
{script}
<style>
@page {{ size: 960px 720px; margin: 40px; }}
section + section {{ break-before: page; }}
body {{ font: {style} {weight} 32px/1.8 "Sora KR"; font-synthesis: none; white-space: nowrap; }}
</style><body>{"".join(pages)}</body></html>"""


def literal_text(path, args, pdf, note):
    """Check raw strings without dropping even one boundary newline."""
    kind = "note" if note else "literal"
    if not note and "Skia/PDF" not in (pdf.metadata.producer or ""):
        raise ValueError(f"Expected a native print in {path.name}")
    yield "pypdf text", kind, "\n".join(p.extract_text() for p in pdf.pages)
    if note:
        annotations = pdf.pages[0]["/Annots"]
        item = annotations[0].get_object()
        if len(annotations) != 1 or item["/Subtype"] != "/Text" or item["/F"] & 4:
            raise ValueError(f"Expected one nonprinting source note in {path.name}")
        yield "pypdf note", kind, item["/Contents"]
    if args.mupdf:
        import pymupdf

        with pymupdf.open(path) as doc:
            yield "MuPDF text box", kind, "\n".join(p.get_textbox(p.rect) for p in doc)
            if note:
                first = doc[0]
                yield "MuPDF note", kind, first.first_annot.info["content"]
    if note and args.pdfkit:
        script = """ObjC.import("PDFKit")
        function run(args) {
            const url = $.NSURL.fileURLWithPath(args[0])
            const page = $.PDFDocument.alloc.initWithURL(url).pageAtIndex(0)
            return ObjC.unwrap(page.annotations.firstObject.contents)
        }"""
        text = check_output(["osascript", "-l", "JavaScript", "-e", script, path])
        yield "PDFKit note", kind, text.decode("utf-8").removesuffix("\n")


def extract(path, args, *, sample=None, wide=None):
    pdf = PdfReader(path, strict=True)
    if sample in ("literal", "note"):
        yield from literal_text(path, args, pdf, sample == "note")
        return
    if sample == "blanks" and any("/Annots" in page for page in pdf.pages):
        raise ValueError("The default editor download must not include a source note")
    if wide is None:
        count = 4 if sample else 2
        if len(pdf.pages) != count:
            raise ValueError(f"Expected {count} pages in {path.name}, got {len(pdf.pages)}")
    elif not pdf.pages or any((p.mediabox.width < 600 if wide else abs(p.mediabox.width - 595) > 1)
                              for p in pdf.pages):
        raise ValueError(f"Unexpected paper width in {path.name}")
    if sample == "chain" and (len(pdf.pages) != 1 or pdf.pages[0].mediabox.height <= 842):
        raise ValueError(f"Expected one tall sheet in {path.name}")
    if sample in ("blanks", "native") and len(pdf.pages) < 2:
        raise ValueError(f"Expected multiple pages in {path.name}")
    if sample in ("native", "chain"):
        if "Skia/PDF" not in (pdf.metadata.producer or ""):
            raise ValueError(f"Expected native Chromium output in {path.name}")
        # Latin and Hanja outside the static Hangul subset can use Type 3.
        # Check the actual CID print face and its literal line feeds instead.
        has_gap = False
        for page in pdf.pages:
            fonts = [ref.get_object() for ref in page["/Resources"].get("/Font", {}).values()]
            hangul = [font for font in fonts if "SoraKRPrint-" in font.get("/BaseFont", "")]
            if not hangul or any(font["/Subtype"] != "/Type0" for font in hangul):
                raise ValueError(f"Missing CID Hangul print font in {path.name}")
            has_gap |= any(b"<000A000A" in font["/ToUnicode"].get_data() for font in hangul)
        if not has_gap:
            raise ValueError(f"Missing consecutive line feeds in {path.name}")
    elif sample:
        # Linux cannot run PDFKit. Guard against the Type 3 encoding that
        # made PDFKit insert line breaks even when other readers passed.
        for page in pdf.pages:
            if "/Font" not in page["/Resources"]:
                raise ValueError(f"Unexpected empty page in {path.name}")
            fonts = page["/Resources"]["/Font"].values()
            if not fonts or any(ref.get_object()["/Subtype"] == "/Type3" for ref in fonts):
                raise ValueError(f"Expected embedded CID fonts in {path.name}")

    def pages(reader, texts):
        # Some readers add one newline per page. Keep all other whitespace
        # intact, especially spaces within a line and intentional newlines.
        texts = [s.removesuffix("\n") for s in texts]
        if sample:
            yield reader, sample, "\n".join(texts)
        else:
            for label, text in zip(("Hangul", "Hanja"), texts, strict=True):
                yield reader, label, text

    yield from pages("pypdf", (page.extract_text() for page in pdf.pages))
    if args.mupdf:
        import pymupdf

        with pymupdf.open(path) as doc:
            yield from pages("MuPDF", (page.get_text() for page in doc))
    if args.pdfkit:
        script = """ObjC.import("PDFKit")
        function run(args) {
            const url = $.NSURL.fileURLWithPath(args[0])
            const doc = $.PDFDocument.alloc.initWithURL(url)
            const selected = args[1] === 'all' ? doc.selectionForEntireDocument : doc.pageAtIndex(0)
            return ObjC.unwrap(selected.string)
        }"""
        # Remove osascript's final newline only. Read the entire passage in
        # one PDFKit call to test how the reader joins pages on copy.
        text = check_output(["osascript", "-l", "JavaScript", "-e", script, path,
                             "all" if sample else "first"]).decode("utf-8").removesuffix("\n")
        yield "PDFKit", sample or "Hangul", text


def check(args):
    css = args.css.resolve(strict=True)
    editor = css.with_name("SoraKR-Print.html").resolve(strict=True)
    expected = {"Hangul": "\n".join(HANGUL), "Hanja": "\n".join(HANJA), "passage": long_passage()}
    # These source lines used to wrap at the page margin. Test both word
    # spaces and continuous blocks, and pagination between source lines.
    expected["lines"] = "\n".join([" ".join([HANGUL[0]] * 5), "ᄒᆞᆫ〮ᄆᆞᆯ〯" * 18, HANGUL[1]] * 12)
    expected["blanks"] = blank_passage()
    expected["native"] = native_passage()
    expected["chain"] = "ᄒᆞᆫ글 ᄆᆞᆯ〯\n\n\n" * 22 + "ᄒᆞᆫ글"
    expected["literal"] = expected["note"] = (
        "\n\n    訓民正音    훈민정음\n  \n   ᄒᆞᆫ글     ᄆᆞᆯ〯  \n\n"
        "    Sora   KR\n\n\n  나랏〮말〯ᄊᆞ미    ᄉᆞᄅᆞᆷ\n\n\n"
    )
    errors = []
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for sample in ("passage", "lines", "blanks", "native", "chain", "literal"):
            (folder / f"{sample}.txt").write_text(expected[sample], encoding="utf-8", newline="\n")
        for style, weight in STYLES:
            (folder / f"{style}.html").write_text(html(css, style, weight), encoding="utf-8")
        run(["node", Path(__file__).with_suffix(".cjs"), folder, editor, *(s for s, _ in STYLES)], check=True)
        for style, weight in STYLES:
            for suffix, sample, wide in (("", None, None), ("-passage", "passage", None),
                                         ("-wide", "lines", True), ("-fit", "lines", False),
                                         ("-native", "native", True), ("-native-fit", "native", False),
                                         ("-chain", "chain", False), ("-literal", "literal", None),
                                         ("-note", "note", None),
                                         ("-blanks", "blanks", True), ("-blanks-fit", "blanks", False)):
                path = folder / f"{style}{suffix}.pdf"
                for reader, label, copied in extract(path, args, sample=sample, wide=wide):
                    source = expected[label]
                    layout = "" if wide is None or sample == "chain" else ("-wide" if wide else "-fit")
                    name = f"{style} {700 if sample else weight} {label}{layout} in {reader}"
                    if copied == source:
                        print(f"Passed {name} ({len(source)} characters)")
                        continue
                    errors_at = [(i, a, b) for i, (a, b) in enumerate(zip_longest(source, copied), 1) if a != b]
                    i, src, dst = errors_at[0]
                    errors.append(f"{name}: {len(errors_at)} differences, first at character {i}, "
                                  f"expected {src!r}, got {dst!r}")
    if errors:
        raise ValueError("\n".join(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("css", type=Path, help="Path to the distributed SoraKR.css")
    parser.add_argument("--mupdf", action="store_true", help="Also verify with PyMuPDF")
    parser.add_argument("--pdfkit", action="store_true", help="Also verify the Hangul samples in macOS PDFKit")
    check(parser.parse_args())
