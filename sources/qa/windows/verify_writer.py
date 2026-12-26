"""Check a real Writer save/reopen, style assignments and embedded PDF fonts.

Requires pypdf. Run on the folder returned by check_writer.ps1. Always inspect
the print rendering as well, especially combining marks and short RTL phrases.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

from pypdf import PdfReader


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_json(folder, name):
    return json.loads((folder / name).read_text(encoding='utf-8-sig'))


def check_document(proof, samples, name):
    doc = read_json(proof, name + '.json')
    require(doc['pages'] == len(samples), f"Unexpected {name} page count {doc['pages']}")
    records = iter(doc['rows'])
    checked = []
    for page in samples:
        for _ in range(2):
            next(records)  # Section label and heading
        face = page['style']
        for language, sample in page['samples']:
            record = next(records)
            require(record['text'] == sample, f'Changed text in {name} for {sample!r}')
            checked.append(sample)
            for suffix in ('', 'Asian', 'Complex'):
                props = {
                    'CharFontName': 'Sora', 'CharHeight': page['pt'],
                    'CharWeight': 150 if 'Bold' in face else 100,
                    'CharPosture': 'ITALIC' if 'Italic' in face else 'NONE',
                }
                for key, value in props.items():
                    got = record[key + suffix]
                    require(got == value, f'{name} {sample!r} {key}{suffix} expected {value}, got {got}')
    require(not list(records), f'Unexpected paragraphs in {name}')
    return len(checked)


def font_name(f):
    return re.sub(r'^/?(?:[A-Z]{6}\+)?', '', str(f['/BaseFont']))


def verify(proof, fonts):
    samples = read_json(proof, 'samples.json')
    require(len(samples) == 20 and sum(len(p['samples']) for p in samples) == 336,
            'Incomplete proof plan')
    session = read_json(proof, 'session.json')
    styles = {p['style'] for p in samples}
    require(styles == {'Regular', 'Italic', 'Bold', 'BoldItalic'}, 'Incomplete style set')
    for style in styles:
        file = fonts / 'ttf' / f'Sora-{style}.ttf'
        require(hashlib.sha256(file.read_bytes()).hexdigest() == session['SHA256'][style].lower(),
                f'Stale Writer font {style}')
    with ZipFile(proof / 'Sora.odt') as saved:
        require(saved.testzip() is None and b'opendocument.text' in saved.read('mimetype'),
                'Writer did not save an ODT')
    rows = [check_document(proof, samples, kind) for kind in ('fodt', 'odt')]
    pdf = PdfReader(proof / 'Sora.pdf')
    require(len(pdf.pages) == len(samples), 'Unexpected PDF pagination')
    embedded = {}
    usage = []
    for page, plan in zip(pdf.pages, samples):
        objects = page['/Resources']['/Font']
        for key, ref in objects.items():
            font = ref.get_object()
            name = font_name(font)
            require(name in {f'Sora-{s}' for s in styles}, 'Font fallback in PDF: ' + name)
            desc = font['/DescendantFonts'][0].get_object() if '/DescendantFonts' in font else font
            data = desc['/FontDescriptor']['/FontFile2'].get_object().get_data()
            require(len(data) > 100, 'Empty font in PDF: ' + name)
            embedded[name] = hashlib.sha256(data).hexdigest()
        # Check actual drawing instructions, not just the page's font dictionary.
        current = None
        used = set()
        for values, op in page.get_contents().operations:
            if op == b'Tf':
                current = (font_name(objects[values[0]]), round(float(values[1]), 2))
            if op in (b'Tj', b'TJ') and current is not None:
                used.add(current)
        require((f"Sora-{plan['style']}", plan['pt']) in used,
                f"Unexpected page {plan['page']} face or size: {sorted(used)}")
        usage.append(sorted(used))
    return dict(session=session, pages=len(pdf.pages), checks=rows, embedded=embedded, text_fonts=usage)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('proof', type=Path)
    parser.add_argument('--fonts', type=Path, default=Path('fonts'))
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    result = verify(args.proof, args.fonts)
    if args.json:
        args.json.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(f"{result['pages']} pages, {result['checks'][1]} sample paragraphs, {len(result['embedded'])} embedded faces")
