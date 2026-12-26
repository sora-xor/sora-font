"""Check the eight single-line Sora TC Word PDF pages against their static TTFs.

Requires pypdf and fontTools. Run with PDF --fonts Desktop --cases tc_word_cases.json.
"""

import argparse
import json
import re
from contextlib import ExitStack
from io import BytesIO
from pathlib import Path
from struct import iter_unpack

from fontTools.ttLib import TTFont
from pypdf import PdfReader
from pypdf.generic import ContentStream


def compact(text):
    return "".join(text.split())


def face_name(name):
    # Office uses both PostScript and Windows names, sometimes with a subset prefix.
    name = re.sub(r"^/?(?:[A-Z]{6}\+)?", "", str(name))
    return re.sub(r"[\s,-]", "", name).casefold()


def outline(font, name):
    """Flatten components so renumbering, compression and hint changes are harmless."""
    glyf = font["glyf"]
    coords, ends, flags = glyf[name].getCoordinates(glyf)
    if not coords:
        return None
    return tuple(ends), tuple(coords), bytes(flag & 1 for flag in flags)


def text_runs(content, resources, pdf, font=None, mode=0):
    """Yield actual text-showing operands, ignoring unused fonts in shared resources."""
    stack = []
    for args, op in content.operations:
        if op == b"q":
            stack.append((font, mode))
        elif op == b"Q":
            font, mode = stack.pop()
        elif op == b"Tf":
            font = resources["/Font"][args[0]]
        elif op == b"Tr":
            mode = int(args[0])
        elif op == b"Do":
            item = resources["/XObject"][args[0]]
            if item["/Subtype"] == "/Form":
                nested = item["/Resources"] if "/Resources" in item else resources
                yield from text_runs(ContentStream(item, pdf), nested, pdf, font, mode)
        elif op in (b"Tj", b"TJ", b"'", b'"'):
            strings = args[0] if op == b"TJ" else [args[-1]]
            for value in strings:
                if not isinstance(value, (str, bytes)) or not value:
                    continue  # TJ arrays also contain numeric spacing adjustments.
                if font is None or mode in (3, 7):
                    raise ValueError("unidentified or invisible text")
                yield font, value.original_bytes


def embedded_face(font, allowed, units, opened):
    child = font["/DescendantFonts"][0].get_object() if "/DescendantFonts" in font else font
    for base in (font["/BaseFont"], child["/BaseFont"]):
        if face_name(base) not in allowed:
            raise ValueError(f"unexpected font {base}")
    descriptor = child["/FontDescriptor"]
    if face_name(descriptor["/FontName"]) not in allowed:
        raise ValueError(f"unexpected embedded descriptor {descriptor['/FontName']}")
    if "/FontFile2" not in descriptor:
        raise ValueError(f"no embedded TrueType font for {font['/BaseFont']}")
    data = descriptor["/FontFile2"].get_data()
    subset = opened.enter_context(TTFont(BytesIO(data), lazy=True))
    if subset["head"].unitsPerEm != units:
        raise ValueError("embedded units per em differ from the shipping face")

    if font["/Subtype"] == "/Type0" and font["/Encoding"] == "/Identity-H":
        # The ToUnicode map makes text searchable. The CID-to-GID map independently
        # controls the outlines that the reader actually draws.
        mapping = child["/CIDToGIDMap"] if "/CIDToGIDMap" in child else "/Identity"
        gids = None if mapping == "/Identity" else [gid for gid, in iter_unpack(">H", mapping.get_data())]
        order = subset.getGlyphOrder()

        def names(raw):
            for cid, in iter_unpack(">H", raw):
                yield order[cid if gids is None else gids[cid]]

    elif font["/Subtype"] == "/TrueType":
        # Word can split the Latin portion into a separate simple WinAnsi subset.
        encoding = font.get("/Encoding")
        if encoding == "/WinAnsiEncoding":
            cmap = subset.getBestCmap()

            def names(raw):
                for char in raw.decode("cp1252"):
                    yield cmap[ord(char)]

        elif encoding is None:
            # A simple symbolic subset uses the raw byte as its character code.
            table = subset["cmap"].getcmap(3, 0) or subset["cmap"].getcmap(1, 0)
            if table is None:
                raise ValueError("no usable symbolic cmap in TrueType subset")

            def names(raw):
                for code in raw:
                    yield table.cmap.get(code) or table.cmap[0xF000 + code]
        else:
            raise ValueError(f"unsupported simple font encoding {encoding}")
    else:
        raise ValueError(f"unsupported PDF font {font['/Subtype']} {font.get('/Encoding')}")
    return subset, names


def check_page(page, case, reference):
    expected = compact(case["Text"])
    text = compact(page.extract_text())
    if not expected or text != expected:
        raise ValueError(f"searchable text {ascii(text)} does not match {ascii(expected)}")
    allowed = {face_name(case["Family"] + case["Style"])}
    if case["Style"] == "Regular":
        allowed.add(face_name(case["Family"]))

    with ExitStack() as opened:
        source = opened.enter_context(TTFont(reference, lazy=True))
        cmap = source.getBestCmap()
        faces = {}
        position = 0
        for font, raw in text_runs(page.get_contents(), page["/Resources"], page.pdf):
            key = id(font)
            if key not in faces:
                faces[key] = embedded_face(font, allowed, source["head"].unitsPerEm, opened)
            subset, names = faces[key]
            for name in names(raw):
                if subset.getGlyphID(name) == 0:
                    raise ValueError("the PDF paints .notdef")
                actual = outline(subset, name)
                if actual is None:
                    continue  # Word may insert spaces or position words separately.
                if position >= len(expected):
                    raise ValueError("extra visible glyph after expected text")
                scalar = ord(expected[position])
                if actual != outline(source, cmap[scalar]):
                    raise ValueError(f"embedded outline differs at U+{scalar:04X} (glyph {position + 1})")
                position += 1
        if position != len(expected):
            raise ValueError(f"only {position} of {len(expected)} expected glyphs were drawn")
    return position


def verify(path, fonts, cases_path):
    cases = json.loads(cases_path.read_text(encoding="utf-8-sig"))
    roles = {(family, style) for family in ("Sora TC", "Sora TC Ext")
             for style in ("Regular", "Bold", "Italic", "Bold Italic")}
    if len(cases) != 8 or {(c["Family"], c["Style"]) for c in cases} != roles:
        raise ValueError("expected all eight distinct Sora TC and Sora TC Ext faces")
    with path.open("rb") as stream:
        pdf = PdfReader(stream)
        if len(pdf.pages) != len(cases):
            raise ValueError(f"{path} has {len(pdf.pages)} pages, expected {len(cases)}")
        total = 0
        for number, (page, case) in enumerate(zip(pdf.pages, cases), 1):
            try:
                total += check_page(page, case, fonts / case["File"])
            except Exception as exc:
                raise ValueError(f"{path}, page {number}, {case['File']}: {exc}") from exc
    print(f"PASS {path} (8 pages, searchable text, 8 embedded faces, {total} matching outlines)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--fonts", required=True, type=Path, help="directory of static TrueType files")
    parser.add_argument("--cases", required=True, type=Path, help="UTF-8 Word case manifest")
    args = parser.parse_args()
    verify(args.pdf, args.fonts, args.cases)


if __name__ == "__main__":
    main()
