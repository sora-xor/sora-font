"""Recover Sora SC tone marks and ellipses in older tagged Chromium PDFs.

Only repair simple Type 3 spans whose original Unicode text is still
present in /ActualText. Write a new file and leave the original intact.
"""

import argparse
from pathlib import Path
import re

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError
from pypdf.generic import (
    ArrayObject, ByteStringObject, DecodedStreamObject, DictionaryObject,
    NameObject, NumberObject, _base,
)

from repair_korean_pdf import unicode_map


TARGETS = {"M̄", "M̌", "M̀", "N̄", "…"}
PREFIX = "/SoraSCText"


def span(ops, start, face, fonts, text):
    """Locate a single encoded character or the final mark of a tagged pair."""
    shows = []
    for i in range(start, len(ops)):
        args, op = ops[i]
        if op == b"EMC":
            break
        if op == b"Tf":
            face = args
        elif op == b"Tj" and face:
            name, size = face
            if name.startswith(PREFIX) or name not in fonts or size <= 0:
                return
            font = fonts[name]
            if font.get("/Subtype") != "/Type3" or "/FontDescriptor" not in font:
                return
            family = font["/FontDescriptor"].get("/FontName", "")
            code = args[0].original_bytes
            if len(code) != 1 or not re.fullmatch(r"/(?:[A-Z]{6}\+)?SoraSC-.*", family):
                return
            shows.append((i, face, code[0]))
        elif op not in (b"Tm", b"Td"):
            return
    else:
        return
    if len(shows) != len(text) or shows[-1][0] != i - 1:
        return
    position, face, code = shows[-1]
    # Only the two known Chromium reverse-cmap errors qualify. Correct
    # exports can carry the same /ActualText labels on combining marks.
    font = fonts[face[0]]
    wrong = "22EF" if text == "…" else "0000"
    old_pair = f"<{code:02X}> <{wrong}>".encode("ascii")
    if "/ToUnicode" not in font or old_pair not in font["/ToUnicode"].get_data().splitlines():
        return
    width = None
    if len(text) == 2:
        if i + 1 == len(ops):
            return
        args, op = ops[i + 1]
        if op == b"Td" and args[1] == 0:
            # This Td sets the next origin relative to the *line* matrix,
            # independently of the mark's width. Record that distance so
            # readers don't infer an additional space after the tone.
            width = round(1000 * args[0] / face[1])
            if not 0 <= width <= 1000:
                return
        elif op not in (b"Tm", b"ET"):
            return
    return position, face, code, width


def adjust_width(font, code, width, writer):
    """Mirror the width in the copied Type 3 program, retaining the drawing."""
    widths = ArrayObject(font["/Widths"])
    index = code - font["/FirstChar"]
    differences = font["/Encoding"]["/Differences"]
    if (not 0 <= index < len(widths) or widths[index] != 0 or differences[0] != 0
            or len(differences) <= code + 1 or not all(isinstance(v, NameObject)
                                                       for v in differences[1:code+2])):
        return False
    glyph = differences[code + 1]
    programs = DictionaryObject(font["/CharProcs"])
    data = programs[glyph].get_data()
    if not re.match(rb"0 0 [-.\d ]+ d1\s", data):
        return False
    stream = DecodedStreamObject()
    stream.set_data(str(width).encode("ascii") + data[1:])
    programs[glyph] = writer._add_object(stream.flate_encode())
    widths[index] = NumberObject(width)
    font[NameObject("/Widths")] = widths
    font[NameObject("/CharProcs")] = programs
    return True


def repair_page(page, writer):
    content = page.get_contents()
    if content is None or b"/ActualText" not in content.get_data():
        return 0
    resources = DictionaryObject(page["/Resources"])
    if "/Font" not in resources:
        return 0
    fonts = DictionaryObject(resources["/Font"])
    ops = content.operations
    changes, aliases = {}, {}
    face = None
    for i, (args, op) in enumerate(ops):
        if op == b"Tf":
            face = args
        elif op in (b"BT", b"ET", b"Q"):
            face = None
        if op != b"BDC" or args[0] != "/Span" or not isinstance(args[1], dict):
            continue
        text = args[1].get("/ActualText")
        if not isinstance(text, str) or text not in TARGETS:
            continue
        match = span(ops, i + 1, face, fonts, text)
        if not match:
            continue
        pos, original, code, width = match
        name, size = original
        key = name, code, text[-1], width
        if key not in aliases:
            font = DictionaryObject(fonts[name])
            if width and not adjust_width(font, code, width, writer):
                continue
            font[NameObject("/ToUnicode")] = writer._add_object(unicode_map([(code, text[-1])]))
            alias = NameObject(PREFIX + str(len(fonts)))
            while alias in fonts:
                alias = NameObject(alias + "_")
            fonts[alias] = writer._add_object(font)
            aliases[key] = alias
        # Scope the mapping to this show operation. Other uses of the
        # same embedded code may legitimately represent mathematical dots.
        changes[pos] = [([aliases[key], size], b"Tf"),
                        ([ByteStringObject(bytes([code]))], b"Tj"), (original, b"Tf")]

    if changes:
        content.operations = [item for i, pair in enumerate(ops) for item in changes.get(i, [pair])]
        resources[NameObject("/Font")] = fonts
        page[NameObject("/Resources")] = resources
        page.replace_contents(content)
        page.compress_content_streams()
    return len(changes)


def repair(source, destination):
    if destination.exists() or destination.is_symlink():
        raise ValueError("Choose a new output file")
    reader = PdfReader(source)
    if reader.is_encrypted or "/Perms" in reader.root_object or any(
        field.get("/FT") == "/Sig" for field in (reader.get_fields() or {}).values()
    ):
        raise ValueError("Use an unsigned, unencrypted PDF")
    precision = _base.FLOAT_WRITE_PRECISION
    try:
        # Keep Chromium's fractional font matrices intact when reserializing.
        _base.FLOAT_WRITE_PRECISION = max(precision, 12)
        writer = PdfWriter(clone_from=reader)
        count = sum(repair_page(page, writer) for page in writer.pages)
        if not count:
            raise ValueError("No supported Sora SC spans found. No file written.")
        with destination.open("xb") as output:
            writer.write(output)
    finally:
        _base.FLOAT_WRITE_PRECISION = precision
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        total = repair(args.source, args.destination)
    except (ValueError, OSError, PdfReadError) as error:
        parser.error(str(error))
    print(f"Repaired {total} Sora SC spans in {args.destination}")
