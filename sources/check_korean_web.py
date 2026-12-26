"""Sanitize the on-demand WOFF2s and compare their coverage to the desktop fonts."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import ots
import uharfbuzz as hb

from check_korean import (JAMO, SYLLABLES, TONES, check_composition, check_currency, check_metadata,
                          check_old_hangul, check_symbols, check_tones)
from metadata import variable_name


def check_archive(fonts, path):
    with ZipFile(path) as archive, TemporaryDirectory() as tmp:
        if archive.testzip():
            raise ValueError("Invalid Korean web archive")
        css = archive.read("SoraKR.css").decode()
        editor = archive.read("SoraKR-Print.html")
        script = archive.read("SoraKR-print.js")
        if (b'src="SoraKR-print.js"' not in editor or b'href="SoraKR.css"' not in editor
                or b"beforeprint" not in script or b"installDownload" not in script
                or not all(f'id="{name}"'.encode() in editor for name in
                           ("download", "kr-regular", "kr-italic", "kr-shape", "kr-subset"))):
            raise ValueError("Missing Sora KR browser print support")
        for italic in (False, True):
            name = variable_name(italic, korean=True)
            source = hb.Font(hb.Face((fonts / "variable" / f"{name}.ttf").read_bytes()))
            files = [n for n in archive.namelist() if n.endswith(".woff2") and ("-Italic." in n) == italic]
            all_codes, all_variants = set(), set()
            for filename in files:
                if css.count(f'url("{filename}")') != 1:
                    raise ValueError(f"Incorrect stylesheet reference to {filename}")
                web = Path(tmp) / "web.woff2"
                ttf = Path(tmp) / "web.ttf"
                web.write_bytes(archive.read(filename))
                result = ots.sanitize(str(web), str(ttf), capture_output=True)
                if result.returncode:
                    raise ValueError(f"{filename}: {result.stderr.decode(errors='replace')}")
                font = hb.Font(hb.Face(ttf.read_bytes()))
                check_metadata(font, italic)
                codes = set(font.face.unicodes)
                if codes & all_codes:
                    raise ValueError(f"Duplicated code points in {filename}")
                all_codes.update(codes)
                glyphs = [(source.get_nominal_glyph(c), font.get_nominal_glyph(c)) for c in codes]
                for vs in font.face.variation_selectors:
                    for cp in font.face.variation_unicodes(vs):
                        all_variants.add((cp, vs))
                        glyphs.append((source.get_variation_glyph(cp, vs), font.get_variation_glyph(cp, vs)))
                hangul = "Hangul" in filename
                if hangul:
                    mapped = {c: font.get_nominal_glyph(ord(c)) for c in SYLLABLES + JAMO + TONES}
                    check_composition(font, mapped)
                for weight in (100, 400, 625, 800):
                    font.set_variations({"wght": weight})
                    source.set_variations({"wght": weight})
                    if hangul:
                        check_currency(font)
                        check_symbols(font)
                        check_old_hangul(font, mapped)
                        check_tones(font, mapped)
                    for original, subset in glyphs:
                        if (font.get_glyph_h_advance(subset) != source.get_glyph_h_advance(original)
                                or font.get_glyph_extents(subset) != source.get_glyph_extents(original)):
                            raise ValueError(f"{filename} glyph {subset} differs at weight {weight}")
            variants = {(c, v) for v in source.face.variation_selectors for c in source.face.variation_unicodes(v)}
            if all_codes != set(source.face.unicodes) or all_variants != variants:
                raise ValueError(f"Character or variation sequence mismatch for {name}")
            print(f"Passed {name} ({len(files)} files, {len(all_codes):,} code points, {len(variants)} variants)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--fonts", type=Path, default=Path(__file__).resolve().parents[1] / "fonts")
    args = parser.parse_args()
    check_archive(args.fonts, args.archive)
