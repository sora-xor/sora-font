"""Validate and package an installable Sora JP release and offline kana chart."""

import argparse
from base64 import b64encode
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

import ots
import uharfbuzz as hb
from fontTools import subset
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

from jp_checks import require
from check_japanese import KANA, check_font, check_kana_drawings, check_vertical, check_widths, jis_kanji
from jp_metadata import VERSION, variable_name


ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
STAMP = (2026, 12, 26, 0, 0, 0)

README = f"""Sora JP {VERSION} ・ 日本語

Desktop フォルダーの TTF ファイルを 2 つともインストールし、
アプリで「Sora JP」を選んでください。ウェイトは 100〜800 で、標準は 400 です。
Kana.html をブラウザーで開くと、全角と半角を見比べられます。

半角カタカナは「ｿﾗ」のように直接入力できます。ひらがなや漢字を半角に
するには、OpenType の半角字形（hwid）を有効にしてください。
全角字形（fwid）を有効にすると「ﾃﾞｻﾞｲﾝ」は「デザイン」と表示されます。

Install both variable TTFs from Desktop and choose Sora JP. Replace earlier
copies of Sora JP to avoid duplicate entries. Regular is 400. Both styles
support weights from 100 through 800. Open Kana.html to compare widths
and weights offline. Kana.png and Sora JP.png are printable specimens.

Type half-width katakana directly, e.g. ｿﾗ. In apps with OpenType controls,
use Half Widths (hwid) for hiragana, katakana and kanji. Use Full Widths
(fwid) to display ﾃﾞｻﾞｲﾝ as デザイン. Select one width feature at a time.

For the web, copy Web to your site and load sora-jp.css. Keep the WOFF2
files beside it and mark Japanese text with lang="ja". For example,

<link rel="stylesheet" href="Web/sora-jp.css">
<p lang="ja">Sora 空　そら・ソラ・ｿﾗ</p>

Sora JP includes original hiragana and katakana in both widths and 30,290
encoded Han characters, including all 13,109 distinct JIS X 0208, X 0212
and X 0213 kanji. Hentaigana and some rare variants need a fallback font.
Kanji and other symbols are adapted from Noto Sans CJK JP 2.004.
See OFL.txt for the SIL Open Font License and credits.
https://github.com/sora-xor/sora-font
"""


class ChartText(HTMLParser):
    """Collect the printed text of the chart, including its controls."""

    def __init__(self, html):
        super().__init__()
        self.visible = False
        self.codes = set(range(32, 127))
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag in ("body", "script"):
            self.visible = tag == "body"

    def handle_data(self, data):
        if self.visible:
            self.codes.update(ord(c) for c in data if c.isprintable() or c == "　")


def preview_font(ttf, target, codes):
    """Keep the original variable drawings and width substitutions for the chart."""
    options = subset.Options()
    options.layout_features = ["*"]
    options.drop_tables += ["meta"]
    options.name_IDs = ["*"]
    with TTFont(ttf, recalcTimestamp=False) as font:
        sub = subset.Subsetter(options=options)
        sub.populate(unicodes=codes)
        sub.subset(font)
        font.flavor = "woff2"
        font.save(target)
    decoded = target.with_suffix(".ttf")
    ots.sanitize(str(target), str(decoded), capture_output=True, check=True)
    preview = hb.Font(hb.Face(decoded.read_bytes()))
    require(codes <= set(preview.face.unicodes), f"Missing chart characters in {target.name}")
    require(target.stat().st_size < 256 * 1024, f"Oversized chart font {target.name}")
    check_kana_drawings(preview, decoded)
    check_vertical(preview)
    check_widths(preview)
    return target.read_bytes()


def check_pair(desktop, web):
    """Compare sanitized tables, allowing WOFF2 to repack TrueType contours."""
    require(set(desktop.face.table_tags) == set(web.face.table_tags), "Desktop and web table sets differ")
    for tag in desktop.face.table_tags:
        if tag in ("head", "glyf", "loca"):
            continue
        require(desktop.face.reference_table(tag).data == web.face.reference_table(tag).data,
                f"Desktop and web fonts disagree in {tag}")
    for gid in range(desktop.face.glyph_count):
        a, b = RecordingPen(), RecordingPen()
        desktop.draw_glyph_with_pen(gid, a)
        web.draw_glyph_with_pen(gid, b)
        require(a.value == b.value, f"Desktop and web outlines differ for glyph {gid}")


def checksum(name, data):
    return f"{sha256(data).hexdigest()}  {name}\n"


def write_archive(entries, work, output):
    """Verify and replace a release ZIP and its checksum in the destination directory."""
    entries["SHA256SUMS"] = "".join(checksum(name, data) for name, data in sorted(entries.items())).encode()
    archive = work / output.name
    with ZipFile(archive, "w") as z:
        for name, data in sorted(entries.items()):
            info = ZipInfo(name, STAMP)
            info.external_attr = 0o100644 << 16
            method = ZIP_STORED if name.endswith((".woff2", ".png")) else ZIP_DEFLATED
            z.writestr(info, data, compress_type=method, compresslevel=4)
    with ZipFile(archive) as z:
        for name, data in entries.items():
            require(z.read(name) == data, f"Corrupt archive entry {name}")
    digest = output.with_suffix(".zip.sha256")
    (work / digest.name).write_text(checksum(output.name, archive.read_bytes()), encoding="utf-8")
    archive.replace(output)
    (work / digest.name).replace(digest)
    print(f"Created {output} and {digest}")


def package(fonts, dest, update_site=False):
    """Build a deterministic ZIP. Never publish a partially validated family."""
    html = (DOCS / "kana.html").read_text(encoding="utf-8")
    codes = ChartText(html).codes | KANA | set(range(0xFF01, 0xFFA0)) | set(map(ord, "゙゚。「」、〱〲〳〴〵―"))
    css = (DOCS / "fonts/sora-jp.css").read_bytes()
    entries = {"README.txt": README.encode(), "Web/sora-jp.css": css,
               "Kana.png": (DOCS / "sora-jp-kana.png").read_bytes(),
               "Sora JP.png": (DOCS / "sora-jp.png").read_bytes()}
    site = {}
    kanji = jis_kanji()
    dest.mkdir(parents=True, exist_ok=True)
    output = dest / f"SoraJP-{VERSION}.zip"
    with TemporaryDirectory(dir=dest) as tmp:
        work = Path(tmp)
        for italic in (False, True):
            stem = variable_name(italic, japanese=True)
            ttf = fonts / "variable" / (stem + ".ttf")
            web = fonts / "woff2" / (stem + ".woff2")
            print(f"Checking {stem} against the kana masters and {len(kanji):,} JIS kanji", flush=True)
            desktop = check_font(ttf, kanji)
            check_pair(desktop, check_font(web, kanji))
            if not italic:
                terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
                notice = desktop.face.get_name(hb.OTNameIdPredefined.COPYRIGHT)
                license_text = notice + "\n\n" + terms[terms.index("This Font Software is licensed"):]
                entries["OFL.txt"] = license_text.encode()
                repertoire = set(desktop.face.unicodes)
            else:
                require(repertoire == set(desktop.face.unicodes), "Mismatched upright and italic character sets")
            entries["Desktop/" + ttf.name] = ttf.read_bytes()
            entries["Web/" + web.name] = web.read_bytes()
            small = preview_font(ttf, work / web.name, codes)
            url = "fonts/kana/" + quote(web.name)
            require(url in html and quote(web.name).encode() in css, f"Missing web link for {stem}")
            html = html.replace(url, "data:font/woff2;base64," + b64encode(small).decode("ascii"))
            site[web.name] = entries["Web/" + web.name]
            site["kana/" + web.name] = small
            print(f"Verified {stem} and {len(small):,}-byte chart font", flush=True)

        entries["Kana.html"] = html.replace("sora-jp-kana.png", "Kana.png").encode()
        if update_site:
            for name, data in site.items():
                target = DOCS / "fonts" / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        write_archive(entries, work, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--update-site", action="store_true", help="refresh full and preview WOFF2s in docs/fonts")
    args = parser.parse_args()
    package(args.fonts, args.output, args.update_site)
