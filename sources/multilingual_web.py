"""Make and verify on-demand variable WOFF2s for the multilingual edition."""

from io import BytesIO
from itertools import groupby, product
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import WOFF2FlavorData
from fontTools.unicodedata import category, ot_tags_from_script, script, script_extension

from check import require
from check_thaana import check_language as check_divehi_language
from extensions.mongolian import restore_languages
from metadata import variable_name
from multilingual_web_marks import add_mark_styles, language_stylesheet


# Keep related writing systems together when they share characters in a
# cluster. A block's Common and Inherited characters belong with its letters.
GROUPS = {
    "latin-cyrillic": ("Latn Cyrl", [("en", "AV office 123/45 ₿"), ("uk", "Ки́їв"),
                                     ("ba", "Башҡорт"), ("sr", "бгдпт"), ("ro", "Știință")]),
    "armenian": ("Armn", [("hy", "Հայերեն")]),
    "georgian": ("Geor", [("ka", "ქართული"), ("ka", "ᲡᲐᲥᲐᲠᲗᲕᲔᲚᲝ")]),
    "hebrew": ("Hebr", [("he", "שָׁלוֹם")]),
    "arabic-thaana": ("Arab Thaa", [("ar", "الْعَرَبِيَّة"), ("ur", "نیلا آسمان"), ("dv", "ދިވެހި"),
                                    ("dv", "ޤޫ ފޭ ޕޫ ތާ ވި ޱް")]),
    "indic": ("Deva Beng", [("hi", "खिड़की से चाँद दिखा।"), ("hi", "क्षेत्र"), ("mr", "मराठी शाळा"),
                            ("mr", "र्‍हे र्‍य"), ("hi", "क्‌ष क्‍ष क्ष"),
                            ("ne", "झरीपछि घाम लाग्यो। ५८"), ("sa", "अ॒ग्निमी॑ळे"), ("hi", "०१२३४५६७८९꠰"),
                            ("bn", "বাংলা যুক্তাক্ষর"),
                            ("bn", "চাঁদের আলো। সূর্যোদয়"), ("bn", "গৌরব"), ("bn", "৳০১২৩৪৫৬৭৮৯")]),
    "thai": ("Thai", [("th", "น้ำเงิน"), ("th", "ปู่ปลูกต้นไม้"), ("th", "ญี่ปุ่น"),
                      ("th", "ฤๅษี"), ("th", "฿๐๑๒๓๔๕๖๗๘๙")]),
    "tibetan": ("Tibt", [("bo", "བོད་ཡིག"), ("dz", "རྫོང་ཁ")]),
    "myanmar": ("Mymr", [("my", "မြန်မာစာ"), ("my", "သင်္ဂြိုလ်"), ("my", "ပေါ်ရှိ"),
                         ("my-MM", "ကြည့်ရှု"), ("my-MM", "ရွှံ့"), ("my-MM", "မြှိုက်"),
                         ("my", "စက္ကန့်၂"), ("my", "အမိန့်ညွှန်ကြားချက်")]),
    "ethiopic": ("Ethi", [("am", "አማርኛ"), ("am", "ሰማይ፣ ሀ፟"), ("am", "፻፳፫")]),
    "khmer": ("Khmr", [("km", "ខ្មែរ"), ("km", "សេរី")]),
    "mongolian": ("Mong", [("mn", "ᠮᠣᠩᠭᠣᠯ"), ("mnc", "ᠮᠠᠨᠵᡠ"),
                           ("mn", "ᠨᠡᠷ\u180eᠡ ᠲᠥᠷᠥ\u180eᠲᠡᠢ"), ("mn", "ᠲᠥᠷᠥ\u202fᠲᠡᠢ"),
                           ("mnc", "ᠮᡝᠩᡯᡳ\u202fᡳ ᠠᡩᠠᡴᡳ\u202fᠪᡝ")]),
    "cuneiform": ("Xsux Pcun Ugar Xpeo", [("sux", "𒀭𒂗𒆠"), ("uga", "𐎀𐎁"), ("peo", "𐎠𐎡")]),
}
BLOCKS = [(0x600, 0x6FF, "Arab"), (0x900, 0x9FF, "Deva"), (0x1CD0, 0x1CFF, "Deva"),
          (0xA830, 0xA839, "Deva"), (0xA8E0, 0xA8FF, "Deva"), (0xE00, 0xE7F, "Thai"), (0xF00, 0xFFF, "Tibt"),
          (0x1800, 0x18AF, "Mong")]
# These can occur inside a cluster or grapheme run. Keep a copy in each
# file, even when the character normally belongs to another CSS range.
SHARED = {0x20, 0xA0, 0x200B, 0x200C, 0x200D, 0x202F, 0x25CC, 0xFE00}
MONGOLIAN_PUNCTUATION = {0x2219, 0xFE35, 0xFE36}

# Pair positioning and mark-sensitive spacing cannot cross a webfont
# boundary. Retain the punctuation used by extensions.multilingual_spacing
# in each affected webfont, including the other half of mirrored pairs.
# The CSS ranges still assign punctuation to Latin for ordinary prose.
# sora-marks.css selects these extra copies in language-tagged passages.
RUN_PUNCTUATION = {
    "hebrew": ",;()[]{}.:!…–—«»/",
    "arabic-thaana": "!?–—«»,;()[]{}“”‘’",
    "indic": """()%/[]{}!?,;:.-–—'"«»“”‘’""",
    "thai": "()",
    "tibetan": """!-();,%"'?:/.[]{}«»“”‘’""",
    "myanmar": """%!"',;?()[]{}/“”‘’""",
    "ethiopic": ",;–—",
    "khmer": "()",
    "mongolian": "()",
}
RUN_SAMPLES = {
    "latin-cyrillic": [("ga", "B\u0307 b\u0307l"), ("ro", "ŞşŢţ"), ("az", "fi"),
                       ("en", "A\u0951 A\u0952")],
    "armenian": [("hy", "Ա\u0308")],
    "hebrew": [("he", "(וַ֚)"), ("he", "יְבָרֶכְךָ֥,"), ("he", "א\u0307 א\u0308")],
    "arabic-thaana": [("ar", "?تعرف"), ("ar", ",لِآثَارِ"), ("ur", "ئ—"),
                      ("ar", "(نَحْنُ)"), ("ar", "(تُفَّاحٌ)")],
    "indic": [("hi", "हूँ)"), ("hi", "में)"), ("hi", "ब्राह्मी[दिखाएँ]"),
              ("hi", "(जादू)"), ("hi", "जादू, कला"), ("ne", "(काठमाडौँ)"),
              ("mr", "(मराठी)"), ("ne", "नेपाली?"), ("bn", "(ট)"), ("bn", "“বাংলা,” — ভাষা;"),
              ("bn", "তুমি কি আসবে?"), ("bn", "খাবারের তালিকা (মেনু) দেখে সে বলল, “শুধু আলু?”"),
              ("as", "অসমীয়া?"), ("sa", "क\u20F0 अ\u20F0")],
    "thai": [("th", "โ)"), ("th", "ไ)"), ("th", "ก\u0303"), ("th", "ใช้สิทธิ์ปั๊มบัตร ชี้ปั๊บ (จิ๊)")],
    "tibetan": [("bo", "(རྡོ)"), ("bo", "འུ,"), ("bo", "དུ/རུ ༼ཚྭ༽")],
    "myanmar": [("my", "ပေါ်)"), ("my", "ခေါ်”")],
    "ethiopic": [("am", "፳–፴ ፳—፴፩ ፳,ጄ ፳;፴")],
    "khmer": [("km", "(រ៉្វា) ហឺរីរ៉ូ")],
    "mongolian": [("mn", "(ᠬᠡᠯᠡ)"), ("mnc", "(ᠮᠠᠨᠵᡠ)")],
}


def partition(codes):
    keys = {tag: name for name, (tags, _) in GROUPS.items() for tag in tags.split()}
    groups = {}
    for cp in sorted(codes):
        sc = script(cp)
        # A suffix must shape in the same face as the preceding stem.
        # Keeping U+202F in the font alone is insufficient with unicode-range.
        if cp == 0x202F and 0x180E in codes:
            sc = "Mong"
        elif sc in {"Zyyy", "Zinh", "Zzzz"}:
            sc = next((tag for low, high, tag in BLOCKS if low <= cp <= high), "Latn")
        groups.setdefault(keys[sc], set()).add(cp)
    return groups


def web_partition(codes):
    """Keep inherited marks with every supported base script in both CSS and cmap."""
    groups = partition(codes)
    owners = {tag: name for name in groups for tag in GROUPS[name][0].split()}
    # A single CSS range per mark can split a cluster (e.g. क + U+20F0)
    # even when both glyphs are in the same WOFF2. Desktop editions use
    # partition() directly and do not need overlapping web ranges.
    for cp in codes:
        if script(cp) == "Zinh" and category(chr(cp)).startswith("M"):
            for tag in script_extension(cp) & owners.keys():
                groups[owners[tag]].add(cp)
    return groups


def css_codes(name, primary):
    """Keep base characters and their marks together during font selection."""
    # Chromium splits Marathi eyelash ra (र्‍य) when the joiner is only in
    # the Latin CSS range, even with a copy in the Indic font's cmap.
    extra = set()
    if name in {"indic", "thai"}:
        extra.add(0x200D)
    elif name == "myanmar":
        extra.update({0x200C, 0x200D, 0xFE00})
    if any(category(chr(cp)).startswith("M") for cp in primary):
        extra.add(0x25CC)
    return primary | extra


def ranges(codes):
    result = []
    for _, group in groupby(enumerate(sorted(codes)), lambda p: p[1] - p[0]):
        values = [code for _, code in group]
        lo, hi = values[0], values[-1]
        result.append(f"U+{lo:04X}" if lo == hi else f"U+{lo:04X}-{hi:04X}")
    return ", ".join(result)


def shape(font, lang, text, weight, direction=None):
    font.set_variations({"wght": weight})
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = lang
    if lang in ("mn", "mnc"):
        buf.direction = direction or "ttb"
        # A punctuation-only fragment inherits the surrounding script.
        if not buf.script:
            buf.script = "Mong"
    hb.shape(font, buf)
    return [(i.codepoint, i.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def languages(face, scripts):
    return {(table, tag): set(face.get_script_language_tags(table, i))
            for table in ("GSUB", "GPOS")
            for i, tag in enumerate(face.get_table_script_tags(table))
            if tag in scripts and face.get_script_language_tags(table, i)}


def subset(face, codes, name):
    samples = GROUPS[name][1] + RUN_SAMPLES.get(name, [])
    codes = codes | set(map(ord, RUN_PUNCTUATION.get(name, "")))
    if name == "mongolian" and MONGOLIAN_PUNCTUATION.issubset(face.unicodes):
        codes = codes | MONGOLIAN_PUNCTUATION
        samples = samples + [("mn", "ᠨ ∙ ᠤᠴᠠᠷᠠᠯ ︵ᠮᠣᠩᠭᠣᠯ︶"), ("mnc", "︵ᠮᠠᠨᠵᡠ︶ ∙ ᡥᡝᡵᡤᡝᠨ")]
    request = hb.SubsetInput()
    request.unicode_set.update(sorted(codes))
    request.flags |= hb.SubsetFlags.NOTDEF_OUTLINE
    scripts = {"DFLT"}
    if name == "latin-cyrillic" and MONGOLIAN_PUNCTUATION <= codes:
        # Ordinary spaces and punctuation stay in the Latin CSS range.
        # Keep their Mongolian spacing and orientation, including after
        # Latin and Cyrillic acronyms in an otherwise Mongolian paragraph.
        scripts.add("mong")
        samples = samples + [("mn", " ︵∙︶ "), ("mnc", " ︵∙︶ "), ("mn", "ODIHR︶"), ("mn", "МУИС︶")]
    for sc in GROUPS[name][0].split():
        scripts.update(ot_tags_from_script(sc))
    request.layout_script_tag_set.clear()
    request.layout_script_tag_set.update(sorted(int.from_bytes(tag.encode(), "big") for tag in scripts))
    records = languages(face, scripts)
    for tags in (request.layout_feature_tag_set, request.name_id_set):
        tags.clear()
        tags.invert()
    plan = hb.SubsetPlan(face, request)
    result = plan.execute()
    with TTFont(BytesIO(result.blob.data), recalcTimestamp=False) as font:
        require(set(font.getBestCmap()) == codes, f"Unexpected character coverage in {name}")
        # HarfBuzz folds named languages into the default when their surviving
        # features match. Keep the explicit Arabic, Divehi and other records.
        restore_languages(font, records)
        font["OS/2"].recalcAvgCharWidth(font)
        font["OS/2"].recalcUnicodeRanges(font)
        font["OS/2"].recalcCodePageRanges(font)
        # HarfBuzz can leave the parent font's extrema after removing its
        # widest glyphs. Recompute horizontal metrics and outline bounds
        # from the retained glyphs, keeping the family's line metrics.
        font["hhea"].recalc(font)
        font["maxp"].recalc(font)
        font.flavor = "woff2"
        font.flavorData = WOFF2FlavorData(transformedTables={"glyf", "loca", "hmtx"})
        stream = BytesIO()
        font.save(stream)
    data = stream.getvalue()
    require(len(data) < 1024 * 1024, f"Review web delivery for {name}, over 1 MiB")
    with TemporaryDirectory() as temp:
        web, sfnt = Path(temp) / "input.woff2", Path(temp) / "checked.ttf"
        web.write_bytes(data)
        ots.sanitize(str(web), str(sfnt), check=True, capture_output=True)
        checked = hb.Face(sfnt.read_bytes())
    require(set(checked.unicodes) == codes, f"Sanitizer changed coverage in {name}")
    require(languages(checked, scripts) == records, f"Language records changed in {name}")
    if name == "arabic-thaana":
        check_divehi_language(face)
        check_divehi_language(checked)
    reference, test = hb.Font(face), hb.Font(checked)
    require(test.face.axis_infos == reference.face.axis_infos, f"Changed variable axes in {name}")
    mapping = plan.old_to_new_glyph_mapping
    for cp in codes:
        require(mapping[reference.get_nominal_glyph(cp)] == test.get_nominal_glyph(cp),
                f"Incorrect character mapping for U+{cp:04X} in {name}")
    for lang, word in samples:
        weights = (100, 400, 445, 575, 800) if lang == "dv" else (100, 400, 575, 800)
        # Browsers shape sideways columns left-to-right before rotation.
        # Native top-to-bottom shaping exercises different substitutions.
        directions = ("ltr", "ttb") if lang in ("mn", "mnc") else (None,)
        for weight, direction in product(weights, directions):
            baseline = shape(reference, lang, word, weight, direction)
            expected = [(mapping[gid], *rest) for gid, *rest in baseline]
            require(expected and all(gid for gid, *_ in expected), f"Missing characters in {word}")
            require(expected == shape(test, lang, word, weight, direction),
                    f"Shaping changed in {name} at {weight} for {lang} {direction or 'auto'} {word!r}")
    return data


def web_files(fonts, common):
    contents = {name: common[name] for name in ("Specimen.html", "OFL.txt", "AUTHORS.txt",
                                               "FONTLOG.txt", "CONTRIBUTORS.txt")}
    rules = []
    for italic in (False, True):
        path = fonts / "variable" / (variable_name(italic) + ".ttf")
        face = hb.Face(path.read_bytes())
        codes = set(face.unicodes)
        groups = web_partition(codes)
        require(set(groups) == set(GROUPS), f"Expected full multilingual source in {path}")
        # Shared cmap entries alone cannot prevent a browser from splitting
        # a suffix or assigning the end of an acronym to the wrong face.
        require(0x202F in groups["mongolian"] and
                ({0x20} | (codes & MONGOLIAN_PUNCTUATION)) <= groups["latin-cyrillic"],
                f"Incorrect Mongolian CSS ranges in {path}")
        if italic:
            require(groups == upright, "Coverage differs between styles")
        else:
            upright = groups
        style = "italic" if italic else "normal"
        for name, primary in groups.items():
            rel = f"fonts/Sora-{name}-{style}.woff2"
            contents[rel] = subset(face, primary | (codes & SHARED), name)
            print(f"{rel}: {len(primary)} code points, {len(contents[rel])} bytes", flush=True)
            rules.append(f"""/* {GROUPS[name][0]} */
@font-face {{
  font-family: "Sora";
  font-style: {style};
  font-weight: 100 800;
  font-display: swap;
  src: url("{rel}") format("woff2");
  unicode-range: {ranges(css_codes(name, primary))};
}}
""")
    contents["sora.css"] = "\n".join(rules).encode() + language_stylesheet(RUN_PUNCTUATION)
    contents["README.txt"] = f"""Sora Multilingual for the web

Keep sora.css, fonts/ and OFL.txt together. In your page head use

    <link rel="stylesheet" href="sora.css">
    <style>body {{ font-family: "Sora", sans-serif; }}</style>

The browser loads the writing systems used on each page. The stylesheet
covers all {len(codes):,} characters in the full family, upright and italic,
at weights 100 through 800. Use the correct lang attribute for localized
letters, dir="rtl" for right-to-left text and writing-mode: vertical-lr
for traditional Mongolian and Manchu.

Open Specimen.html after extracting the archive to see the full collection.
Use one main Sora stylesheet at a time. For offline apps or pages that use
most scripts together, the Multilingual Variable ZIP also includes two
complete WOFF2 files.
""".encode()
    add_mark_styles(contents)
    contents["README.txt"] += BILINGUAL
    return contents


BILINGUAL = """
Bengali and English together

For punctuation, load sora-bilingual.css after sora.css and
sora-marks.css. Mark each language change and include trailing spaces
in the preceding span so the correct font handles punctuation and word
spacing.

    <p class="sora-bilingual" lang="en">Read <span lang="bn">বাংলা </span>today.</p>

Weight balancing is built into the fonts. Set font-weight once for the
paragraph. If you used an earlier version of sora-bilingual.css, replace
it with this copy to avoid making the Bengali text lighter twice.
""".encode()
