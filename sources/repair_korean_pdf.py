"""Recover Hangul text from tagged Chromium PDFs made with Sora KR.

Requires pypdf. Only handles page-level Type 3 text with a Hangul block
in /ActualText. Writes a new file and leaves the input untouched.
"""

import argparse
from collections import defaultdict
from pathlib import Path
import re
from unicodedata import normalize

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError
from pypdf.generic import ByteStringObject, DecodedStreamObject, DictionaryObject, NameObject, _base


# One leading consonant, vowel and optional final, or a syllable with a tone.
BLOCK = re.compile(
    r"[\u1100-\u115f\ua960-\ua97c][\u1160-\u11a7\ud7b0-\ud7c6]"
    r"[\u11a8-\u11ff\ud7cb-\ud7fb]?[〮〯]?|[가-힣][〮〯]"
)
ALIAS = "/SoraKRText"


def unicode_map(pairs):
    """Map one-byte Type 3 codes to Unicode sequences in logical order."""
    entries = [f"<{code:02X}> <{text.encode('utf-16-be').hex()}>" for code, text in pairs]
    stream = DecodedStreamObject()
    stream.set_data("\n".join([
        "/CIDInit /ProcSet findresource begin", "12 dict begin", "begincmap",
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
        "/CMapName /Adobe-Identity-UCS def", "/CMapType 2 def",
        "1 begincodespacerange", "<00> <FF>", "endcodespacerange",
        f"{len(entries)} beginbfchar", *entries, "endbfchar", "endcmap",
        "CMapName currentdict /CMap defineresource pop", "end", "end", "",
    ]).encode("ascii"))
    return stream.flate_encode()


def span_mappings(operations, start, fonts, text):
    """Accept only simple, self-contained Chromium spans with a known layout."""
    face = None
    shows = []
    for index in range(start, len(operations)):
        args, op = operations[index]
        if op == b"EMC":
            break
        if op == b"Tf":
            face = args
            name = face[0]
            if name.startswith(ALIAS) or name not in fonts:
                return
            font = fonts[name]
            if font.get("/Subtype") != "/Type3" or "/FontDescriptor" not in font:
                return
            family = font["/FontDescriptor"].get("/FontName", "")
            if not re.fullmatch(r"/(?:[A-Z]{6}\+)?SoraKR-.*", family):
                return
        elif op == b"Tj" and face:
            shows.append((index, face, args[0].original_bytes))
        elif op not in (b"Tm", b"Td"):
            return
    else:
        return

    count = sum(len(codes) for _, _, codes in shows)
    targets = list(text)
    if count != len(targets):
        # The browser can compose modern L+V(+T) into one glyph before
        # painting the syllable and its tone. Preserve the original spelling.
        if count != 2 or text[-1] not in "〮〯" or len(normalize("NFC", text)) != 2:
            return
        targets = [text[:-1], text[-1]]

    # Readers ignoring /ActualText concatenate codes in paint order. Use
    # the tagged text whether Chromium painted the tone first or last.
    mappings = []
    for index, face, codes in shows:
        pairs = dict(zip(codes, targets[:len(codes)]))
        if len(pairs) != len(codes):
            return
        mappings.append((index, face, codes, tuple(pairs.items())))
        del targets[:len(codes)]
    return mappings


def repair_page(page, writer):
    content = page.get_contents()
    if content is None or b"/ActualText" not in content.get_data():
        return 0
    resources = DictionaryObject(page["/Resources"])
    if "/Font" not in resources:
        return 0
    fonts = DictionaryObject(resources["/Font"])
    aliases = defaultdict(list)
    changes = {}
    blocks = 0
    for index, (args, op) in enumerate(content.operations):
        if op != b"BDC" or args[0] != "/Span" or not isinstance(args[1], dict):
            continue
        text = args[1].get("/ActualText")
        if not isinstance(text, str) or not BLOCK.fullmatch(text):
            continue
        mappings = span_mappings(content.operations, index + 1, fonts, text)
        if not mappings:
            continue
        blocks += 1
        for position, face, codes, pairs in mappings:
            name, size = face
            # Share the original glyph programs and metrics. A code can
            # have two meanings when a tone is painted first on different
            # syllables. Use another alias on conflict or at the CMap limit.
            for alias, table in aliases[name]:
                if len(table) + len(pairs) <= 100 and all(table.get(k, v) == v for k, v in pairs):
                    break
            else:
                alias = NameObject(ALIAS + str(len(fonts)))
                while alias in fonts:
                    alias = NameObject(alias + "_")
                fonts[alias] = writer._add_object(DictionaryObject(fonts[name]))
                table = {}
                aliases[name].append((alias, table))
            table.update(pairs)
            changes[position] = [([alias, size], b"Tf"),
                                 ([ByteStringObject(codes)], b"Tj"), (face, b"Tf")]

    if changes:
        for group in aliases.values():
            for alias, table in group:
                fonts[alias][NameObject("/ToUnicode")] = writer._add_object(unicode_map(table.items()))
        content.operations = [item for i, op in enumerate(content.operations)
                              for item in changes.get(i, [op])]
        resources[NameObject("/Font")] = fonts
        page[NameObject("/Resources")] = resources
        page.replace_contents(content)
        page.compress_content_streams()
    return blocks


def repair(source, destination):
    if destination.exists():
        raise ValueError(f"Choose a new output path. {destination} already exists.")
    reader = PdfReader(source)
    if reader.is_encrypted or "/Perms" in reader.root_object or any(
        field.get("/FT") == "/Sig" for field in (reader.get_fields() or {}).values()
    ):
        raise ValueError("Use an unsigned, unencrypted PDF")
    # Rounding Chromium's .00100000005 font matrix to eight digits can
    # move a component by one pixel in Poppler. Retain the original precision.
    precision = _base.FLOAT_WRITE_PRECISION
    try:
        _base.FLOAT_WRITE_PRECISION = max(precision, 12)
        writer = PdfWriter(clone_from=reader)
        count = sum(repair_page(page, writer) for page in writer.pages)
        if not count:
            raise ValueError("No supported Sora KR /ActualText spans found. No file written.")
        with destination.open("xb") as output:
            writer.write(output)
    finally:
        _base.FLOAT_WRITE_PRECISION = precision
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="tagged Chromium PDF")
    parser.add_argument("destination", type=Path, help="new PDF path (must not exist)")
    args = parser.parse_args()
    try:
        total = repair(args.source, args.destination)
    except (ValueError, OSError, PdfReadError) as error:
        parser.error(str(error))
    print(f"Repaired {total} Hangul blocks in {args.destination}")
