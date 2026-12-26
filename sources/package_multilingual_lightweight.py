"""Build complementary static CFF families from the tested multilingual OTFs."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import uharfbuzz as hb
from fontTools.ttLib import TTFont, newTable
from fontTools.unicodedata import ot_tags_from_script

from check import ROOT, require
from check_multilingual_spacing import check_file as proof_spacing
from extensions.mongolian import restore_languages
from metadata import WEIGHTS, rename_companion, static_name
from multilingual_web import GROUPS, SHARED, languages, partition
from package import archive
from package_multilingual import checksums, face_rule

TEXT = "Sora Text"
ASIA = "Sora Inner Asia"
EAST = {"mongolian", "tibetan"}
COMMON = {"latin-cyrillic", "armenian"}
GROUP_NAMES = {TEXT: set(GROUPS) - EAST, ASIA: COMMON | EAST}
LIMIT = 1024 * 1024


def coverage(codes, family):
    parts = partition(codes)
    chosen = GROUP_NAMES[family]
    chars = (SHARED & set(codes)).union(*(parts[name] for name in chosen))
    scripts = {s for name in chosen for s in GROUPS[name][0].split()}
    return chars, scripts


def make_face(face, family, weight, italic):
    codes, scripts = coverage(face.unicodes, family)
    tags = {"DFLT"}
    for script in scripts:
        tags.update(ot_tags_from_script(script))
    original = languages(face, tags)
    request = hb.SubsetInput()
    request.unicode_set.update(sorted(codes))
    request.flags |= hb.SubsetFlags.NOTDEF_OUTLINE | hb.SubsetFlags.GLYPH_NAMES
    request.layout_script_tag_set.clear()
    request.layout_script_tag_set.update(sorted(int.from_bytes(t.encode(), 'big') for t in tags))
    for items in (request.name_id_set, request.layout_feature_tag_set):
        items.clear()
        items.invert()
    plan = hb.SubsetPlan(face, request)
    # The widest sign may belong to the other family. Let fontTools calculate
    # head, CFF and hhea extents from each actual glyph set at compilation.
    with TTFont(BytesIO(plan.execute().blob.data), recalcTimestamp=False) as font:
        restore_languages(font, original)
        rename_companion(font["name"], family)
        cff = font["CFF "].cff
        cff.fontNames[0] = static_name(weight, italic, family)
        cff[0].FamilyName = family
        cff[0].FullName = font["name"].getDebugName(4)
        font["meta"] = newTable("meta")
        font["meta"].data = {"dlng": "Latn, Cyrl", "slng": ", ".join(sorted(scripts))}
        os2 = font["OS/2"]
        os2.recalcAvgCharWidth(font)
        os2.recalcUnicodeRanges(font)
        os2.recalcCodePageRanges(font)
        font["hhea"].advanceWidthMax = max(width for width, _ in font["hmtx"].metrics.values())
        out = BytesIO()
        font.save(out)
    data = out.getvalue()
    result = hb.Face(data)
    require(set(result.unicodes) == codes, f"Lost coverage in {family}")
    require(languages(result, tags) == original, f"Lost language records in {family}")
    require(len(data) <= LIMIT, f"{family} exceeds 1 MiB")
    return data


def build_style(task):
    source, output, weight, italic = task
    face = hb.Face((source / "otf" / (static_name(weight, italic) + ".otf")).read_bytes())
    require(len(face.unicodes) == 4349, "Expected the complete Sora 2.100 multilingual release")
    for family in (TEXT, ASIA):
        data = make_face(face, family, weight, italic)
        path = output / "otf" / family.replace(" ", "") / (static_name(weight, italic, family) + ".otf")
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
        print(path, len(data), flush=True)


def build(source, output, jobs):
    tasks = [(source, output, w, i) for w in WEIGHTS for i in (False, True)]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(build_style, tasks))


def web_style(task):
    """Encode the complete static face, retaining cross-script punctuation."""
    source, output, weight, italic = task
    stem = static_name(weight, italic)
    web = output / 'woff2' / (stem + '.woff2')
    web.parent.mkdir(exist_ok=True, parents=True)
    with TTFont(source / 'otf' / (stem + '.otf'), lazy=True, recalcTimestamp=False) as font:
        font.flavor = 'woff2'
        font.save(web)


README = """Sora 2.100 · Multilingual · Lightweight

This static edition has eight weights and matching italics. Each font
file is at most 1 MiB. Open Specimen.html to try the webfonts offline.

Desktop

Install both families in fonts/otf/ or choose matching styles from each.
The families share Latin, Cyrillic and Armenian for mixed text.

• Sora Text covers Arabic, Hebrew, Thaana, Georgian, Ethiopic, Bengali,
  Devanagari, Thai, Myanmar, Khmer, cuneiform, Proto-Cuneiform, Ugaritic
  and Old Persian.
• Sora Inner Asia covers Tibetan, Dzongkha, traditional Mongolian and
  Manchu. Select this family for these runs, including their punctuation.

The two families together cover all 4,349 Unicode code points in Sora.
Font fallback varies by application. Choose the main Sora release for
a single desktop family with all scripts or a continuous weight axis.

Web

Copy sora.css, the fonts/woff2/ folder and OFL.txt to your site.
Link the stylesheet and use font-family: Sora, sans-serif.
Each WOFF2 contains all 19 scripts. Browsers load the styles a page uses.
Set lang on localized text, dir on right-to-left text and vertical-lr
on traditional Mongolian and Manchu. Keep kerning enabled.

See OFL.txt for the license and credits. On macOS, verify the unpacked
files using shasum -a 256 -c SHA256SUMS. On Linux use sha256sum -c SHA256SUMS.
"""


def package(source, folder, destination, jobs):
    from check_multilingual_lightweight import verify
    from package_multilingual_static_web import check_pair
    from fontbakery.codetesting import CheckTester
    from fontbakery.status import PASS

    verify(source, folder, jobs)
    size_check = CheckTester('file_size')
    entries = {}
    css = []
    for weight in WEIGHTS:
        for italic in (False, True):
            stem = static_name(weight, italic)
            master = source / 'otf' / (stem + '.otf')
            web = folder / 'woff2' / (stem + '.woff2')
            check_pair(master, web, size_check)
            proof_spacing(web, weight, extended=True)
            entries['fonts/woff2/' + web.name] = web.read_bytes()
            paths = []
            for family in (TEXT, ASIA):
                name = static_name(weight, italic, family)
                paths.append(folder / 'otf' / family.replace(' ', '') / (name + '.otf'))
            for path in paths:
                result, = size_check([str(path)])
                require(result.status == PASS, f"{path.name}: {result.message}")
                entries['fonts/' + path.relative_to(folder).as_posix()] = path.read_bytes()
            css.append(face_rule('fonts/woff2/' + web.name, italic, weight))

    with TTFont(source / 'otf/Sora-Regular.otf', lazy=True) as regular:
        credits = regular['name'].getDebugName(0)
    terms = (ROOT / 'OFL.txt').read_text(encoding='utf-8')
    entries['OFL.txt'] = (credits + '\n\n' + terms[terms.index('This Font Software is licensed'):]).encode()
    for name in ('AUTHORS.txt', 'CONTRIBUTORS.txt', 'FONTLOG.txt'):
        entries[name] = (ROOT / name).read_bytes()
    entries['README.txt'] = README.encode()
    entries['sora.css'] = '\n'.join(css).encode()
    entries['Specimen.html'] = (ROOT / 'sources/multilingual-specimen.html').read_bytes()
    entries['SHA256SUMS'] = checksums(entries)
    destination.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=destination) as work:
        path = Path(work) / 'Sora-Multilingual-Lightweight.zip'
        archive(path, entries)
        with ZipFile(path) as z:
            require(z.namelist() == sorted(entries) and all(z.read(k) == v for k, v in entries.items()),
                    'Lightweight archive contents differ from the tested files')
        digest = checksums({path.name: path.read_bytes()})
        path.replace(destination / path.name)
        (destination / 'Sora-Multilingual-Lightweight-SHA256SUMS').write_bytes(digest)
    print("All 32 desktop and 16 web files passed the stock FontBakery size check.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    with TemporaryDirectory() as work:
        kit = Path(work)
        build(args.fonts, kit, args.jobs)
        web = [(args.fonts, kit, w, i) for w in WEIGHTS for i in (False, True)]
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            list(pool.map(web_style, web))
        package(args.fonts, kit, args.output, args.jobs)
