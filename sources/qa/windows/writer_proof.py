"""Make an editable multilingual test for LibreOffice Writer from the WPF corpus."""

import argparse
import json
import re
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

SOURCE = Path(__file__).resolve().parents[2] / 'check_multilingual_windows.cs'
STYLES = ('Regular', 'Italic', 'Bold', 'BoldItalic')
EXTRA = (
    ('uk', 'Ки́їв · Украї́на · молоко́ · ё́'),
    ('ar', 'الْعَرَبِيَّة · نیلا آسمان · ދިވެހި'),
    ('my', 'ကြည့်ရှု ရွှေ · ខ្មែរ · རྫོང་ཁ'),
    ('hi', 'ः ख छ ख़ १ ॿ · ฐ ๏ ๕'),
    ('dv', 'ދިވެހި ބަސް'),
    ('dv', 'ޤޫ ފޭ ޕޫ'),
    ('dv', 'ހި · ި · ◌ި'),
    ('dv', 'ދިވެހި، ޤޫ ފޭ ޕޫ؟ ދިވެހި ބަސް'),
    ('ar', 'لِإِعَادَةِ · جَزِيرَةٌ'),
    ('he', '(וַ֚) · יְבָרֶכְךָ֥, · עִבְרִית,'),
    ('ur', 'ئ— (پاکستان) اردو؟'),
    ('my', 'ပေါ်) · ခေါ်” · မြှိုက် · စက္ကန့်၂'),
    ('my', 'ကြယ်ရောင်'),
    ('my', 'ကြယ်ရောင်'),
    ('sk', "veľký · choď! · loď' · ț] · «î»"),
    ('mn', '(ᠬᠡᠯᠡ) · (ᠮᠠᠨᠵᡠ) · ᠹᢩ · ᡧᢩ'),
    ('bo', 'རྡོ༽ · (རྡོ) · ཙོརྫོ · ཚེཙོ'),
    ('bn', 'English / তৈরি · দৈনিক · বৈঠক'),
    ('ka', 'Wi wi mi · ჟფშცწჰ · ᲟᲤᲨᲪᲬᲰ'),
)


def samples():
    data = SOURCE.read_text(encoding='utf-8').split('Samples = {', 1)[1].split('};', 1)[0]
    rows = re.findall(r'\{\s*"([^"]*)",\s*"([^"]+)"\s*\}', data)
    if len(rows) != 23:
        raise ValueError('Update the Writer page plan for the revised WPF corpus')
    return rows + list(EXTRA)


def paragraphs():
    rows = samples()
    for style in STYLES:
        for size, per_page in [(12, 21), (24, 14)]:
            for start in range(0, len(rows), per_page):
                yield style, size, start, rows[start:start + per_page]


def style_xml(key, name, size, language='en', attrs='', extra='', color='#112238'):
    slant = 'italic' if 'Italic' in name else 'normal'
    weight = 'bold' if 'Bold' in name else 'normal'
    rtl = language in ('ar', 'he', 'dv', 'ur')
    typography = ''
    for suffix in ('', '-complex', '-asian'):
        ns = 'style' if suffix else 'fo'
        typography += (f' style:font-name{suffix}="Sora" {ns}:font-size{suffix}="{size}pt"'
                       f' {ns}:font-weight{suffix}="{weight}" {ns}:font-style{suffix}="{slant}"'
                       f' {ns}:language{suffix}="{language}"')
    direction = 'rl-tb' if rtl else 'lr-tb'
    return f"""<style:style style:name="{key}" style:family="paragraph" {extra}>
<style:paragraph-properties style:writing-mode="{direction}" fo:text-align="start" {attrs}/>
<style:text-properties fo:color="{color}" {typography}/>
</style:style>"""


def write(folder):
    folder.mkdir(exist_ok=True, parents=True)
    styles = [
        style_xml('First', 'Bold', 10, extra='style:master-page-name="Standard"', color='#126961'),
        style_xml('Break', 'Bold', 10, attrs='fo:break-before="page"', color='#126961'),
        style_xml('Title', 'Regular', 21, attrs='fo:margin-bottom="0.55cm" '
                  'fo:padding-bottom="0.20cm" fo:border-bottom="0.03cm solid #126961"'),
    ]
    parts, manifest = [], []
    pages = list(paragraphs())
    for page, (face, size, start, rows) in enumerate(pages, 1):
        banner = 'First' if page == 1 else 'Break'
        parts.append(f'<text:p text:style-name="{banner}">SORA / 2.100   ·   WINDOWS   /   {page:02d} OF {len(pages)}</text:p>')
        label = face.replace('BoldItalic', 'Bold Italic')
        parts.append(f'<text:p text:style-name="Title">{label}   /   {size} pt   ·   {start+1:02d}–{start+len(rows):02d}</text:p>')
        manifest.append(dict(page=page, style=face, pt=size, samples=rows))
        for number, (locale, sample) in enumerate(rows, 1):
            key = f'P{page}R{number}'
            lang = locale.split('-')[0] or 'zxx'
            margin = '0.20' if size == 12 else '0.08'
            styles.append(style_xml(key, face, size, lang, attrs=f'fo:margin-bottom="{margin}cm"'))
            parts.append(f'<text:p text:style-name="{key}">{escape(sample)}</text:p>')
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
 xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"
 xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
 office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.text">
<office:font-face-decls><style:font-face style:name="Sora" svg:font-family="Sora"/></office:font-face-decls>
<office:styles><style:default-style style:family="paragraph">
<style:paragraph-properties fo:margin="0cm" fo:widows="1" fo:orphans="1"/>
</style:default-style></office:styles>
<office:automatic-styles><style:page-layout style:name="Sheet">
<style:page-layout-properties fo:page-width="23cm" fo:page-height="33cm" fo:margin="1.7cm" style:print-orientation="portrait"/>
</style:page-layout>{''.join(styles)}</office:automatic-styles>
<office:master-styles><style:master-page style:name="Standard" style:page-layout-name="Sheet"/></office:master-styles>
<office:body><office:text>{''.join(parts)}</office:text></office:body></office:document>
"""
    ElementTree.fromstring(xml)
    (folder / 'Sora.fodt').write_text(xml, encoding='utf-8')
    (folder / 'samples.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    write(parser.parse_args().output)
