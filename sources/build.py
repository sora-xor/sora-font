"""Compile the Glyphs designs and their shared extensions into one Sora release."""

import argparse
import logging
import os
import re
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

from extensions import cyrillic, cyrillic_plus, finance, latin, latin_plus, marks, ogonek, refinements, spacing
from extensions.static_order import OrderCFFContours, normalize_ttf
from extensions.static_woff2 import encode_static
from metadata import EXPANDED_VERSION, WEIGHTS, add_stat, finish, static_name, variable_name

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("SOURCE_DATE_EPOCH", "1798243200")


def designspace(italic):
    path = ROOT / "sources" / ("sora-italic.glyphs" if italic else "sora.glyphs")
    design = glyphsLib.to_designspace(glyphsLib.GSFont(path), ufo_module=ufoLib2)
    masters = {s.location["Weight"]: s.font for s in design.sources}
    if set(masters) != {100, 400, 800} or [i.location["Weight"] for i in design.instances] != list(WEIGHTS):
        raise ValueError(f"Unexpected masters or instances in {path}")
    return design, masters


def extend_mongolian(masters, italic):
    from extensions import manchu, mongolian, mongolian_spacing

    # Localize the shared alphabet before fitting traditional Mongolian
    # exits. Manchu letters have their own joins and sidebearings.
    mongolian.extend(masters, italic)
    manchu.extend(masters, italic)
    mongolian_spacing.finish_joins(masters)


def prepare(core=False, *, expanded=False, core_edition=False):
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
        spacing.extend(masters, slant)
        if core_edition:
            from extensions import core_latin
            core_latin.extend(masters, slant)
        if expanded:
            from extensions import everyday, latin_more, small_caps
            everyday.extend(masters, slant)
            latin_more.extend(masters, slant)
            small_caps.extend(masters, slant)
        if not core:
            from extensions import (amharic, arabic, bengali, burmese, cuneiform, devanagari,
                                    dzongkha, hebrew, khmer, thaana, tibetan, urdu)
            cuneiform.extend(masters, slant)
            # Urdu cursive attachment must precede the automatic mark
            # lookups inserted at the Indic feature writers' markers.
            arabic.extend(masters, slant)
            urdu.extend(masters, slant)
            if expanded:
                from extensions import arabic_more
                arabic_more.extend(masters, slant)
            variable_cursive_entries(masters)
            devanagari.extend(masters, slant)
            if expanded:
                from extensions import mixed_signs
                mixed_signs.extend(masters, slant)
            bengali.extend(masters, slant, balance=True)
            burmese.extend(masters, slant)
            hebrew.extend(masters, slant)
            khmer.extend(masters, slant)
            amharic.extend(masters, slant)
            extend_mongolian(masters, slant)
            tibetan.extend(masters, slant)
            dzongkha.extend(masters, slant)
            thaana.extend(masters, slant)
            from extensions import armenian, georgian
            armenian.extend(masters, slant)
            georgian.extend(masters, slant)
            from extensions import thai
            thai.extend(masters, slant)
    return roman, slanted


def output(font, path, *, prepare_web=None, expanded=False):
    if 0x1000 in font.getBestCmap():
        from extensions.burmese_position import apply as add_burmese_anchors
        add_burmese_anchors(font)
    multilingual = {0x12000, 0x1000, 0x1780} <= font.getBestCmap().keys()
    if multilingual:
        from extensions.main_layout import add_language_sets, apply as finish_main_layout
        from extensions.multilingual_spacing import apply as add_multilingual_spacing
        add_multilingual_spacing(font)
        # The two largest italic CFF styles can reuse the name substrings
        # already stored in the full name, ID and license notice.
        if path.name in {"Sora-BoldItalic.otf", "Sora-ExtraBoldItalic.otf"}:
            from extensions.compact_names import compact_names
            compact_names(font)
    elif 0x1000 in font.getBestCmap():
        from extensions.multilingual_spacing import apply_burmese
        apply_burmese(font)
    if 0x1000 in font.getBestCmap():
        from extensions.burmese_position import protect_run_end, refine_na_dot
        protect_run_end(font)
        refine_na_dot(font)
    if 0x0995 in font.getBestCmap():
        from extensions.bengali_spacing import apply as add_bengali_spacing
        add_bengali_spacing(font)
    if "fvar" not in font:
        if multilingual:
            finish_main_layout(font)
        # Apply static STAT values after the hinter has finished rewriting tables.
        if "fpgm" in font:
            font["head"].flags |= 1 << 3  # Integer ppem for hinted TrueType outlines.
            font["gasp"].gaspRange = {65535: 15}
            if 0x0F40 in font.getBestCmap() and 0x12000 not in font.getBestCmap():
                from extensions.tibetan import preserve_stack_shapes
                preserve_stack_shapes(font)
            if 0x1820 in font.getBestCmap() and font["OS/2"].usWeightClass >= 700:
                # In the Mongolian text tests, snapping the middle bar
                # closed one of the two counters at 12 or 15 ppem.
                for char in "вө":
                    font["glyf"][font.getBestCmap()[ord(char)]].removeHinting()
        os2 = font["OS/2"]
        add_stat(font, bool(os2.fsSelection & 1), os2.usWeightClass)
        if multilingual:
            add_language_sets(font)
    path.parent.mkdir(exist_ok=True, parents=True)
    if "fvar" in font and 0x10D0 in font.getBestCmap():
        # Static instances already merge overlaps. Keep their common
        # source unchanged and finish only the exported variable copy.
        from extensions.georgian import inset_variable_joins
        data = BytesIO()
        font.save(data)
        data.seek(0)
        with TTFont(data, lazy=True, recalcBBoxes=False, recalcTimestamp=False) as variable:
            inset_variable_joins(variable)
            if multilingual:
                # The live VF is also used to generate the statics. Keep these
                # final adjustments local to each exported font.
                finish_main_layout(variable)
                add_language_sets(variable)
            # With a lazy in-memory reader, save to a stream so fontTools
            # never needs a source filename for its overwrite check.
            with path.open("wb") as stream:
                variable.save(stream)
    else:
        font.save(path)
    # The expanded family is assembled by build_coverage.py after the
    # original positioning passes. Encode WOFF2 only from the final layout.
    if multilingual and expanded:
        print(f"Staged {path.name}", flush=True)
        return
    if multilingual and "fvar" in font:
        # Pack only the finished export, after language-specific refinements.
        # The in-memory design still supplies the independent static builds.
        from extensions.variable_packing import repack
        repack(path, path)
    elif multilingual:
        # Share identical layout data in large statics after all spacing
        # rules have been added, before encoding the corresponding webfont.
        from extensions.compact_layout import repack
        repack(path, path)
    if path.suffix == ".ttf":
        # Only compress completed binaries. Don't read older releases from fonts/.
        dest = path.parent.parent / "woff2" / path.with_suffix(".woff2").name
        dest.parent.mkdir(exist_ok=True)
        with TTFont(path, recalcTimestamp=False) as web:
            if prepare_web is not None:
                prepare_web(web)
            if "fvar" in web or 0x12000 not in font.getBestCmap():
                web.flavor = "woff2"
                if multilingual and "fvar" in web:
                    # The multilingual VFs have matching xMin/left bearings.
                    # Let WOFF2 reconstruct these from glyf on decompression.
                    from fontTools.ttLib.woff2 import WOFF2FlavorData
                    web.flavorData = WOFF2FlavorData(transformedTables={"glyf", "loca", "hmtx"})
                web.save(dest)
            else:
                dest.write_bytes(encode_static(web))
    print(f"Built {path.name}", flush=True)


def clean_static_contours(font):
    """Remove points collapsed by overlap removal and whole-unit rounding."""
    from extensions.static_contours import clean_joins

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
        check_joins = False
        for end in glyph.endPtsOfContours:
            # Flattened joins can still have four or more point indices
            # after rounding into just two distinct coordinates.
            count = len(set(points[start:end + 1]))
            if count < 3:
                remove.extend(range(start, end + 1))
            else:
                check_joins |= count == 3 or count != end - start + 1
                # Compare the closing edge too. Keep the starting point so
                # the overlap flag on the first contour stays attached.
                last = end
                while flags[last] & flags[start] & 1 and points[last] == points[start]:
                    last -= 1
                for i in range(start + 1, last + 1):
                    if flags[i] & flags[i - 1] & 1 and points[i] == points[i - 1]:
                        remove.append(i)
                    elif (i >= start + 2 and flags[i] & flags[i - 2] & 1 and not flags[i - 1] & 1
                          and points[i] == points[i - 1] == points[i - 2]):
                        # A whole quadratic can round to one point, e.g. U+0657.
                        remove.extend((i - 1, i))
                remove.extend(range(last + 1, end + 1))
                ends.append(end - len(remove))
            start = end + 1
        if remove:
            for i in reversed(remove):
                del points[i], flags[i]
            glyph.endPtsOfContours = ends
            glyph.numberOfContours = len(ends)
        if check_joins:
            clean_joins(glyph)


def variable_cursive_entries(masters):
    """Keep Urdu entry anchors and Bengali value records in one variable GPOS."""
    # Differing feature files force ufo2ft to compile static tables before
    # interpolation. The Bengali contextual rules require a variable table.
    # Urdu entries sit exactly at the advance width of the connected glyph.
    def entry(match):
        name = match[1]
        values = " ".join(f"wght={w}:{round(masters[w][name].width)}" for w in sorted(masters))
        return f"pos cursive {name} <anchor ({values}) "

    for master in masters.values():
        master.features.text = re.sub(r"pos cursive (\S+\.(?:ur|level)) <anchor \d+ ",
                                      entry, master.features.text)


def compile_family(design, italic, dest, variable_only, japanese=None, korean=None,
                   simplified_chinese=None, traditional_chinese=None, egyptian=None, family_name="Sora",
                   deep_tibetan=False, mongolian_text=False, expanded=False):
    # Android 8's hinted renderer applies advances twice when HVAR is
    # combined with sparse gvar tuples. Write explicit deltas for Urdu.
    vf = compileVariableTTF(design, useProductionNames=True, flattenComponents=True,
                            optimizeGvar=family_name != "Sora Urdu")
    refinements.align_quadratics(vf)
    setMacOverlapFlags(vf["glyf"])
    has_cuneiform = 0x12000 in vf.getBestCmap()
    has_mongolian = 0x1820 in vf.getBestCmap()
    # The compact Divehi builds share U+25CC with the full family. Order
    # its twelve dots identically before hinting or CFF subroutinization.
    order_static_contours = has_cuneiform or 0x0780 in vf.getBestCmap()
    if has_mongolian:
        from extensions import mongolian
        mongolian.prune(vf)
    finish(vf, 400, italic, family_name, mongolian_text=mongolian_text)
    if mongolian_text:
        from extensions.mongolian_text import add_optical_size
        add_optical_size(vf)
        add_stat(vf, italic)
    if deep_tibetan:
        from extensions.tibetan import deep_metrics
        deep_metrics(vf)
    if egyptian:
        from build_egyptian import extend
        from egyptian_subset import remove_coretext_probes
        extend(vf, egyptian, italic)
        output(vf, dest / "variable" / (variable_name(italic, egyptian=True) + ".ttf"),
               prepare_web=remove_coretext_probes)
        return
    if korean:
        from build_korean import extend
        extend(vf, italic, korean, expanded=expanded)
        output(vf, dest / "variable" / (variable_name(italic, korean=True) + ".ttf"))
        return
    if japanese or simplified_chinese or traditional_chinese:
        if japanese:
            from build_japanese import build_font
        elif traditional_chinese:
            from build_traditional_chinese import build_font
        else:
            from build_chinese import build_font
        base = BytesIO()
        vf.save(base)
        base.seek(0)
        name = variable_name(italic, japanese=bool(japanese), simplified_chinese=bool(simplified_chinese),
                             traditional_chinese=bool(traditional_chinese))
        options = {"expanded": expanded} if japanese else {}
        with build_font(base, japanese or simplified_chinese or traditional_chinese, italic, **options) as cjk:
            if traditional_chinese:
                from extensions.tc_finish import finish_pair
                base.seek(0)
                with build_font(base, traditional_chinese, italic, extension=True) as extra:
                    finish_pair(cjk, extra, italic)
                    output(extra, dest / "variable" / (name.replace("SoraTC", "SoraTCExt") + ".ttf"))
            output(cjk, dest / "variable" / (name + ".ttf"))
        return
    export = vf
    if family_name == "Sora Urdu":
        from extensions.urdu_office import bold_attachments
        export = bold_attachments(vf)
    output(export, dest / "variable" / (variable_name(italic) + ".ttf"), expanded=expanded)
    if variable_only:
        return

    interpolator = Instantiator.from_designspace(design)
    for instance in design.instances:
        weight = instance.location["Weight"]
        stem = static_name(weight, italic)
        ttf = instantiateVariableFont(vf, {"wght": weight, **({"opsz": 14} if mongolian_text else {})},
                                      overlap=OverlapMode.REMOVE)
        clean_static_contours(ttf)
        if 0x10D0 in ttf.getBestCmap():
            from extensions.georgian import clean_static_joins
            clean_static_joins(ttf)
        if order_static_contours:
            normalize_ttf(ttf)
        if has_mongolian:
            mongolian.prune(ttf)
        finish(ttf, weight, italic, family_name, mongolian_text=mongolian_text)
        if deep_tibetan:
            deep_metrics(ttf)
        del ttf["prep"]
        data = BytesIO()
        ttf.save(data)
        hinted = ttfautohint(in_buffer=data.getvalue(), no_info=True,
                            windows_compatibility=True, epoch=int(os.environ["SOURCE_DATE_EPOCH"]))
        output(TTFont(BytesIO(hinted), recalcTimestamp=False), dest / "ttf" / (stem + ".ttf"),
               expanded=expanded)
        ufo = interpolator.generate_instance(instance)
        if "ka-beng" in ufo:
            from extensions.bengali import static_positions
            static_positions(ufo, weight)
        # CFF decomposes composites. Omit the now unused caron component.
        ufo.lib.setdefault("public.skipExportGlyphs", []).append("caroncomb.alt")
        otf = compileOTF(ufo, useProductionNames=True, removeOverlaps=True, overlapsBackend="pathops",
                         filters=[..., OrderCFFContours()] if order_static_contours else None)
        if has_mongolian:
            mongolian.prune(otf)
        if not {0x12000, 0x0F00, 0x0995}.isdisjoint(otf.getBestCmap()):
            from extensions.cuneiform import clean_cff
            clean_cff(otf)
        if "uni0628.ur" in ufo:
            from extensions.nastaliq import set_static_entries
            set_static_entries(otf)
        finish(otf, weight, italic, family_name, mongolian_text=mongolian_text)
        if mongolian_text:
            from extensions.mongolian_text import position_dagalga
            position_dagalga(otf)
        if deep_tibetan:
            deep_metrics(otf)
        output(otf, dest / "otf" / (stem + ".otf"), expanded=expanded)


def check_static_coverage(stage, destination):
    """Keep a variable-only rebuild from publishing a mixed Sora family."""
    for italic in (False, True):
        variable = stage / "variable" / (variable_name(italic) + ".ttf")
        if not variable.exists():  # Separately named, variable-only companion family.
            continue
        with TTFont(variable, lazy=True) as font:
            coverage = set(font.getBestCmap())
        for weight in WEIGHTS:
            stem = static_name(weight, italic)
            for fmt in ("ttf", "otf", "woff2"):
                path = destination / fmt / f"{stem}.{fmt}"
                if path.exists():
                    with TTFont(path, lazy=True) as font:
                        if coverage != font.getBestCmap().keys():
                            raise ValueError(
                                f"{variable.name} and {path} would have different character sets. "
                                "Rebuild without --variable-only or use --output for a separate proof."
                            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    family = parser.add_mutually_exclusive_group()
    family.add_argument("--core", action="store_true", help="Latin and Cyrillic release for Google Fonts review")
    family.add_argument("--urdu", action="store_true",
                        help="Sora core with Urdu and Arabic, default to the Urdu cascade")
    family.add_argument("--arabic", action="store_true",
                        help="Sora core with Arabic and Urdu, default to level Arabic joins")
    family.add_argument("--arabic-thaana", action="store_true",
                        help="Compact Latin, Cyrillic, Arabic, Urdu and Thaana family")
    family.add_argument("--bengali", action="store_true", help="Sora core with Bengali letters, conjuncts and figures")
    family.add_argument("--burmese", action="store_true", help="Sora core with Myanmar shaping and outlines")
    family.add_argument("--cuneiform", action="store_true", help="Sora core with the cuneiform repertoire")
    family.add_argument("--thaana", "--divehi", action="store_true",
                        help="Sora core with Divehi letters, marks, punctuation and figures")
    family.add_argument("--georgian", action="store_true", help="Sora core with Mkhedruli, Mtavruli and the lari sign")
    family.add_argument("--armenian", action="store_true", help="Sora Armenian with the Latin and Cyrillic core")
    family.add_argument("--hebrew", action="store_true", help="Sora core with Hebrew letters, points and accents")
    family.add_argument("--mongolian", action="store_true", help="Sora core with Mongolian, Manchu and small optical sizes")
    family.add_argument("--manchu", action="store_true", help="Sora core with Manchu and Mongolian, weight axis only")
    family.add_argument("--tibetan", action="store_true",
                        help="Sora core with Tibetan and Dzongkha forms and room for deep stacks")
    family.add_argument("--dzongkha", action="store_true",
                        help="Sora core with Dzongkha and Tibetan forms and compact line spacing")
    family.add_argument("--devanagari", action="store_true", help="Sora core with Devanagari shaping and figures")
    family.add_argument("--khmer", action="store_true", help="Sora core with Khmer text and symbols")
    family.add_argument("--amharic", action="store_true", help="Sora core with Ethiopic letters, marks and numerals")
    family.add_argument("--thai", action="store_true", help="Sora core with Thai letters, marks and figures")
    family.add_argument("--simplified-chinese", "--chinese", action="store_true",
                        help="build the Sora SC variable TTFs and WOFF2s")
    family.add_argument("--traditional-chinese", action="store_true",
                        help="build Sora TC with Taiwan and Hong Kong forms")
    family.add_argument("--japanese", action="store_true", help="build the Sora JP variable TTFs and WOFF2s")
    family.add_argument("--egyptian", action="store_true", help="build Sora Egyptian variable TTFs and WOFF2s")
    family.add_argument("--korean", action="store_true", help="build the Sora KR variable TTFs and WOFF2s")
    parser.add_argument("--expanded", action="store_true",
                        help="add the new Latin, Arabic and symbol masters (use build_coverage.py for all scripts)")
    parser.add_argument("--variable-only", action="store_true", help="quick proof build of both variable fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "fonts")
    parser.add_argument("--serial", action="store_true", help="build one style at a time")
    parser.add_argument("--sources", type=Path, help="also export the extended UFO masters and designspaces")
    args = parser.parse_args()
    if args.expanded and not (args.core or args.cuneiform or args.arabic or args.arabic_thaana or args.japanese or args.korean
                              or not any(getattr(args, action.dest) for action in family._group_actions)):
        parser.error("--expanded supports the multilingual, core, Arabic, cuneiform, JP and KR builds")
    if args.expanded and args.output.resolve() == ROOT / "fonts":
        args.output = ROOT / ".build" / ("coverage-" + EXPANDED_VERSION) / "intermediate"
    logging.basicConfig(level=logging.WARNING)
    logging.getLogger("glyphsLib.builder").setLevel(logging.ERROR)
    korean = None
    if args.korean:
        from build_korean import korean_source
        korean = korean_source()
    japanese = None
    if args.japanese:
        from build_japanese import japanese_source
        japanese = japanese_source()
    egyptian = None
    if args.egyptian:
        from build_egyptian import egyptian_source
        egyptian = egyptian_source()
    chinese = args.simplified_chinese or args.traditional_chinese
    tibetan_family = args.tibetan or args.dzongkha
    include_arabic = args.urdu or args.arabic or args.arabic_thaana
    # Both editions share the script and shaping. The Manchu package keeps
    # its original single weight axis and the standard text drawings.
    mongolian_script = args.mongolian or args.manchu
    designs = prepare(core=args.core or args.armenian or args.thaana or args.thai or args.hebrew or tibetan_family or mongolian_script or include_arabic or args.bengali or args.burmese or args.cuneiform or args.devanagari or args.khmer
                      or args.georgian or args.amharic or args.japanese or args.korean or args.egyptian or chinese,
                      expanded=args.expanded and not (japanese or korean),
                      core_edition=args.core and not args.expanded)
    if mongolian_script:
        for slant, design in enumerate(designs):
            masters = {s.location["Weight"]: s.font for s in design.sources}
            # As in the full build, leave the generated curves out of the
            # cleanup pass for open corners in the original Glyphs drawings.
            for font in masters.values():
                for spec in font.lib.get("com.github.googlei18n.ufo2ft.filters", []):
                    if spec["name"] == "eraseOpenCorners":
                        spec["include"] = sorted(font.keys())
            extend_mongolian(masters, bool(slant))
    if tibetan_family:
        from extensions import dzongkha, tibetan
        for slant, design in enumerate(designs):
            masters = {s.location["Weight"]: s.font for s in design.sources}
            tibetan.extend(masters, bool(slant), deep=args.tibetan)
            dzongkha.extend(masters, bool(slant), deep=args.tibetan)
    if args.thaana:
        from extensions import arabic_figures, thaana
        for slant, design in enumerate(designs):
            masters = {s.location["Weight"]: s.font for s in design.sources}
            arabic_figures.extend(masters, bool(slant))
            thaana.extend(masters, bool(slant))
    if args.georgian:
        from extensions import georgian
        for slant, design in enumerate(designs):
            georgian.extend({s.location["Weight"]: s.font for s in design.sources}, bool(slant))
    if args.armenian:
        from extensions import armenian
        for slant, design in enumerate(designs):
            armenian.extend({s.location["Weight"]: s.font for s in design.sources}, bool(slant))
    if args.hebrew:
        from extensions import hebrew
        for slant, design in enumerate(designs):
            hebrew.extend({s.location["Weight"]: s.font for s in design.sources}, bool(slant))
    if args.thai:
        from extensions import thai
        for slant, design in enumerate(designs):
            thai.extend({s.location["Weight"]: s.font for s in design.sources}, bool(slant))
    if args.amharic:
        from extensions import amharic
        for slant, design in enumerate(designs):
            amharic.extend({s.location["Weight"]: s.font for s in design.sources}, bool(slant))
    if args.devanagari:
        from extensions import devanagari
        for slant, design in enumerate(designs):
            devanagari.extend({s.location["Weight"]: s.font for s in design.sources}, bool(slant))
    if args.khmer:
        from extensions import khmer
        for slant, design in enumerate(designs):
            khmer.extend({s.location["Weight"]: s.font for s in design.sources}, bool(slant))
    if include_arabic:
        from extensions import arabic, urdu
        for slant, design in enumerate(designs):
            masters = {source.location["Weight"]: source.font for source in design.sources}
            # As in the full build, apply Glyphs' corner cleanup only to the
            # original outlines to keep the italic curves compatible across masters.
            for font in masters.values():
                for spec in font.lib.get("com.github.googlei18n.ufo2ft.filters", []):
                    if spec["name"] == "eraseOpenCorners":
                        spec["include"] = sorted(font.keys())
            arabic.extend(masters, bool(slant))
            urdu.extend(masters, bool(slant), default_urdu=args.urdu)
            if args.expanded:
                from extensions import arabic_more
                arabic_more.extend(masters, bool(slant))
            if args.arabic_thaana:
                # Arabic already supplied the shared digits and punctuation.
                from extensions import thaana
                thaana.extend(masters, bool(slant))
    if args.bengali:
        from extensions import bengali
        for slant, design in enumerate(designs):
            bengali.extend({s.location["Weight"]: s.font for s in design.sources}, bool(slant))
    if args.burmese:
        from extensions import burmese
        for slant, design in enumerate(designs):
            burmese.extend({s.location["Weight"]: s.font for s in design.sources}, bool(slant))
    if args.cuneiform:
        from extensions import cuneiform
        for slant, design in enumerate(designs):
            cuneiform.extend({s.location["Weight"]: s.font for s in design.sources}, bool(slant))
    simplified_chinese = traditional_chinese = None
    if args.traditional_chinese:
        from build_traditional_chinese import traditional_chinese_source
        traditional_chinese = traditional_chinese_source()
    if args.simplified_chinese:
        from build_chinese import chinese_source
        simplified_chinese = chinese_source()
    if chinese:
        from extensions import pinyin
        for slant, design in enumerate(designs):
            masters = {s.location["Weight"]: s.font for s in design.sources}
            pinyin.extend(masters, bool(slant))
            if args.simplified_chinese:
                from extensions import sc_text
                sc_text.prepare(masters)
    with TemporaryDirectory() as folder:
        stage = Path(folder)
        if args.sources:
            for slant, design in enumerate(designs):
                family = "Sora-Italic" if slant else "Sora"
                directory = args.sources / family
                directory.mkdir(parents=True, exist_ok=True)
                for master in design.sources:
                    master.filename = static_name(master.location["Weight"], slant) + ".ufo"
                    master.path = str((directory / master.filename).resolve())
                    master.font.save(master.path, overwrite=True)
                design.write(directory / f"{family}.designspace")
        family_name = "Sora Urdu" if args.urdu else "Sora Burmese" if args.burmese else "Sora"
        if args.amharic:
            family_name = "Sora Amharic"
        if args.armenian:
            family_name = "Sora Armenian"
        if args.georgian:
            family_name = "Sora Georgian"
        if args.devanagari:
            family_name = "Sora Devanagari"
        if args.bengali:
            family_name = "Sora Bengali"
        options = dict(family_name=family_name, japanese=japanese, egyptian=egyptian, korean=korean, simplified_chinese=simplified_chinese,
                       traditional_chinese=traditional_chinese, deep_tibetan=args.tibetan,
                       mongolian_text=args.mongolian, expanded=args.expanded)
        if args.serial:
            for slant, design in enumerate(designs):
                compile_family(design, bool(slant), stage, args.variable_only, **options)
        else:
            with ProcessPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(compile_family, design, bool(slant), stage, args.variable_only, **options)
                        for slant, design in enumerate(designs)]
                for job in jobs:
                    job.result()
        if args.variable_only and args.output.resolve() == ROOT / "fonts":
            check_static_coverage(stage, args.output)
        shutil.copytree(stage, args.output, dirs_exist_ok=True)
        if args.output.resolve() == ROOT / "fonts":
            docs = ROOT / "docs" / "fonts"
            docs.mkdir(exist_ok=True, parents=True)
            for path in (stage / "woff2").glob("*[[]wght].woff2"):
                shutil.copy2(path, docs)


if __name__ == "__main__":
    main()
