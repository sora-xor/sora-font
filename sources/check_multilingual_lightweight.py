"""Compare the two smaller desktop families with the complete master OTFs."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ots
import uharfbuzz as hb
from fontTools.misc.fixedTools import floatToFixedToFloat
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from check import ROOT, require
from check_mongolian import CJK_PUNCTUATION, check_joins
from check_multilingual_spacing import EXTENDED, MONGOLIAN_JOINS, SAMPLES
from check_webfonts import normalize_head
from extensions.multilingual_pairs import LETTER_PAIRS
from metadata import VENDOR_ID, VERSION, WEIGHTS, static_name, style
from multilingual_web import GROUPS, RUN_SAMPLES
from package_multilingual import checksums
from package_multilingual_lightweight import ASIA, GROUP_NAMES, LIMIT, TEXT, coverage


def cases(family, scripts):
    for script, lang, _, *words in SAMPLES + EXTENDED:
        if script in scripts:
            for text in words:
                yield script, lang, text, None
    for name in sorted(GROUP_NAMES[family]):
        for lang, text in GROUPS[name][1] + RUN_SAMPLES.get(name, []):
            yield None, lang, text, None
    # The master's vert feature lives under mong, but HarfBuzz can apply
    # these 25 alternates even to a Latin or Cyrillic punctuation run.
    punctuation = "‘’“”⁈⁉" + CJK_PUNCTUATION
    for script, lang in (("Latn", "en"), ("Cyrl", "ru"), (None, "und")):
        yield script, lang, punctuation, "ttb"
    if family == ASIA:
        for text in MONGOLIAN_JOINS:
            yield "Mong", "mn", text, None
        yield "Mong", "mn", "ᠠ" + punctuation, "ttb"
    for left, right, *_ in LETTER_PAIRS:
        for a in left:
            for b in right:
                yield None, None, a + b, None


def run(font, names, script, lang, text, direction):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    if script:
        buf.script = script
    if lang:
        buf.language = lang
    if direction:
        buf.direction = direction
    hb.shape(font, buf)
    require(all(i.codepoint for i in buf.glyph_infos), f"Missing letter in {text!r}")
    return [(names[i.codepoint], i.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def drawing(font, gid):
    pen = RecordingPen()
    font.draw_glyph_with_pen(gid, pen)
    return pen.value


def check_names(font, path, family, weight, italic):
    ps = static_name(weight, italic, family)
    legacy = family if weight in (400, 700) else f"{family} {WEIGHTS[weight]}"
    expected = {
        1: legacy, 2: style(700 if weight == 700 else 400, italic),
        3: f"{VERSION};{VENDOR_ID};{ps}", 4: f"{family} {style(weight, italic)}",
        5: f"Version {VERSION}", 6: ps,
    }
    if legacy != family:
        expected.update({16: family, 17: style(weight, italic)})
    for key, value in expected.items():
        require(font["name"].getDebugName(key) == value, f"Expected name ID {key} = {value!r} in {path}")
    require(font["name"].getBestFamilyName() == family and
            font["name"].getBestSubFamilyName() == style(weight, italic) and
            font["CFF "].cff.fontNames[0] == ps, f"Invalid names in {path}")
    require(font["head"].fontRevision == floatToFixedToFloat(float(VERSION), 16) and
            font["CFF "].cff[0].version == VERSION,
            f"Expected revision {VERSION} in {path}")


def compare(task):
    source, folder, weight, italic = task
    original = source / 'otf' / (static_name(weight, italic) + '.otf')
    master = hb.Font(hb.Face(original.read_bytes()))
    matched, samples, seen = 0, 0, set()
    with TTFont(original, lazy=True) as reference:
        check_names(reference, original, "Sora", weight, italic)
        master_names = reference.getGlyphOrder()
        master_ids = reference.getReverseGlyphMap()
        retained = set()
        cmap = reference.getBestCmap()
        for family in (TEXT, ASIA):
            postscript = static_name(weight, italic, family)
            path = folder / 'otf' / family.replace(' ', '') / (postscript + '.otf')
            require(path.stat().st_size <= LIMIT, f"Too large: {path}")
            ots.sanitize(str(path), check=True, capture_output=True)
            child = hb.Font(hb.Face(path.read_bytes()))
            chars, scripts = coverage(cmap, family)
            with TTFont(path, lazy=True) as font:
                require(font.getBestCmap() == {cp: cmap[cp] for cp in chars}, f"Changed mapping in {path}")
                seen.update(chars)
                check_names(font, path, family, weight, italic)
                require(set(font["meta"].data["slng"].split(", ")) == scripts, f"Script tags in {path}")
                maximum = max(advance for advance, _ in font["hmtx"].metrics.values())
                require(font["hhea"].advanceWidthMax == maximum,
                        f"Maximum advance differs from actual glyph widths in {path}")
                for tag in ('hhea', 'OS/2'):
                    keys = (('ascent', 'descent', 'lineGap') if tag == 'hhea' else
                            ('sTypoAscender', 'sTypoDescender', 'sTypoLineGap', 'usWinAscent',
                             'usWinDescent', 'usWeightClass', 'fsSelection'))
                    require(all(getattr(font[tag], k) == getattr(reference[tag], k) for k in keys),
                            f"Vertical metrics or style changed in {path}")
                glyphs = font.getGlyphOrder()
                retained.update(glyphs)
                for gid, name in enumerate(glyphs):
                    require(font["hmtx"][name] == reference["hmtx"][name] and
                            drawing(child, gid) == drawing(master, master_ids[name]),
                            f"{path.name} changed the shape or spacing of {name}")
                matched += len(glyphs)
                for args in cases(family, scripts):
                    script, lang, text, direction = args
                    require(run(child, glyphs, *args) == run(master, master_names, *args),
                            f"{path.name} changed shaping of {text!r} in {script}/{lang}/{direction}")
                    samples += 1
                if family == ASIA:
                    for word in MONGOLIAN_JOINS:
                        check_joins(child, word)
        require(retained == set(master_names),
                f"Lost glyphs from {original.name}: {sorted(set(master_names) - retained)}")
        require(seen == set(cmap) and len(seen) == 4349, f"Lost characters from {original.name}")
    print(f"{original.name} matched {matched:,} drawings and {samples:,} samples", flush=True)
    return matched, samples


def verify(source, folder, jobs):
    tasks = [(source, folder, w, i) for w in WEIGHTS for i in (False, True)]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        outlines, samples = map(sum, zip(*pool.map(compare, tasks)))
    check_sizes_and_web(source, folder)
    print(f"Verified {outlines:,} outlines and {samples:,} shaping samples in 32 desktop fonts.")


def check_sizes_and_web(source, folder):
    """CFF webfonts must decompress to the entire reference, including layout."""
    from fontbakery.codetesting import CheckTester
    from fontbakery.status import PASS

    size = CheckTester('file_size')
    for weight in WEIGHTS:
        for italic in (False, True):
            stem = static_name(weight, italic)
            web = folder / 'woff2' / (stem + '.woff2')
            original = source / 'otf' / (stem + '.otf')
            ots.sanitize(str(web), check=True, capture_output=True)
            with TTFont(original, lazy=True) as otf, TTFont(web, lazy=True) as woff:
                require(woff.flavor == 'woff2' and 'CFF ' in woff, f'Expected CFF in {web}')
                require(set(woff.reader.keys()) == set(otf.reader.keys()), f'Tables differ for {web}')
                for tag in otf.reader.keys():
                    a, b = otf.reader[tag], woff.reader[tag]
                    if tag == 'head':
                        a, b = normalize_head(a), normalize_head(b)
                    require(a == b, f'Changed {tag} in {web}')
            result, = size([str(web)])
            require(result.status == PASS, f'{web} {result.message}')
    print('16 full webfonts passed table comparisons, OTS and the stock FontBakery file size check.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fonts', type=Path, default=ROOT / 'fonts')
    parser.add_argument('--kit', type=Path, default=ROOT / 'lightweight')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    binaries = {p.relative_to(args.kit).as_posix(): p.read_bytes()
                for ext in ('otf', 'woff2') for p in args.kit.rglob('*.' + ext)}
    require(len(binaries) == 48 and checksums(binaries) == (args.kit / 'SHA256SUMS').read_bytes().replace(b'\r\n', b'\n'),
            'Expected all 48 files from the lightweight manifest')
    verify(args.fonts, args.kit, args.jobs)
