"""Traditional Mongolian masters for Sora, using the Noto Sans Mongolian 3.103 UFO.

The shapes are drawn in reading order. Rotate the whole run in the layout
engine. Every medial form must meet the same spine at both advance edges.
See documentation/Mongolian.md for provenance and shaping tests.
"""

import re
from copy import deepcopy
from functools import cache
from math import radians, tan
from pathlib import Path
from plistlib import loads
from zipfile import ZipFile

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.ufoLib.glifLib import readGlyphFromString
from ufoLib2 import Font
from ufoLib2.objects import Component

from .mongolian_optical import adjust
from .mongolian_spacing import apply_cyrillic_spacing

_WEIGHTS = (100, 400, 800)
_SKEW = tan(radians(9))
# Give the heavier bowls more space along the direction of writing.
_WIDTH = (.98, 1.045, 1.14)
_DIGITS = tuple(f"u181{i}" for i in range(10))
_SELECTORS = {"fvs1": 0x180B, "fvs2": 0x180C, "fvs3": 0x180D, "fvs4": 0x180F}
_SHARED = {"zwj": "uni200D", "zwnj": "uni200C", "nnbsp": "uni202F",
           "u2018": "quoteleft", "u2019": "quoteright", "u201C": "quotedblleft",
           "u201D": "quotedblright", "u25CC": "uni25CC"}


@cache
def _source():
    # Read only the default layer. The original component tree and features
    # stay together in an editable, standard zipped UFO.
    source = Font()
    with ZipFile(Path(__file__).with_suffix(".ufoz")) as archive:
        def read(path):
            return archive.read("NotoSansMongolian.ufo/" + path)

        source.lib.update(loads(read("lib.plist")))
        source.features.text = read("features.fea").decode("utf-8")
        for name, filename in loads(read("glyphs/contents.plist")).items():
            glyph = source.newGlyph(name)
            readGlyphFromString(read("glyphs/" + filename), glyph, glyph.getPointPen())
            # Offset all exteriors in the same direction. A few of the
            # source drawings have the opposite winding, including counters.
            pen = AreaPen()
            for contour in glyph:
                contour.draw(pen)
            if pen.value < 0:
                contours, glyph.contours = glyph.contours, []
                reverse = ReverseContourPen(glyph.getPen())
                for contour in contours:
                    contour.draw(reverse)
    return source


def _layout(source):
    # Keep the five mong language systems. DFLT in the standalone source
    # declares each lookup, then mong references it. Lift the declarations
    # out of DFLT so these joining rules don't run in unrelated scripts.
    languages, rules = source.features.text.split("@fvs1 =", 1)
    rules = re.sub(r"feature (\w+) \{\n    script DFLT;\n    language dflt;\n(.*?)\n\} \1;",
                   r"\2", "@fvs1 =" + rules, flags=re.S)
    # Retain the source's vert substitutions for CJK punctuation. Use
    # Sora's own quotes, dotted circle, spaces and joining controls.
    rules = re.sub(r"(?<![\w.])(?:zwj|zwnj|nnbsp|u201[89CD])(?![\w.])",
                   lambda m: _SHARED[m[0]], rules)
    # Only a suffix that has passed the contextual shaping rules gets
    # this spacing. Leave a literal no-break space and Latin spacing alone.
    rules = rules.replace("by nbspace mvs.ignored;", "by space.suffix mvs.ignored;")
    # The source's mark lookup attaches all three Ali Gali signs at (0,0).
    # Keep it alongside ufo2ft's automatic Latin and other mark features.
    bases = re.search(r"pos base \[([^]]+)\]", rules)[1].split()
    bases = [name for name in bases if _keep(name)] + ["uni25CC"]
    rules = re.sub(r"pos base \[[^]]+\]", "pos base [" + " ".join(bases) + "]", rules)
    rules = rules.replace("feature mark {", "feature mark {\n    # Automatic Code", 1)
    return languages.strip(), rules


def _keep(name):
    return name not in _SHARED and name not in {"space", "nbspace", "u00B7", "u2014", "u2026"}


def _offset(contour, amount):
    """Move along the bisector of the incoming and outgoing tangents.

    Keep each cubic handle on its tangent. Limit the miter on sharp inside
    turns and protect the short overlap beyond the start of a joining stroke.
    """
    points = [complex(p.x, p.y) for p in contour]
    delta = [0j] * len(points)
    for i, p in enumerate(contour):
        if p.type is None:
            continue
        j = (i + 1) % len(points)
        a, b = points[i] - points[i - 1], points[j] - points[i]
        if not a or not b:
            continue
        a, b = a / abs(a), b / abs(b)
        shift = -1j * amount * (a + b) / max(.65, 1 + (a.conjugate() * b).real)
        if p.y in (364, 444):
            # Both sides of the 80-unit source spine move symmetrically.
            dy = amount if p.y == 444 else -amount
            shift = complex(0 if p.x <= 0 else shift.real, dy)
        delta[i] = shift
        if contour[i - 1].type is None:
            delta[i - 1] = shift
        if contour[j].type is None:
            delta[j] = shift

    # Small flats at the inside of a fork (some as short as four units)
    # must not turn inside out as the strokes thicken. Move the two ends
    # together, carrying their handles, before the Glyphs corner filter.
    for i, p in enumerate(contour):
        if p.type != "line":
            continue
        edge = points[i] - points[i - 1]
        if not edge or abs(edge) > 90:
            continue
        unit = edge / abs(edge)
        length = abs(edge) + ((delta[i] - delta[i - 1]) * unit.conjugate()).real
        if length < 3:
            correction = unit * (3 - length) / 2
            delta[i - 1] -= correction
            delta[i] += correction
            if contour[i - 2].type is None:
                delta[i - 2] -= correction
            j = (i + 1) % len(points)
            if contour[j].type is None:
                delta[j] += correction
    return delta


def _figure_offsets(contour, amount, name):
    delta = _offset(contour, amount)
    for i, p in enumerate(contour):
        if p.type != "line":
            continue
        q = contour[i - 1]
        # Keep the flat cuts on the cap line, baseline and ends of strokes.
        if p.y == q.y:
            dy = amount if p.x < q.x else -amount
            for j in (i - 1, i):
                delta[j] = complex(delta[j].real, dy)
        if p.x == q.x:
            dx = amount if p.y > q.y else -amount
            for j in (i - 1, i):
                delta[j] = complex(dx, delta[j].imag)
    if name == "u1815":
        # The two inner curves leading into the apex must taper evenly.
        # Let the apex descend as the diagonals thicken, preserving the
        # space between the handles at the heavy end of the axis.
        for j, factor in enumerate((.54, .48, .29, 0, -.29, -.48, -.54), start=4):
            delta[j] = complex(amount * factor, -amount * (1.2 if j == 7 else .35))
    elif name == "u1816":
        # The short shoulder must still run left into the stem as it
        # thickens. A reversed curve here leaves a sliver in bold sixes.
        end = contour[9].x + delta[9].real
        start = max(end + 10, contour[6].x + delta[6].real)
        y = contour[6].y + delta[6].imag
        for j in range(6, 10):
            x = start + (end - start) * (j - 6) / 3
            delta[j] = complex(x - contour[j].x, y - contour[j].y)
    return delta


def _draw(glyph, index, skew):
    scale = _WIDTH[index]
    # Zhi and chi reuse their initial drawings inside words, as does the
    # final FI syllable. Remove the initial sidebearing at these joins.
    if glyph.name in ("u1841.Zr.init._medi", "u1841.Zr.init._fina", "u1839_u1822.FI.fina"):
        glyph.move((-45, 0))
        glyph.width -= 45
    elif glyph.name in ("u1842.Cr.init._medi", "u1842.Cr.init._fina"):
        glyph.move((-82, 0))
        glyph.width -= 82
    advance = glyph.width
    glyph.width = round(glyph.width * scale)
    for component in glyph.components:
        # All components are translations along the spine.
        component.transformation = (1, 0, 0, 1, round(component.transformation.dx * scale), 0)
    if not glyph.contours:
        return

    # Fit the 404-unit joining axis to Sora's mid-cap line. The long tails
    # sit within its descenders. Give the tall Ali Gali signs their own zones.
    sy, origin = .9, 365 - .9 * 404
    # A 40-unit spine in Thin survives the split across two pixel rows
    # at text sizes. Keep the same thickness in the hand-drawn loops.
    amount = (-18, 4, 24)[index]
    if glyph.name in _DIGITS:
        amount = (-24, 3, 27)[index]
        sy = 730 / (715 + 2 * amount)
        origin = amount * sy
    elif glyph.name in ("u1885", "u1886"):
        sy = .36 if glyph.name == "u1886" else .68
        origin = 972 - 1000 * sy
        amount = (-9, 1, 8)[index]
    elif glyph.name == "u18A9":
        sy, origin = .76, -5
    elif glyph.name.startswith(("fvs", "mvs")):
        amount = 0  # Diagnostic drawings for invalid selector sequences.

    if glyph.name in _DIGITS:
        shifts = [_figure_offsets(c, amount, glyph.name) for c in glyph]
    else:
        shifts = [_offset(c, amount) for c in glyph]
        adjust(glyph, index, shifts)
        if index == 0 and glyph.name in ("_Sz.fina", "_Nx.fina"):
            # The entry of final SA + FVS1 and NA + FVS3 must reach
            # round exits such as BA even at the thinnest weight.
            contour = glyph.contours[0]
            apex = next(j for j, p in enumerate(contour) if p.y == 444)
            for j in range(apex - 1, apex + 4):
                shifts[0][j] += 22
    for contour, offsets in zip(glyph, shifts, strict=True):
        for i, (p, d) in enumerate(zip(contour, offsets)):
            x, y = p.x + d.real, p.y + d.imag
            if p.y in (364, 444) and p.x - advance in (20, 30, 31):
                # A thin round entry recedes from the edge of its advance.
                # Carry the preceding spine into it at every weight.
                x = advance + (44, 36, 32)[index]
            if p.type and p.y in (74, 96):
                # Broaden the common tapered tooth into a flat stem end.
                for other in (contour[i - 1], contour[(i + 1) % len(contour)]):
                    if other.y == p.y and abs(other.x - p.x) == 66:
                        x += 8 if other.x < p.x else -8
            y = y * sy + origin
            p.x, p.y = round(x * scale + skew * (y - 365)), round(y)


def _bowl(glyph, index, skew):
    """Draw the common O/U loop with the full lower shoulders of Sora o."""
    initial = glyph.name == "_O.init"
    glyph.clearContours()
    pen = glyph.getPen()
    radius = (191, 210, 241)[index]
    left = (56, 47, 33)[index] if initial else 0
    center, right = left + radius, left + 2 * radius
    stem, bar = (38, 88, 143)[index], (37, 80, 117)[index]
    foot = (51, 28, 2)[index]
    bottom, top = 365 - (20, 40, 58)[index], 365 + (20, 40, 58)[index]
    end = glyph.width + (43, 38, 36)[index]

    def pt(x, y):
        return round(x + skew * (y - 365)), round(y)

    def half(r, y, side):
        # Separate tension at the tangent and apex, as in the Latin master.
        h = 226 - y
        c = center
        pen.curveTo(pt(c + side * .64 * r, y), pt(c + side * r, 226 - .52 * h), pt(c + side * r, 226))

    pen.moveTo(pt(center, foot))
    half(radius, foot, 1)
    pen.curveTo(pt(right, 262), pt(right - 6, bottom - 26), pt(right - 18, bottom))
    pen.lineTo(pt(end, bottom))
    pen.lineTo(pt(end, top))
    if initial:
        pen.lineTo(pt(left + 39, top))
        pen.curveTo(pt(left + 13, top - 47), pt(left, 294), pt(left, 226))
    else:
        pen.lineTo(pt(0, top))
        pen.lineTo(pt(0, bottom))
        pen.lineTo(pt(18, bottom))
        pen.curveTo(pt(6, bottom - 26), pt(0, 262), pt(0, 226))
    pen.curveTo(pt(left, 226 - .52 * (226 - foot)), pt(center - .64 * radius, foot), pt(center, foot))
    pen.closePath()

    inside = foot + bar
    pen.moveTo(pt(center, inside))
    half(radius - stem, inside, -1)
    pen.curveTo(pt(left + stem, 256), pt(left + stem + 6, bottom - 20), pt(left + stem + 14, bottom))
    pen.lineTo(pt(right - stem - 14, bottom))
    pen.curveTo(pt(right - stem - 6, bottom - 20), pt(right - stem, 256), pt(right - stem, 226))
    pen.curveTo(pt(right - stem, 226 - .52 * (226 - inside)), pt(center + .64 * (radius - stem), inside), pt(center, inside))
    pen.closePath()


def _cjk_punctuation(glyph, index, skew):
    """Fit the shared punctuation to Sora's spine and preserve paired widths."""
    name = glyph.name.removesuffix(".vert")
    if name == "u3000":
        glyph.width = 1000
        return

    # The source fits brackets to Mongolian text in reading order. Its
    # vertical alternates turn about (322, 380) in a full-em cell.
    vertical = glyph.name.endswith(".vert")
    center = 322 if vertical else glyph.width / 2
    if vertical or name.startswith("uFF"):
        glyph.width = 1000
    else:
        glyph.width = round(glyph.width * _WIDTH[index])

    # White corner brackets have only 33 units of wall around the opening.
    # Limit thinning there and keep the double angles and ring open in bold.
    if name in ("u300E", "u300F"):
        amount = (-8, 2, 18)[index]
    elif name in ("u3002", "u300A", "u300B", "uFF3B", "uFF3D"):
        amount = (-13, 3, 20)[index]
    else:
        amount = (-19, 5, 24)[index]
    for contour in glyph:
        offsets = _offset(contour, amount)
        for p, d in zip(contour, offsets, strict=True):
            y = .9 * (p.y + d.imag - 380)
            x = .9 * (p.x + d.real - center)
            p.x, p.y = round(glyph.width / 2 + x + skew * y), round(365 + y)


def _punctuation(font, glyph, index, skew):
    # The ellipsis, comma, full stop, colon and four dots use the period
    # from this very master, centred on and around the joining stroke.
    dot = font["period"].contours[0]
    x0 = sum(p.x for p in dot) / len(dot)
    y0 = sum(p.y for p in dot) / len(dot)
    for i, original in enumerate(glyph.contours):
        x = (original[0].x + 1) * _WIDTH[index]
        y = 365 + (original[3].y - 407) * .9
        if glyph.name == "u1804" and index == 2:
            # Keep a pixel of white between the colon dots at 12 px.
            y = 365 + (y - 365) * 1.13
        elif glyph.name == "u1805" and index == 2:
            # Keep all four square dots distinct even in ExtraBold.
            y = 365 + (y - 365) * 1.26
        contour = deepcopy(dot)
        # Match the square Latin period, with gentler weight gain. The
        # unmodified Thin dot covers less than half a pixel at 12 px.
        scale = (1.75, 1.04, .88)[index]
        for point in contour:
            point.x = round(x + skew * (y - 365) + (point.x - x0) * scale)
            point.y = round(y + (point.y - y0) * scale)
        glyph.contours[i] = contour


def _figures(font, index, skew):
    # Share the Latin zero's shoulders, overshoot and corrected counter.
    zero = font["u1810"]
    zero.contours = deepcopy(font["zero"].contours)
    zero.width = font["zero"].width
    width = font["zero.tnum"].width
    for name in _DIGITS:
        if name != "u1810":
            glyph = font[name]
            xs = [p.x - skew * (p.y - 365) for c in glyph for p in c]
            margin = (63, 51, 34)[index]
            glyph.move((round(margin - min(xs)), 0))
            glyph.width = round(max(xs) - min(xs)) + 2 * margin
        alternate = font[name].copy(name=name + ".tnum")
        alternate.unicodes = []
        if name == "u1810":
            alternate.contours = deepcopy(font["zero.tnum"].contours)
        else:
            # Three and five are particularly broad. Keep the same italic
            # angle when fitting them into a single financial column.
            points = [p for contour in alternate for p in contour]
            xs = [p.x - skew * (p.y - 365) for p in points]
            center = (min(xs) + max(xs)) / 2
            scale = min(1, (width - 80) / (max(xs) - min(xs)))
            for p, x in zip(points, xs):
                p.x = round(width / 2 + (x - center) * scale + skew * (p.y - 365))
        alternate.width = width
        font.addGlyph(alternate)


def extend(masters, italic):
    source = _source()
    languages, rules = _layout(source)
    tabular = "\n".join(f"sub {name} by {name}.tnum;" for name in _DIGITS)
    # Encoded variation selectors are nonspacing marks. The source's
    # diagnostic glyphs must remain bases while the contextual rules
    # decide whether to consume them. Otherwise IgnoreMarks can form
    # ligatures across an invalid selector, e.g. BA + FVS3 + A.
    selectors = "\n".join(f"sub uni{cp:04X} by {name};" for name, cp in _SELECTORS.items())
    # Register the four Unicode inputs with every language system, including
    # the explicit MNG, MCH, SIB and TOD systems used by shaping engines.
    rules = "feature ccmp {\n" + selectors + "\n} ccmp;\n" + rules
    # A Latin or Cyrillic abbreviation can put its closing parenthesis
    # in a separate shaping run. Use the same orientation in those runs
    # when the surrounding paragraph has Mongolian as its language.
    languages += "\nlanguagesystem latn MNG;\nlanguagesystem cyrl MNG;"
    # Set Mongolian word spacing independently of optional pair kerning.
    # Latin spaces narrow with weight, while our joined forms grow wider.
    rules += """
lookup MongolianParentheses {
    sub uniFE35 by uFF08;
    sub uniFE36 by uFF09;
} MongolianParentheses;

feature ccmp {
    script mong;
    language dflt;
    sub space by space.mong;
    lookup MongolianParentheses;
    language MNG;
    language MCH;
    language SIB;
    language TOD;
    script latn;
    language MNG;
    lookup MongolianParentheses;
    script cyrl;
    language MNG;
    lookup MongolianParentheses;
} ccmp;
"""
    skew = _SKEW if italic else 0
    for index, weight in enumerate(_WEIGHTS):
        font = masters[weight]
        for cp in (0x200C, 0x200D):
            name = f"uni{cp:04X}"
            if name not in font:
                font.newGlyph(name).unicodes = [cp]
        for original in source:
            if not _keep(original.name):
                continue
            glyph = original.copy()
            if glyph.name == "mvs":
                # An isolated vowel separator must not print a diagnostic
                # box. Valid contexts select mvs.narrow or mvs.ignored.
                glyph.clear()
                glyph.width = 0
            elif glyph.name.startswith(("u30", "uFF")):
                _cjk_punctuation(glyph, index, skew)
            elif glyph.name in ("u1801", "u1802", "u1803", "u1804", "u1805"):
                glyph.width = round(glyph.width * _WIDTH[index])
                _punctuation(font, glyph, index, skew)
            else:
                _draw(glyph, index, skew)
                if glyph.name in ("_O.init", "_O.medi"):
                    _bowl(glyph, index, skew)
            font.addGlyph(glyph)
        # The separated final vowel (mvs.narrow) stays closest to its
        # stem, the suffix sits midway, and a full word has a clear break.
        font.newGlyph("space.suffix").width = (128, 140, 156)[index]
        font.newGlyph("space.mong").width = (252, 268, 302)[index]
        # Published articles also use a separator dot in initials and
        # pre-rotated parentheses around acronyms. Retain their nominal
        # orientation outside Mongolian and reuse our existing outlines.
        for cp, base in ((0x2219, "periodcentered.case"), (0xFE35, "uFF08.vert"),
                         (0xFE36, "uFF09.vert")):
            glyph = font.newGlyph(f"uni{cp:04X}")
            glyph.unicodes = [cp]
            glyph.width = font[base].width
            glyph.components.append(Component(base))
        apply_cyrillic_spacing(font, index, italic)
        _figures(font, index, skew)
        categories = font.lib.setdefault("public.openTypeCategories", {})
        for name, kind in source.lib["public.openTypeCategories"].items():
            categories[_SHARED.get(name, name)] = kind
        for name, cp in _SELECTORS.items():
            font[name].unicodes = []
            control = font.newGlyph(f"uni{cp:04X}")
            control.unicodes = [cp]
            categories[control.name] = "mark"
        text = font.features.text.replace("languagesystem DFLT dflt;", languages, 1)
        font.features.text = text.replace("} tnum;", tabular + "\n} tnum;", 1) + "\n" + rules


def language_systems(font):
    """Remember explicit language tags before subsetting renumbers features."""
    return {
        (table, record.ScriptTag): {lang.LangSysTag for lang in record.Script.LangSysRecord}
        for table in ("GSUB", "GPOS") if table in font
        for record in font[table].table.ScriptList.ScriptRecord
    }


def restore_languages(font, languages):
    """Keep named language systems that share the script's default features."""
    from copy import deepcopy
    from fontTools.ttLib.tables.otTables import LangSysRecord

    # The subsetter folds equivalent language systems into the default.
    # Reuse the post-subset indices, leaving localized forms untouched.
    for table in ("GSUB", "GPOS"):
        if table not in font:
            continue
        for record in font[table].table.ScriptList.ScriptRecord:
            script = record.Script
            tags = languages.get((table, record.ScriptTag), set())
            missing = tags - {lang.LangSysTag for lang in script.LangSysRecord}
            if not missing or script.DefaultLangSys is None:
                continue
            for tag in missing:
                lang = LangSysRecord()
                lang.LangSysTag = tag
                lang.LangSys = deepcopy(script.DefaultLangSys)
                script.LangSysRecord.append(lang)
            script.LangSysRecord.sort(key=lambda lang: lang.LangSysTag)
            script.LangSysCount = len(script.LangSysRecord)


def prune(font):
    """Drop unused Mongolian intermediates after component flattening."""
    from fontTools.subset import Options, Subsetter

    # Keep the other scripts intact. Retain every encoded character and
    # follow all substitution and component references. CFF decomposition
    # and static overlap removal each leave different unused components.
    source = _source()
    # Only composite outlines need the short joining strokes. Subsetting
    # follows their component references in variable and unflattened glyphs.
    keep = [g for g in font.getGlyphOrder()
            if g not in source and not g.endswith(".mnc") and not g.startswith("nirugu.exit")]
    options = Options(layout_features=["*"], name_IDs=["*"], name_languages=["*"],
                      glyph_names=True, name_legacy=True, notdef_outline=True,
                      passthrough_tables=True, prune_unicode_ranges=False, prune_codepage_ranges=False)
    subset = Subsetter(options=options)
    subset.populate(glyphs=keep, unicodes=font.getBestCmap().keys())
    languages = language_systems(font)
    subset.subset(font)
    restore_languages(font, languages)
