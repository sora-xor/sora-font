"""Build complementary static CFF families from the tested multilingual OTFs."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import uharfbuzz as hb
from fontTools.ttLib import TTFont, newTable
from fontTools.unicodedata import ot_tags_from_script

from check import ROOT, require
from extensions.mongolian import restore_languages
from metadata import VERSION, WEIGHTS, rename_companion, static_name
from multilingual_web import GROUPS, SHARED, languages, partition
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


def text_source(font):
    """Expose shared vertical punctuation before dropping the mong script."""
    # The master registers vert only under mong, but HarfBuzz also applies
    # it to vertical runs of other scripts. Keep that lookup through DFLT
    # without importing Mongolian joining rules or claiming script support.
    gsub = font["GSUB"].table
    default = next(r.Script.DefaultLangSys for r in gsub.ScriptList.ScriptRecord
                   if r.ScriptTag == "DFLT")
    vert, = (i for i, r in enumerate(gsub.FeatureList.FeatureRecord) if r.FeatureTag == "vert")
    if vert not in default.FeatureIndex:
        default.FeatureIndex.append(vert)
        default.FeatureIndex.sort()
        default.FeatureCount = len(default.FeatureIndex)
    data = BytesIO()
    font.save(data)
    return hb.Face(data.getvalue())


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
    if family == TEXT:
        # The Unicode closure misses 19 Devanagari/Vedic UI forms and the
        # side form of Bengali jha referenced by contextual substitutions.
        with TTFont(BytesIO(face.blob.data), lazy=True, recalcTimestamp=False) as full:
            keep = [gid for gid, name in enumerate(full.getGlyphOrder())
                    if name.endswith('.UI') or name == 'jhbeng.side']
            request.glyph_set.update(keep)
            face = text_source(full)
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
    require(len(face.unicodes) == 4349, f"Expected the complete Sora {VERSION} multilingual release")
    for family in (TEXT, ASIA):
        data = make_face(face, family, weight, italic)
        path = output / "otf" / family.replace(" ", "") / (static_name(weight, italic, family) + ".otf")
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)

    # Keep all scripts together in each webfont so punctuation can shape
    # with neighbouring letters even when the page has no language tags.
    stem = static_name(weight, italic)
    web = output / 'woff2' / (stem + '.woff2')
    web.parent.mkdir(exist_ok=True, parents=True)
    with TTFont(source / 'otf' / (stem + '.otf'), lazy=True, recalcTimestamp=False) as font:
        font.flavor = 'woff2'
        font.save(web)


def publish(source, destination, jobs):
    """Verify a fresh build before replacing any previously published files."""
    from check_multilingual_lightweight import verify

    destination = destination.resolve()
    require(not destination.is_relative_to(source.resolve()), 'Keep the full and lightweight fonts separate')
    destination.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        kit = Path(tmp)
        tasks = [(source, kit, w, i) for w in WEIGHTS for i in (False, True)]
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            list(pool.map(build_style, tasks))
        verify(source, kit, jobs)
        write_kit(kit, destination)


def write_kit(kit, destination):
    entries = {}
    css = []
    for weight in WEIGHTS:
        for italic in (False, True):
            for family in (TEXT, ASIA):
                filename = static_name(weight, italic, family) + '.otf'
                rel = 'otf/' + family.replace(' ', '') + '/' + filename
                entries[rel] = (kit / rel).read_bytes()
            web = 'woff2/' + static_name(weight, italic) + '.woff2'
            entries[web] = (kit / web).read_bytes()
            css.append(face_rule(web, italic, weight))
    for name, data in entries.items():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (destination / 'sora.css').write_text('\n'.join(css), encoding='utf-8')
    (destination / 'SHA256SUMS').write_bytes(checksums(entries))
    copyfile(ROOT / 'sources/multilingual-specimen.html', destination / 'Specimen.html')
    lines = (ROOT / 'OFL.txt').read_text(encoding='utf-8').splitlines()
    (destination / 'OFL.txt').write_text(''.join(line.rstrip() + '\n' for line in lines), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fonts', type=Path, default=ROOT / 'fonts')
    parser.add_argument('--output', type=Path, default=ROOT / '.build/lightweight')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    publish(args.fonts, args.output, args.jobs)
