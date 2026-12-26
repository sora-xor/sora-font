"""Bind the Windows runs to the full, variable and on-demand release kits."""

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(blob):
    return sha256(blob).hexdigest()


def manifest(text):
    checks = {}
    for line in text.splitlines():
        checksum, name = line.split('  ', 1)
        require(name not in checks and len(checksum) == 64, f'Invalid manifest entry {name}')
        checks[name] = checksum
    return checks


def kit(folder, name, checksum):
    path = folder / name
    require(digest(path.read_bytes()) == checksum, f'Archive checksum mismatch in {name}')
    with ZipFile(path) as release:
        members = release.namelist()
        require(len(members) == len(set(members)), f'Duplicate ZIP member in {name}')
        checks = manifest(release.read('SHA256SUMS').decode('utf-8'))
        require(set(checks) == set(members) - {'SHA256SUMS'}, f'Incomplete SHA256SUMS in {name}')
        for member, expected in checks.items():
            path = PurePosixPath(member)
            require(not path.is_absolute() and '..' not in path.parts and '\\' not in member,
                    f'Unexpected path {member}')
            require(digest(release.read(member)) == expected, f'Changed {member} in {name}')
    return {key: value for key, value in checks.items() if key.endswith(('.ttf', '.otf', '.woff2'))}


def verify(folder, fonts, docs=None, inputs=None):
    prefix = 'Sora-Multilingual'
    names = (prefix + '.zip', prefix + '-Variable.zip', prefix + '-Web.zip')
    hashes = manifest((folder / (prefix + '-SHA256SUMS')).read_text(encoding='utf-8'))
    require(set(names) == set(hashes), 'Unexpected list of release archives')
    full, variables, web = (kit(folder, name, hashes[name]) for name in names)
    require(len(full) == 52 and len(web) == 26 and len(variables) == 4, 'Incomplete font kits')
    require(variables == {p: h for p, h in full.items() if '[wght]' in p}, 'Variable kit differs')
    counts = {ext: sum(p.endswith(ext) for p in full) for ext in ('.ttf', '.otf', '.woff2')}
    require(counts == {'.ttf': 18, '.otf': 16, '.woff2': 18}, f'Wrong format counts {counts}')
    for p, h in full.items():
        rel = PurePosixPath(p).relative_to('fonts')
        require(digest((fonts / rel).read_bytes()) == h, f'Installed font differs: {p}')
        if docs and p in variables and p.endswith('.woff2'):
            require(digest((docs / rel.name).read_bytes()) == h, f'Website font differs: {p}')
    desktop = {p: h for p, h in full.items() if p.endswith(('.ttf', '.otf'))}
    if inputs:
        tested = manifest(inputs.read_text(encoding='utf-8'))
        require(tested == desktop, 'The 34 Windows test inputs differ from the desktop release')
    return {'archives': hashes, 'formats': counts, 'desktop': desktop, 'web': web}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Directory containing the three ZIPs and external manifest')
    parser.add_argument('--fonts', type=Path, help='Default: fonts/ inside the release directory')
    parser.add_argument('--docs', type=Path, help='Optional deployed website fonts directory')
    parser.add_argument('--inputs', type=Path, help='Manifest of the files loaded onto the test drive')
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    result = verify(args.folder, args.fonts or args.folder / 'fonts', args.docs, args.inputs)
    if args.json:
        args.json.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print('All 3 ZIPs and 52 fonts matched. Full family SHA-256', result['archives']['Sora-Multilingual.zip'])
