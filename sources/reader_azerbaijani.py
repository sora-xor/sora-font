"""Compare the two dotted i forms in the Azerbaijani Office sample."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb


TEXT = "Əli"
LANG = "az-Latn-AZ"
STYLES = ("Bold", "BoldItalic")


def samples(app):
    if app["working"]["azeri_i_language_tags"] != [LANG, LANG]:
        raise ValueError("Missing Azerbaijani language tags in saved Office document")
    rows = [r for r in app["pdf"]["comparison"]["samples"] if r["language"] == LANG]
    if [r["style"] for r in rows] != list(STYLES):
        raise ValueError("Expected the upright and italic Azerbaijani samples")
    return rows


def outline(tt, font, names, localized):
    # The report records paint order. Use the same font's shaping positions
    # for each three-letter specimen, independent of PDF point rounding.
    buf = hb.Buffer()
    buf.add_str(TEXT)
    buf.guess_segment_properties()
    buf.language = LANG
    hb.shape(font, buf, {"locl": localized})
    if [tt.getGlyphName(i.codepoint) for i in buf.glyph_infos] != names:
        raise ValueError("The Azerbaijani proof no longer matches the recorded glyphs")
    pen = SVGPathPen(None)
    x = 32
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
        transform = (1, 0, 0, -1, x + pos.x_offset, 875 - pos.y_offset)
        font.draw_glyph_with_pen(info.codepoint, TransformPen(pen, transform))
        x += pos.x_advance
    return pen.getCommands(), x + 32


def comparison(kit: Path, office: Path) -> dict:
    """Return JSON data for four aligned SVG paths from the tested static fonts."""
    raw = (office / "Report.json").read_bytes()
    report = json.loads(raw)
    paths = sorted((kit / "fonts/ttf").glob("*.ttf"))
    hashes = {p.name: sha256(p.read_bytes()).hexdigest() for p in paths}
    manifest = "".join(f"{h}  fonts/ttf/{name}\n" for name, h in hashes.items())
    if len(paths) != 16 or sha256(manifest.encode()).hexdigest() != report["static_manifest_sha256"]:
        raise ValueError("The static fonts differ from the tested Office release")

    word, slides = (samples(report["apps"][name]) for name in ("Word", "PowerPoint"))
    if word != slides:
        raise ValueError("The two Office exports disagree on the Azerbaijani samples")
    styles = []
    width = 0
    for row in word:
        style = row["style"]
        filename = f"Sora-{style}.ttf"
        data = (kit / "fonts/ttf" / filename).read_bytes()
        if sha256(data).hexdigest() != hashes[filename]:
            raise ValueError(f"{filename} changed during the comparison")
        font = hb.Font(hb.Face(data))
        with TTFont(BytesIO(data)) as tt:
            # Locate Əli between the two middle dots in the Office proof.
            start, end = [i for i, name in enumerate(row["office"]) if name == "periodcentered"]
            actual = row["office"][start + 1:end]
            raised = row["harfbuzz"][start + 1:end]
            if font.face.upem != 1000 or actual[-1] != "i" or raised != [*actual[:-1], "i.loclTRK"]:
                raise ValueError("Unexpected Azerbaijani localized i comparison")
            a, wa = outline(tt, font, actual, False)
            b, wb = outline(tt, font, raised, True)
            if wa != wb or a == b:
                raise ValueError("Expected different dotted i outlines at the same advance")
            styles.append(dict(style=style, office=a, raised=b, sha256=hashes[filename]))
            width = max(width, wa)
    return dict(text=TEXT, language=LANG, viewBox=f"0 0 {width} 950",
                report_sha256=sha256(raw).hexdigest(), styles=styles)
