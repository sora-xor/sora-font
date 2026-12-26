"""Verify native WPF and Win32 Edit evidence against a full Sora desktop build."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from PIL import Image, ImageChops

WEIGHTS = ('Thin', 'ExtraLight', 'Light', 'Regular', 'Medium', 'SemiBold', 'Bold', 'ExtraBold')
SAMPLES = 23


def required():
    for directory in ('variable', 'ttf', 'otf'):
        for weight in WEIGHTS:
            if directory == 'variable' and weight != 'Regular':
                continue
            for italic in (False, True):
                style = weight if not italic else ('Italic' if weight == 'Regular' else weight + 'Italic')
                if directory == 'variable':
                    filename = ('Sora-Italic' if italic else 'Sora') + '[wght].ttf'
                else:
                    filename = f'Sora-{style}.{directory}'
                for app in (('WPF', 'Win32') if directory == 'ttf' else ('WPF',)):
                    yield (app, f'{directory}/{filename}'), f'{app}-{directory}-{style}.png'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compare_heights(folder, second, digests):
    """Render the same EDIT rows twice more to detect clipped marks."""
    static = {name for name in digests if name.startswith('ttf/')}
    for mode in ('Edit100', 'Edit160'):
        with (second / (mode + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        require(len(rows) == 16 and {r['File'] for r in rows} == static, f'Wrong faces for {mode}')
        for row in rows:
            require(row['Mode'] == mode and row['Status'] == 'PASS'
                    and row['SHA256'].lower() == digests[row['File']], f'Invalid {mode} result {row}')

    hashes = {}
    count = 0
    for (app, _), name in required():
        if app != 'Win32':
            continue
        images = []
        for location, mode, height in ((folder, 'Win32', 100), (second, 'Edit100', 100),
                                       (second, 'Edit160', 160)):
            path = location / name.replace('Win32', mode)
            hashes[path.name] = sha256(path.read_bytes()).hexdigest()
            with Image.open(path) as image:
                require(image.size == (920, SAMPLES * height), f'Wrong size for {path.name}')
                images.append(image.convert('RGB'))
        original, short, tall = images
        require(not ImageChops.difference(original, short).getbbox(), f'Changed on repeat in {name}')
        for index in range(SAMPLES):
            expected = Image.new('RGB', (920, 160), 'white')
            expected.paste(short.crop((0, 100 * index, 920, 100 * (index + 1))))
            actual = tall.crop((0, 160 * index, 920, 160 * (index + 1)))
            require(not ImageChops.difference(expected, actual).getbbox(),
                    f'Changing the control height changed {name} row {index + 1}')
            count += 1
    return dict(rows=count, proofs=hashes)


def verify(folder, fonts, archive=None, second=None):
    expected = dict(required())
    digests = {p: sha256((fonts / p).read_bytes()).hexdigest() for p in sorted({p for _, p in expected})}
    if archive:
        with ZipFile(archive) as kit:
            for path, digest in digests.items():
                name = 'fonts/' + path
                require(kit.namelist().count(name) == 1 and sha256(kit.read(name)).hexdigest() == digest,
                        f'{archive.name} does not contain the tested {path}')
    with (folder / 'results.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == len(expected), f'Expected {len(expected)} faces, got {len(rows)}')
    summary = (folder / 'summary.txt').read_text(encoding='utf-8-sig')
    require('WPF 34 faces, Win32 Edit 16 faces' in summary and
            f'{SAMPLES} samples per face, 0 failed face checks' in summary, 'Incomplete desktop checks')
    corpus = (folder / 'samples.txt').read_text(encoding='utf-8-sig').splitlines()
    source = Path(__file__).resolve().parents[2] / 'check_multilingual_windows.cs'
    table = source.read_text(encoding='utf-8').split('Samples = {', 1)[1].split('};', 1)[0]
    samples = re.findall(r'\{\s*"([^"]*)",\s*"([^"]+)"\s*\}', table)
    require(corpus == [f'{i:2}  {language:10}  {text}' for i, (language, text) in enumerate(samples, 1)]
            and len(samples) == SAMPLES, 'Sample list differs from the C# test')
    hashes = {}
    for row in rows:
        key = row['App'], row['File']
        require(key in expected, f'Duplicate or unexpected row {key}')
        proof = expected.pop(key)
        require(row['Result'] == 'PASS' and not row['Detail'] and row['Proof'] == proof, str(row))
        require(row['SHA256'].lower() == digests[row['File']], f'Stale file for {proof}')
        data = folder / proof
        hashes[proof] = sha256(data.read_bytes()).hexdigest()
        with Image.open(data) as im:
            require(im.size == (920, SAMPLES * 100) and im.format == 'PNG', f'Incorrect size for {proof}')
            pixels = im.convert('L')
            white = Image.new('L', (920, 100), 'white')
            for index in range(SAMPLES):
                line = pixels.crop((0, index * 100, 920, index * 100 + 100))
                diff = ImageChops.difference(white, line).point(lambda x: 255 if x > 40 else 0)
                bounds = diff.getbbox()
                where = f'{proof} row {index+1} ({samples[index][1]})'
                require(bounds is not None and diff.histogram()[-1] >= 12, f'Blank proof in {where}')
                require(bounds[1] > 0 and bounds[3] < 100, f'Ink touches vertical limit in {where}')
    require(set(hashes) == {f.name for f in folder.glob('*.png')}, 'Extra or missing PNG')
    result = dict(fonts=digests, proofs=dict(sorted(hashes.items())), samples=len(rows)*SAMPLES,
                  summary=summary.splitlines())
    if second:
        result['heights'] = compare_heights(folder, second, digests)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--fonts', type=Path, default=Path('fonts'))
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--second', type=Path, help='Optional folder with repeated EDIT checks at 100 and 160 px')
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    result = verify(args.folder, args.fonts, args.archive, args.second)
    if args.json:
        args.json.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"{len(result['fonts'])} files, {len(result['proofs'])} matched proofs, {result['samples']} nonblank rows")
