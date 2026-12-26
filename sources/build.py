"""Compile the Glyphs designs and their shared extensions into one Sora release."""

import argparse
import logging
import os
import shutil
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import glyphsLib
import ufoLib2
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import OverlapMode, instantiateVariableFont, setMacOverlapFlags
from ttfautohint import ttfautohint
from ufo2ft import compileOTF, compileVariableTTF
from ufo2ft.instantiator import Instantiator

from extensions import cuneiform, cyrillic, cyrillic_plus, finance, latin, latin_plus, marks, ogonek, refinements
from extensions.static_order import OrderCFFContours, normalize_ttf
from extensions.static_woff2 import encode_static
from metadata import WEIGHTS, add_stat, finish, static_name, variable_name

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("SOURCE_DATE_EPOCH", "1798243200")


def designspace(italic):
    path = ROOT / "sources" / ("sora-italic.glyphs" if italic else "sora.glyphs")
    design = glyphsLib.to_designspace(glyphsLib.GSFont(path), ufo_module=ufoLib2)
    masters = {s.location["Weight"]: s.font for s in design.sources}
    if set(masters) != {100, 400, 800} or [i.location["Weight"] for i in design.instances] != list(WEIGHTS):
        raise ValueError(f"Unexpected masters or instances in {path}")
    return design, masters


def prepare():
    roman, upright = designspace(False)
    slanted, italic = designspace(True)
    for weight, master in italic.items():
        # The slanted drawings share the upright advances and kerning classes.
        # Retain any optical exceptions explicitly drawn into the italic sources.
        if master.groups != upright[weight].groups:
            raise ValueError(f"Review kerning group differences at {weight}")
        exceptions = dict(master.kerning)
        master.kerning.update(upright[weight].kerning)
        master.kerning.update(exceptions)
    for masters, slant in ((upright, False), (italic, True)):
        latin.extend(masters, slant)
        ogonek.extend(masters, slant)
        refinements.extend(masters, slant)
        finance.extend(masters, slant)
        cyrillic.extend(masters, slant)
        cyrillic_plus.extend(masters, slant)
        latin_plus.extend(masters, slant)
        marks.extend(masters, slant)
        cuneiform.extend(masters, slant)
    return roman, slanted


def output(font, path):
    if "fvar" not in font:
        # Apply static STAT values after the hinter has finished rewriting tables.
        if "fpgm" in font:
            font["head"].flags |= 1 << 3  # Integer ppem for hinted TrueType outlines.
            font["gasp"].gaspRange = {65535: 15}
        os2 = font["OS/2"]
        add_stat(font, bool(os2.fsSelection & 1), os2.usWeightClass)
    path.parent.mkdir(exist_ok=True, parents=True)
    font.save(path)
    if path.suffix == ".ttf":
        # Only compress completed binaries. Don't read older releases from fonts/.
        dest = path.parent.parent / "woff2" / path.with_suffix(".woff2").name
        dest.parent.mkdir(exist_ok=True)
        with TTFont(path, recalcTimestamp=False) as web:
            if "fvar" in web:
                web.flavor = "woff2"
                web.save(dest)
            else:
                dest.write_bytes(encode_static(web))
    print(f"Built {path.name}", flush=True)


def clean_static_contours(font):
    """Remove points collapsed by overlap removal and whole-unit rounding."""
    # Work only on unhinted instances. Point indices in a variable font or a
    # program with TrueType instructions must stay intact.
    glyf = font["glyf"]
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if glyph.numberOfContours <= 0:
            continue
        points, flags = glyph.coordinates, glyph.flags
        points.toInt()
        start = 0
        ends, remove = [], []
        for end in glyph.endPtsOfContours:
            # Flattened joins can still have four or more point indices
            # after rounding into just two distinct coordinates.
            if len(set(points[start:end + 1])) < 3:
                remove.extend(range(start, end + 1))
            else:
                # Compare the closing edge too. Keep the starting point so
                # the overlap flag on the first contour stays attached.
                last = end
                while flags[last] & flags[start] & 1 and points[last] == points[start]:
                    last -= 1
                for i in range(start + 1, last + 1):
                    if flags[i] & flags[i - 1] & 1 and points[i] == points[i - 1]:
                        remove.append(i)
                remove.extend(range(last + 1, end + 1))
                ends.append(end - len(remove))
            start = end + 1
        if remove:
            for i in reversed(remove):
                del points[i], flags[i]
            glyph.endPtsOfContours = ends
            glyph.numberOfContours = len(ends)


def compile_family(design, italic, dest, variable_only):
    vf = compileVariableTTF(design, useProductionNames=True, flattenComponents=True)
    refinements.align_quadratics(vf)
    setMacOverlapFlags(vf["glyf"])
    finish(vf, 400, italic)
    output(vf, dest / "variable" / (variable_name(italic) + ".ttf"))
    if variable_only:
        return

    interpolator = Instantiator.from_designspace(design)
    for instance in design.instances:
        weight = instance.location["Weight"]
        stem = static_name(weight, italic)
        ttf = instantiateVariableFont(vf, {"wght": weight}, overlap=OverlapMode.REMOVE)
        clean_static_contours(ttf)
        normalize_ttf(ttf)
        finish(ttf, weight, italic)
        del ttf["prep"]
        data = BytesIO()
        ttf.save(data)
        hinted = ttfautohint(in_buffer=data.getvalue(), no_info=True,
                            windows_compatibility=True, epoch=int(os.environ["SOURCE_DATE_EPOCH"]))
        output(TTFont(BytesIO(hinted), recalcTimestamp=False), dest / "ttf" / (stem + ".ttf"))
        ufo = interpolator.generate_instance(instance)
        # CFF decomposes composites. Omit the now unused caron component.
        ufo.lib.setdefault("public.skipExportGlyphs", []).append("caroncomb.alt")
        otf = compileOTF(ufo, useProductionNames=True, removeOverlaps=True, overlapsBackend="pathops",
                         filters=[..., OrderCFFContours()])
        cuneiform.clean_cff(otf)
        finish(otf, weight, italic)
        output(otf, dest / "otf" / (stem + ".otf"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cuneiform", action="store_true", help="build the cuneiform edition (default)")
    parser.add_argument("--variable-only", action="store_true", help="compile upright and italic variable fonts only")
    parser.add_argument("--output", type=Path, default=ROOT / ".build/cuneiform-release")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING)
    logging.getLogger("glyphsLib.builder").setLevel(logging.ERROR)
    designs = prepare()
    with TemporaryDirectory() as folder:
        stage = Path(folder)
        with ProcessPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(compile_family, design, bool(slant), stage, args.variable_only)
                    for slant, design in enumerate(designs)]
            for job in jobs:
                job.result()
        shutil.copytree(stage, args.output, dirs_exist_ok=True)


if __name__ == "__main__":
    main()
