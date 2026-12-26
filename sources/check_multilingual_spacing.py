"""Check shaped outlines at script boundaries in each multilingual Sora file."""

import argparse
from functools import cache
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import category

import ots
import pathops
import uharfbuzz as hb

from check import ROOT, files
from check_mongolian import check_joins
from extensions.multilingual_pairs import LETTER_PAIRS


# Shape in the requested language. Check whole words for independent letters,
# only cluster edges for joined text, and only punctuation for connected scripts.
# These samples remain independent of the generated pair groups.
HEBREW_PARENTHESIS = ('Hebr', 'he', 'letters', '(וַ֚)')
# Check shaped punctuation against actual mark outlines, including the
# localized Dzongkha stack. Joined headlines inside a word may overlap.
MARK_EDGES = (
    ('Hebr', 'he', 'edge', '(לָאוֹר֙)', '(ר֙)', 'ר֙/'),
    ('Beng', 'bn', 'edge', '(মেনু)', '(মধু)', '(বাবু)', '(সূর্য)', '[আলু]', '{তবু}'),
    ('Mymr', 'my', 'edge', '(နေ့)'),
    ('Tibt', 'dz', 'edge', '(རྫོང་ཁ)'),
)
SAMPLES = (
    ('Latn', 'sk', 'letters', 'veľký', 'choď!', "loď'", 'ďř', 'ľĺ', 'ď1'),
    ('Latn', 'ro', 'letters', 'ț]', 'ț}', 'ț,', 'ț;', '«î»'),
    ('Latn', 'en', 'letters', 'Sora', 'AVATAR', 'Quick', 'office', '3,456.78', ';t', ',S'),
    ('Cyrl', 'be', 'letters', ',Ў', 'Беларусь'),
    ('Cyrl', 'uk', 'letters', 'Київ', 'Україна'),
    ('Cyrl', 'ba', 'letters', 'Башҡорт', 'Ҡала'),
    ('Cyrl', 'kk', 'letters', 'Қазақстан'),
    ('Hebr', 'he', 'letters', 'עִבְרִית,', 'שלום;', 'ןֱ', 'ץֳ', 'יְבָרֶכְךָ֥,', 'שֹּׁ}'),
    HEBREW_PARENTHESIS,
    ('Arab', 'ar', 'edge', 'ئ–', '?تعرف', ',لِآثَارِ', 'مرحبا!'),
    ('Arab', 'ur', 'edge', 'ئ—', '(پاکستان)', 'اردو؟'),
    ('Thaa', 'dv', 'letters', 'ދިވެހި', 'ޤޫ', 'ތާ', 'ޱް'),
    ('Mymr', 'my', 'clusters', 'ပေါ်)', 'ခေါ်”', 'ပေါ်}', 'ပေါ်%', 'ဉ,', 'ဉပု', 'ဉမှ', 'ဉစုံ', 'ဉမြန်', 'ဉမျှ'),
    ('Khmr', 'km', 'edge', '(សេរី)', ',ភាសា'),
    ('Mong', 'mn', 'edge', '(ᠬᠡᠯᠡ)', '(ᠬᠦᠮᠦᠨ)', 'ᠠ)'),
    ('Mong', 'mnc', 'edge', '(ᠮᠠᠨᠵᡠ)'),
    ('Mong', 'mn', 'letters', 'ᠹᢩ', 'ᡁᢩ'),
    ('Mong', 'mnc', 'letters', 'ᠨᢩ', 'ᡧᢩ', 'ᠶᢩ'),
    ('Tibt', 'bo', 'clusters', 'རྡོ༽', '(རྡོ)', 'ཙོརྫོ', 'ཙོརྡོ', 'ཚེཙོ', 'འུ,'),
    ('Tibt', 'dz', 'edge', 'རྫོང་ཁ།', 'འབྲུག།'),
    ('Xsux', 'sux', 'letters', '𒀭𒂗𒆠', '𒀀𒀁'),
    ('Pcun', 'und', 'letters', '\U00012550\U00012551'),
    ('Ugar', 'uga', 'letters', '𐎀𐎁𐎂'),
    ('Xpeo', 'peo', 'letters', '𐎠𐎡𐎢'),
)
EXTENDED = MARK_EDGES + (
    ('Mymr', 'my', 'clusters', 'ခေါ်’', 'ပေါ်"', "ပေါ်'", 'ပေါ်!', 'ပေါ်/', 'ပေါ်?', 'ပေါ်]'),
    ('Armn', 'hy', 'letters', 'Հայերեն', 'Բարև։'),
    ('Geor', 'ka', 'letters', 'ქართული', 'ᲡᲐᲥᲐᲠᲗᲕᲔᲚᲝ'),
    ('Ethi', 'am', 'letters', 'አማርኛ', 'ሰማይ።'),
    ('Thai', 'th', 'clusters', 'ยิ้ไม้', 'ขึ้ปั๊', 'โ)', 'ไ)', 'ภาษาไทย'),
    ('Deva', 'hi', 'edge', 'हूँ)', 'में)', 'ऊ%', '«क»'),
    ('Deva', 'mr', 'edge', '(मराठी)', 'शाळा!'),
    ('Deva', 'ne', 'edge', 'नेपाली?', 'नेपाल।'),
    ('Beng', 'bn', 'edge', '(ট)', 'বাংলা?', 'শতাংশ%'),
    ('Beng', 'as', 'edge', 'অসমীয়া?'),
)

# These forms need one continuous spine. A general intersection test would
# reject the necessary connection and miss a second contact above it.
MONGOLIAN_JOINS = (
    'ᠩᠲ', 'ᠩᡀ', 'ᠪᡀ', 'ᠫᡀ', 'ᠬᡀ', 'ᠭᡀ', 'ᠮᠮ', 'ᠮᠯ', 'ᠮᡀ', 'ᠹᡀ', 'ᠺᡀ', 'ᠻᡀ',
    'ᠠᠩᡀᠠ', 'ᠠᠪᡀᠠ', 'ᠠᠫᡀᠠ', 'ᠠᠮᡀᠠ', 'ᠠᠹᡀᠠ', 'ᠠᠺᡀᠠ', 'ᠠᠻᡀᠠ', 'ᠠᠽᠷᠠ',
)


def inspect(font, weight, *, extended, all_pairs=False, samples=SAMPLES):
    if font.face.axis_infos:
        font.set_variations({'wght': weight})

    @cache
    def ink(gid):
        p = pathops.Path()
        font.draw_glyph_with_pen(gid, p.getPen())
        p.simplify()
        return p, p.bounds

    def check(text, script, language, mode):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        if script:
            buf.script, buf.language = script, language
        hb.shape(font, buf)
        run = []
        x = 0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if not info.codepoint:
                raise ValueError(f'Weight {weight} missing glyph in {text!r}')
            run.append((info.codepoint, x + pos.x_offset, pos.y_offset, info.cluster))
            x += pos.x_advance
        if x <= 0:
            raise ValueError(f'Weight {weight} invalid advance in {text!r}')
        for (g, x1, y1, c1), (h, x2, y2, c2) in combinations(run, 2):
            if mode == 'clusters' and c1 == c2:
                continue
            if mode == 'edge' and not any(category(text[c]).startswith('P') for c in (c1, c2)):
                continue
            p, (l, b, r, t) = ink(g)
            q, (u, v, w, z) = ink(h)
            dx, dy = x2 - x1, y2 - y1
            # The high end of tall AA with asat can appear to join a quote
            # at text sizes even when the two outlines barely miss each other.
            margin = 24 if (extended and script == 'Mymr' and c2 == len(text) - 1
                            and text[:-1].endswith('ေါ်')) else 0
            if (r + margin <= u + dx or l - margin >= w + dx or
                    t + margin <= v + dy or b - margin >= z + dy):
                continue
            placed = q.transform(translateX=dx, translateY=dy)
            overlap = pathops.op(p, placed, pathops.PathOp.INTERSECTION)
            if abs(overlap.area) > 0.01:
                raise ValueError(f'Weight {weight} overlapping ink in {text!r} at {overlap.bounds}')
            if margin:
                placed.stroke(2 * margin, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 1)
                # Round joins create conics, which pathops.area cannot integrate.
                placed.convertConicsToQuads(0.05)
                if abs(pathops.op(p, placed, pathops.PathOp.INTERSECTION).area) > 0.01:
                    raise ValueError(f'Weight {weight} less than {margin} units of clearance in {text!r}')

    count = 0
    for script, language, mode, *texts in samples + (EXTENDED if extended else ()):
        for text in texts:
            check(text, script, language, mode)
            count += 1
    if extended:
        seen = set()
        for text in MONGOLIAN_JOINS:
            check_joins(font, text, seen=seen)
            count += 1
    if all_pairs:
        for left, right, *_ in LETTER_PAIRS:
            for a in left:
                for b in right:
                    check(a + b, None, None, 'letters')
                    count += 1
    return count


def check_file(path, weight, *, extended=None, quick=False):
    with TemporaryDirectory() as folder:
        source = path
        if path.suffix == '.woff2':
            source = Path(folder) / 'unpacked.ttf'
            ots.sanitize(str(path), str(source), check=True, capture_output=True)
        font = hb.Font(hb.Face(source.read_bytes()))
    if extended is None:
        # The archived 3,231-character edition predates six script additions.
        extended = len(font.face.unicodes) != 3231
    weights = (weight,) if weight else ((100, 400, 800) if quick else range(100, 801, 25))
    try:
        count = sum(inspect(font, w, extended=extended, all_pairs=not quick) for w in weights)
        # Minimum mark clearance can occur between named weights.
        # Check every integer on the weight axis for these regressions.
        if extended and weight is None and not quick:
            for w in range(100, 801):
                if w not in weights:
                    count += inspect(font, w, extended=False, samples=(HEBREW_PARENTHESIS,) + MARK_EDGES)
        return count
    except ValueError as error:
        raise ValueError(f'{path} {error}') from error


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fonts', type=Path, default=ROOT / 'fonts')
    parser.add_argument('--variable-only', action='store_true')
    parser.add_argument('--quick', action='store_true')
    args = parser.parse_args()
    paths = list(files(args.variable_only))
    count = sum(check_file(args.fonts / rel, weight, quick=args.quick) for rel, _, weight in paths)
    print(f'{count:,} multilingual spacing checks passed in {len(paths)} files.')
