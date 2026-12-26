"""Compare the two smaller desktop families with the complete master OTFs."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ots
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from check import ROOT, require
from check_mongolian import check_joins
from check_multilingual_spacing import EXTENDED, MONGOLIAN_JOINS, SAMPLES
from extensions.multilingual_pairs import LETTER_PAIRS
from metadata import WEIGHTS, static_name, style
from multilingual_web import GROUPS
from package_multilingual_lightweight import ASIA, GROUP_NAMES, LIMIT, TEXT, coverage


def cases(family, scripts):
    for script, lang, _, *words in SAMPLES + EXTENDED:
        if script in scripts:
            for text in words:
                yield script, lang, text
    for name in sorted(GROUP_NAMES[family]):
        for lang, text in GROUPS[name][1]:
            yield None, lang, text
    if family == ASIA:
        for text in MONGOLIAN_JOINS:
            yield "Mong", "mn", text
    for left, right, *_ in LETTER_PAIRS:
        for a in left:
            for b in right:
                yield None, None, a + b


def run(font, names, script, lang, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    if script:
        buf.script = script
    if lang:
        buf.language = lang
    hb.shape(font, buf)
    require(all(i.codepoint for i in buf.glyph_infos), f"Missing letter in {text!r}")
    return [(names[i.codepoint], i.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def drawing(font, gid):
    pen = RecordingPen()
    font.draw_glyph_with_pen(gid, pen)
    return pen.value


def compare(task):
    source, folder, weight, italic = task
    original = source / 'otf' / (static_name(weight, italic) + '.otf')
    master = hb.Font(hb.Face(original.read_bytes()))
    matched, samples, seen = 0, 0, set()
    with TTFont(original, lazy=True) as reference:
        master_names = reference.getGlyphOrder()
        master_ids = reference.getReverseGlyphMap()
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
                names = font["name"]
                require(names.getBestFamilyName() == family and
                        names.getBestSubFamilyName() == style(weight, italic) and
                        names.getDebugName(6) == postscript and
                        font["CFF "].cff.fontNames[0] == postscript, f"Invalid names in {path}")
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
                for gid, name in enumerate(glyphs):
                    require(font["hmtx"][name] == reference["hmtx"][name] and
                            drawing(child, gid) == drawing(master, master_ids[name]),
                            f"{path.name} changed the shape or spacing of {name}")
                matched += len(glyphs)
                for script, lang, text in cases(family, scripts):
                    args = script, lang, text
                    require(run(child, glyphs, *args) == run(master, master_names, *args),
                            f"{path.name} changed shaping of {text!r} in {lang}")
                    samples += 1
                if family == ASIA:
                    for word in MONGOLIAN_JOINS:
                        check_joins(child, word)
        require(seen == set(cmap) and len(seen) == 4349, f"Lost characters from {original.name}")
    print(f"{original.name} matched {matched:,} drawings and {samples:,} samples", flush=True)
    return matched, samples


def verify(source, folder, jobs):
    tasks = [(source, folder, w, i) for w in WEIGHTS for i in (False, True)]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        outlines, samples = map(sum, zip(*pool.map(compare, tasks)))
    print(f"Verified {outlines:,} outlines and {samples:,} shaping samples in 32 desktop fonts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fonts', type=Path, default=ROOT / 'fonts')
    parser.add_argument('--kit', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    verify(args.fonts, args.kit, args.jobs)
