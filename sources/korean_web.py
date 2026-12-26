"""Split Sora KR by Unicode range so browsers fetch just the scripts on a page."""

from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from extensions.hanja import repertoire
from korean_print import editor, helper
from metadata import variable_name


def ranges():
    # Keep the syllables, jamo, tone marks and all their contextual forms
    # together. Split the dense ideograph blocks into 1,024-character pages.
    yield "Hangul", "U+0000-2E7F, U+2FE0-33FF, U+A000-F8FF, U+FB00-FFFF", None
    yield "Radicals", "U+2E80-2FDF", (0x2E80, 0x2FDF)
    for start in range(0x3400, 0xA000, 0x400):
        yield f"{start:X}", f"U+{start:X}-{start + 0x3FF:X}", (start, start + 0x3FF)
    yield "F900", "U+F900-FAFF", (0xF900, 0xFAFF)
    for start in range(0x20000, 0x34000, 0x4000):
        yield f"{start:X}", f"U+{start:X}-{start + 0x3FFF:X}", (start, start + 0x3FFF)


def subset(face, codepoints, hangul):
    # Include variation selectors in the subset with their base ideographs.
    # They have no standalone glyph, so browsers select on the base alone.
    plan = hb.SubsetInput()
    plan.keep_everything()
    plan.glyph_set.clear()
    plan.unicode_set.clear()
    plan.unicode_set.update(codepoints)
    plan.unicode_set.update(face.variation_selectors)
    reduced = hb.subset(face, plan)
    if set(reduced.unicodes) != codepoints:
        raise ValueError("Unexpected code points in Korean webfont")
    for vs in face.variation_selectors:
        if set(reduced.variation_unicodes(vs)) != codepoints.intersection(face.variation_unicodes(vs)):
            raise ValueError(f"Incorrect Hanja mappings for selector U+{vs:X}")

    stream = BytesIO()
    with TTFont(BytesIO(reduced.blob.data), recalcTimestamp=False) as font:
        os2 = font["OS/2"]
        os2.recalcAvgCharWidth(font)
        os2.recalcUnicodeRanges(font)
        os2.recalcCodePageRanges(font)
        font["meta"].data = ({"dlng": "Kore, Latn, Cyrl", "slng": "Hang, Kore, Latn, Cyrl"}
                             if hangul else {"dlng": "Kore", "slng": "Hani, Kore"})
        font.flavor = "woff2"
        font.save(stream)
    return stream.getvalue()


def split(path, italic):
    """Return web assets for one style, with no gaps or duplicated code points."""
    face = hb.Face(path.read_bytes())
    remaining = set(face.unicodes)
    rules = []
    files = {}
    for label, css_range, bounds in ranges():
        if bounds is None:
            codes = {c for c in remaining if not repertoire(c) or 0x3000 <= c < 0x3400}
        else:
            codes = remaining.intersection(range(bounds[0], bounds[1] + 1))
        if not codes:
            continue
        remaining.difference_update(codes)
        name = f"SoraKR-{label}{'-Italic' if italic else ''}.woff2"
        files[name] = subset(face, codes, bounds is None)
        rules.append(f"""@font-face {{
  font-family: "Sora KR";
  src: url("{name}") format("woff2");
  font-weight: 100 800;
  font-style: {"italic" if italic else "normal"};
  font-display: swap;
  unicode-range: {css_range};
}}
""")
    if remaining:
        raise ValueError(f"Unassigned character U+{min(remaining):04X}")
    return files, "".join(rules)


def build_web(fonts, output):
    """Create an optional web-only distribution with on-demand Hanja."""
    from concurrent.futures import ProcessPoolExecutor
    from build_korean import KR_VERSION
    from package import archive

    output.mkdir(exist_ok=True, parents=True)
    assets = {}
    css = ""
    with ProcessPoolExecutor(max_workers=2) as pool:
        jobs = []
        for italic in (False, True):
            path = fonts / "variable" / (variable_name(italic, korean=True) + ".ttf")
            with TTFont(path, lazy=True) as font:
                if font["name"].getDebugName(5) != "Version " + KR_VERSION:
                    raise ValueError(f"Unexpected Sora KR version in {path}")
                credits = font["name"].getDebugName(0)
            jobs.append(pool.submit(split, path, italic))
        for job in jobs:
            files, rules = job.result()
            assets.update(files)
            css += rules
    css += ':lang(ko) { font-family: "Sora KR", sans-serif; }\n'
    assets["SoraKR.css"] = css.encode()
    assets["SoraKR-print.js"] = helper(fonts / "variable")
    assets["SoraKR-Print.html"] = editor(fonts / "variable")
    assets["README.txt"] = (f"Sora KR {KR_VERSION} · Web\n\n"
        "Serve SoraKR.css and all the WOFF2 files side by side. Link the stylesheet\n"
        "and set lang=\"ko\" on Korean text. Each style loads Hangul, symbols, Latin\n"
        "and Cyrillic in one file. Browsers fetch additional Hanja ranges on demand.\n"
        "Use only this stylesheet on the page. Avoid preloading the Hanja files.\n\n"
        "Open SoraKR-Print.html in Chrome and choose Print, then Save as PDF.\n"
        "Turn off headers and footers. Consecutive blank rows between paragraphs\n"
        "copy with the text. Download PDF also works offline.\n"
        "Choose Other PDF readers for ordinary spaces without separators. If a\n"
        "reader trims the page selection, choose Download PDF in this mode and\n"
        "copy the full passage from the note on the first page.\n\n"
        "To enable historical Hangul printing on another page, add\n"
        '  <script defer src="SoraKR-print.js"></script>\n'
        "beside the stylesheet link.\n"
        "On a dedicated print page, put data-sora-kr-lines=\"auto\" on the plain-text\n"
        "article to widen the sheet for long lines. Use \"a4\" to fit the text to A4.\n"
        "The script uses local outlines and never sends the page text anywhere.\n").encode()
    terms = (Path(__file__).resolve().parents[1] / "OFL.txt").read_text(encoding="utf-8")
    assets["OFL.txt"] = (credits + "\n\n" + terms[terms.index("This Font Software is licensed"):]).encode()
    archive(output / f"SoraKR-Web-{KR_VERSION}.zip", assets)


if __name__ == "__main__":
    import argparse

    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=root / "fonts")
    parser.add_argument("--output", type=Path, default=root / "dist")
    args = parser.parse_args()
    build_web(args.fonts, args.output)
