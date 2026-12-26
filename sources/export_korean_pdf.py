"""Export UTF-8 Korean text with a reversible Unicode mapping per shaped block."""

import argparse
from io import BytesIO
from itertools import groupby
from pathlib import Path

import uharfbuzz as hb
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfdoc import (
    PDFArray, PDFDictionary, PDFName, PDFStream, PDFString, PDFZCompress,
)
from reportlab.pdfgen.canvas import Canvas


def unicode_map(texts):
    """One CID maps to the exact typed sequence, even after ligation or NFC."""
    rows = ["/CIDInit /ProcSet findresource begin", "12 dict begin", "begincmap",
            "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
            "/CMapName /SoraKR-UCS def", "/CMapType 2 def",
            "1 begincodespacerange", "<0000> <FFFF>", "endcodespacerange"]
    for first in range(1, len(texts), 100):
        group = texts[first:first + 100]
        rows.append(f"{len(group)} beginbfchar")
        for cid, text in enumerate(group, first):
            data = text.encode("utf-16-be")
            if len(data) > 512:
                raise ValueError("A text cluster exceeds the PDF Unicode mapping limit")
            rows.append(f"<{cid:04X}> <{data.hex().upper()}>")
        rows.append("endbfchar")
    rows.extend(["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end"])
    return ("\n".join(rows) + "\n").encode("ascii")


class KoreanFont:
    """Shape before subsetting. Never infer the original letters from glyph IDs."""

    def __init__(self, path, weight=400, resource="KR"):
        self.font = hb.Font(hb.Face(path.read_bytes()))
        face = self.font.face
        if face.get_name(1) != "Sora KR" or face.upem != 1000:
            raise ValueError(f"Expected a Sora KR desktop font at {path}")
        self.font.set_variations({"wght": weight})
        self.resource = resource
        self.angle = -9 if "Italic" in face.get_name(6) else 0
        self.weight = weight
        self.names = [".notdef"]
        self.texts = [""]
        self.glyphs = {".notdef": TTGlyphPen(None).glyph()}
        self.metrics = {".notdef": (1000, 0)}
        self.ids = {}

    def clusters(self, text, blank_lines=0):
        if not text:
            return
        buf = hb.Buffer()
        buf.add_str(text)
        buf.language = "ko"
        # A heading starting with Latin or Hanja must still shape Old Hangul.
        if any(0x1100 <= ord(ch) <= 0x11FF or 0xA960 <= ord(ch) <= 0xD7FF
               or ch in "〮〯" for ch in text):
            buf.script = "hang"
        buf.guess_segment_properties()
        hb.shape(self.font, buf)
        pairs = zip(buf.glyph_infos, buf.glyph_positions, strict=True)
        groups = [(start, list(items)) for start, items in groupby(pairs, lambda p: p[0].cluster)]
        for i, (start, items) in enumerate(groups):
            end = groups[i + 1][0] if i + 1 < len(groups) else len(text)
            source = text[start:end]
            # PDF readers infer the first break from the baseline change.
            # Encode additional empty lines without adding visible glyphs.
            if i == 0 and blank_lines:
                source = "\n" * blank_lines + source
            width = 0
            parts = []
            for info, pos in items:
                if not info.codepoint:
                    raise ValueError(f"Missing Sora KR glyph in {source!r}")
                parts.append((info.codepoint, width + pos.x_offset, pos.y_offset))
                width += pos.x_advance
            key = (source, tuple(parts), width)
            if key not in self.ids:
                if len(self.names) >= 65535:
                    raise ValueError("Split the input into documents with fewer distinct blocks")
                cid = self.ids[key] = len(self.names)
                name = f"cid{cid:05d}"
                pen = TTGlyphPen(None)
                for gid, x, y in parts:
                    self.font.draw_glyph_with_pen(gid, TransformPen(pen, (1, 0, 0, 1, x, y)))
                glyph = pen.glyph()
                glyph.recalcBounds(None)
                self.names.append(name)
                self.texts.append(source)
                self.glyphs[name] = glyph
                self.metrics[name] = (width, glyph.xMin)
            yield self.ids[key], width

    def embed(self, canvas):
        """Install an Identity-H Type 0 font in ReportLab's shared font resources."""
        name = self.resource.ljust(6, "X") + "+SoraKR-" + str(self.weight)
        if self.angle:
            name += "Italic"
        subset = FontBuilder(1000, isTTF=True)
        subset.setupGlyphOrder(self.names)
        subset.setupCharacterMap({ord(s): n for n, s in zip(self.names, self.texts) if len(s) == 1})
        subset.setupGlyf(self.glyphs)
        subset.setupHorizontalMetrics(self.metrics)
        subset.setupHorizontalHeader(ascent=970, descent=-290)
        subset.setupNameTable({"familyName": "Sora KR", "styleName": "Italic" if self.angle else "Regular",
                               "psName": name, "copyright": self.font.face.get_name(0)})
        subset.setupOS2(sTypoAscender=970, sTypoDescender=-290, usWinAscent=970,
                        usWinDescent=290, fsType=0, usWeightClass=self.weight)
        subset.setupPost(italicAngle=self.angle, keepGlyphNames=False)
        subset.setupMaxp()
        subset.font.recalcTimestamp = False
        subset.font["head"].created = subset.font["head"].modified = 3800000000
        out = BytesIO()
        subset.save(out)
        head = subset.font["head"]
        doc = canvas._doc

        def stream(content, **entries):
            return doc.Reference(PDFStream(PDFDictionary(entries), content, filters=[PDFZCompress]))

        descriptor = PDFDictionary({
            "Type": PDFName("FontDescriptor"), "FontName": PDFName(name), "Flags": 4 | (64 if self.angle else 0),
            "FontBBox": PDFArray([head.xMin, head.yMin, head.xMax, head.yMax]),
            "Ascent": 970, "Descent": -290, "CapHeight": 730, "ItalicAngle": self.angle,
            "StemV": round(35 + self.weight / 8), "FontFile2": stream(out.getvalue(), Length1=out.tell()),
        })
        cid = PDFDictionary({
            "Type": PDFName("Font"), "Subtype": PDFName("CIDFontType2"), "BaseFont": PDFName(name),
            "CIDSystemInfo": PDFDictionary({"Registry": PDFString("Adobe"), "Ordering": PDFString("Identity"),
                                            "Supplement": 0}),
            "FontDescriptor": doc.Reference(descriptor), "CIDToGIDMap": PDFName("Identity"),
            "W": PDFArray([0, PDFArray([self.metrics[n][0] for n in self.names])]),
        })
        font = PDFDictionary({
            "Type": PDFName("Font"), "Subtype": PDFName("Type0"), "BaseFont": PDFName(name),
            "Encoding": PDFName("Identity-H"), "DescendantFonts": PDFArray([doc.Reference(cid)]),
            "ToUnicode": stream(unicode_map(self.texts)),
        })
        doc.idToObject["BasicFonts"].dict[self.resource] = doc.Reference(font)

    def show(self, canvas, cids, x, y, size):
        codes = "".join(f"{c:04X}" for c in cids)
        canvas.addLiteral(f"BT /{self.resource} {size:g} Tf 1 0 0 1 {x:.3f} {y:.3f} Tm <{codes}> Tj ET")


def export(text, output, path, weight=400, size=18, *, fit_a4=False):
    """Keep each original line on a single baseline, widening the page if needed."""
    if not 100 <= weight <= 800 or not 5 <= size <= 96:
        raise ValueError("Choose a weight from 100 to 800 and a size from 5 to 96 points")
    font = KoreanFont(path, weight)
    margin = 48
    rows = []
    longest = 0
    blanks = 0
    for line in text.expandtabs(4).splitlines():
        if not line:
            blanks += 1
            continue
        clusters = list(font.clusters(line, blanks if rows else 0))
        longest = max(longest, sum(width for _, width in clusters))
        rows.append((blanks, [cid for cid, _ in clusters]))
        blanks = 0
    if not rows:
        raise ValueError("The input file contains no text")

    # A4 stays unchanged for short lines. Avoid creating a page wider than
    # the standard 200-inch PDF limit, even for a single long paragraph.
    width = min(A4[0] if fit_a4 else 14400, max(A4[0], 2 * margin + longest * size / 1000))
    if longest:
        size = min(size, (width - 2 * margin) * 1000 / longest)
    leading = size * 1.6
    top = A4[1] - margin - size
    canvas = Canvas(str(output), pagesize=(width, A4[1]), pageCompression=1, invariant=1, lang="ko")
    canvas.setTitle("Sora KR")
    # PDFKit trims newlines at page edges. Keep blank runs and their two
    # neighboring lines on one page when that group fits.
    y = top
    for i, (blanks, cids) in enumerate(rows):
        if not blanks:
            stop = i + 1
            height = 0
            while stop < len(rows) and rows[stop][0]:
                height += (1 + rows[stop][0]) * leading
                stop += 1
            if y - height < margin and top - height >= margin:
                canvas.showPage()
                y = top
        y -= blanks * leading
        if y < margin:
            canvas.showPage()
            y = top
        font.show(canvas, cids, margin, y, size)
        y -= leading
    font.embed(canvas)
    canvas.save()


def desktop():
    root = Path(__file__).resolve().parents[1]
    return root / "Desktop" if (root / "Desktop").is_dir() else root / "fonts" / "variable"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 plain text")
    parser.add_argument("output", type=Path, help="New PDF file")
    parser.add_argument("--fonts", type=Path, default=desktop(), help="Folder containing the TTF files")
    parser.add_argument("--weight", type=int, default=400)
    parser.add_argument("--size", type=float, default=18, help="Point size")
    parser.add_argument("--fit-a4", action="store_true", help="Reduce the point size to keep all lines on A4")
    parser.add_argument("--italic", action="store_true")
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Use a separate output path")
    filename = "SoraKR-Italic[wght].ttf" if args.italic else "SoraKR[wght].ttf"
    export(args.input.read_text(encoding="utf-8-sig"), args.output,
           args.fonts / filename, args.weight, args.size, fit_a4=args.fit_a4)
