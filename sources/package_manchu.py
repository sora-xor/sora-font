"""Publish the Manchu variable edition, its webfonts and an offline specimen."""

import argparse
import hashlib
import re
from base64 import b64encode
from pathlib import Path
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import check_font
from metadata import variable_name
from package import ROOT, archive
from specimen import DOCS, read_core


README = """Sora with Manchu
================

Open Sora-Manchu.html to try all 34 letters, four positions and eight
weights. The page works offline without installing the fonts.

For desktop use, install both TrueType files from the variable folder.
The family name is Sora. Use one edition at a time. Each style supports
weights 100 through 800.

Choose Manchu as the text language in an app with Mongolian shaping.
Set lines vertically with columns flowing from left to right. On the web,
use the files in woff2 with lang="mnc", writing-mode: vertical-lr,
text-orientation: sideways and normal letter spacing. Set line-height
to 1.6 to leave room for Ali Gali marks between columns. Untagged words
use the shared Mongolian drawings.

The four excerpts under In context use Wikisource transcriptions with
line breaks replaced by spaces. All four were checked against the printed
Manchu editions described below.

Lingzhi Path and Cloud Embankment    https://wikisource.org/wiki/Special:PermanentLink/793701
Three Character Classic             https://wikisource.org/wiki/ᠰᠠᠨ_ᡯᡳ_ᡤᡳᠩ_ᠨᡳ_ᠪᡳᡨ᠌ᡥᡝ
Ode to Mukden                       https://wikisource.org/wiki/Special:PermanentLink/1390848
Treaty of Nerchinsk                 https://wikisource.org/wiki/Special:PermanentLink/1338622

The Lingzhi Path comparison reproduces three column excerpts from the
National Library of China copy of 御製避暑山莊詩, Manchu edition, 1712.
The public-domain scan is on Wikimedia Commons. In volume 1, start in
column 5 on the right of scan 13 and finish on the left of scan 14.
https://upload.wikimedia.org/wikipedia/commons/d/df/NLC033-010031378-538_御製避暑山莊詩_二卷_第1冊.pdf#page=13

Across both volumes pairs 16 more details of the same printing with live
Manchu text. Read the label as volume, scan, page side and column from
the left. Some examples use Unicode variation selectors to reproduce a
particular printed form. Keep them when copying the text.
https://upload.wikimedia.org/wikipedia/commons/a/a1/NLC033-010031378-539_御製避暑山莊詩_二卷_第2冊.pdf

The loanword h compares twelve syllables from Qingwen qimeng, volume 1,
National Archives of Japan, 278-0142, 1732. Scans 16 and 17 show K, G
and H before a and o. Compare the unmarked curve, dot and hollow ring.
Scans 21, 23 and 24 show H with the endings i, r and n.
https://upload.wikimedia.org/wikipedia/commons/4/42/NAJDA-278-0142_満漢字清文啓蒙1.pdf#page=16

The syllabary and In the later volumes add 24 comparisons from all
four books of the same printing. In I.18 R1, read volume 1, scan 18,
right page, column 1 from the left. The middle volumes show dialogues
and grammar. The final volume pairs fengse with fungse and ton with
tun. Keep U+180B after the isolated genitive i in III.8 to request
its short form.
https://upload.wikimedia.org/wikipedia/commons/4/42/NAJDA-278-0142_満漢字清文啓蒙1.pdf#page=18
https://upload.wikimedia.org/wikipedia/commons/7/78/NAJDA-278-0142_満漢字清文啓蒙2.pdf#page=62
https://upload.wikimedia.org/wikipedia/commons/2/24/NAJDA-278-0142_満漢字清文啓蒙3.pdf#page=8
https://upload.wikimedia.org/wikipedia/commons/a/a1/NAJDA-278-0142_満漢字清文啓蒙4.pdf#page=5

The first stroke of fengse compares the Sanhuaitang printing of
Qingwen qimeng with the imperial dictionary Yuzhi zengding Qingwen
jian, book 36. Type ᡶᡝᠩᠰᡝ without a selector. The long initial crosses
the stem in fe and fengse. The short initial starts on it in fi and
fileku. U+180B after f explicitly requests the short initial before e.
https://upload.wikimedia.org/wikipedia/commons/6/6f/NCPSSD-70040219_清文啓蒙四卷_第一册.pdf#page=16
https://upload.wikimedia.org/wikipedia/commons/5/5b/NCPSSD-70040222_清文啓蒙四卷_第四册.pdf#page=5

The Sanhuaitang syllabary and Two strokes in one word add 24 details
from all four books of this printing. Compare the two f strokes in
ᠵᠠᡶᠠᡶᡳ (jafafi, II.21 L4). The first crosses the stem and turns inward.
The second begins on the stem. Both use ordinary U+1876. In II.28 L5,
ᡯ᠋ᡳ ᡳ uses U+180B for the short dz arm and U+202F before the particle.
In IV.5 L5, compare the endings of ᡶᡠᠩᡴᡡ (wooden block) and ᡶᡠᠩᡴᡠ (towel).
https://upload.wikimedia.org/wikipedia/commons/6/6f/NCPSSD-70040219_清文啓蒙四卷_第一册.pdf#page=18
https://upload.wikimedia.org/wikipedia/commons/f/f9/NCPSSD-70040220_清文啓蒙四卷_第二册.pdf#page=21
https://upload.wikimedia.org/wikipedia/commons/4/49/NCPSSD-70040221_清文啓蒙四卷_第三册.pdf#page=31
https://upload.wikimedia.org/wikipedia/commons/4/4d/NAJDA-278-0115_御製増訂清文鑑36.pdf#page=20

Three settings of jafafi shows the heading tufun jafafi kurbume
fiyelembi and two smaller occurrences of jafafi in the imperial
dictionary (book 19, juan 8, leaf 42a). Compare the slope of the
first f with the short second f. In ᡨᡠᡶᡠᠨ (tufun) the upright extends
above the pointed loop. The last two examples come from the 1732
primer and Möllendorff's A Manchu Grammar (1892), p. 25.
https://www.digital.archives.go.jp/img/4052234#43
https://upload.wikimedia.org/wikipedia/commons/7/78/NAJDA-278-0142_満漢字清文啓蒙2.pdf#page=22
https://upload.wikimedia.org/wikipedia/commons/0/0f/A_Manchu_grammar%2C_with_analysed_texts_%28IA_cu31924023341112%29.pdf#page=37

Three panels add 40 details from Yuzhi zengding Qingwen jian.
The archive identifies the syllabary in book 3 as a manuscript copy.
Reading the dictionary uses printed entries. Compare zhi, dzeng and ding in
the small glosses beside 製增訂. U+180B selects the pointed d in ding.
Labels give book.scan and column from the left on the indicated page.
Compare ᠺᠠ ᡬᠠ ᡭᠠ and the short arm of ᡯ᠋ᡳ (U+180B after dz). In ᡝᡴ (ek)
and ᠠᠪ (ab), follow the final stroke down to the left. The printed
entries include Non ula, a river name, and ice gisun, new words.
National Archives of Japan, 278-0115
https://www.digital.archives.go.jp/file/1070464
https://www.digital.archives.go.jp/img/4052163#4
https://www.digital.archives.go.jp/img/4052163#13
https://www.digital.archives.go.jp/img/4052163#19
https://www.digital.archives.go.jp/img/4052173#3
https://www.digital.archives.go.jp/img/4050721#9
https://www.digital.archives.go.jp/img/4050725#9

The palace syllabary, Two endings for k and Rare spellings show 36
details of the printed 十二字頭 in the Berlin copy of the same work.
Read 48 · 6 as image 48, column 6 from the left. Compare the lower
strokes of ᡭᠠ (Ha) and ᡯ᠋ᡳ (dzi), then the endings of ᡭᠠᡴ and ᡭᠣᡴ.
Staatsbibliothek zu Berlin – Preußischer Kulturbesitz
Libri sin. 135/142, vol. 1, PPN3346157709
https://resolver.staatsbibliothek-berlin.de/SBB0000C11D00010043
https://resolver.staatsbibliothek-berlin.de/SBB0000C11D00010048
https://resolver.staatsbibliothek-berlin.de/SBB0000C11D00010068
The Vienna copy is available at https://viewer.onb.ac.at/ABO_+Z43213109

The Three Character Classic uses a single point after lashalahabi in
the 1832 blockprint, Harvard-Yenching Library, TMO 5161 1132.3.
https://mps.lib.harvard.edu/assets/images/drs:45708565/full/1800,/0/default.jpg
https://mps.lib.harvard.edu/assets/images/drs:45708569/full/1800,/0/default.jpg

The place names and single points in the Ode to Mukden agree with
Klaproth, Chrestomathie mandchou (1828), p. 80, columns 2 and 3.
https://archive.org/details/chrestomathieman00klap/page/80/mode/1up

The 1889 printing of the Treaty of Nerchinsk (pp. 9–10) shows two
diagonals in ainaha. Reading the prints compares this form with the
Wikisource transcription, which uses U+180C after the letter i.
https://upload.wikimedia.org/wikipedia/commons/6/60/Сборник_договоров_России_с_Китаем_1689-1881_гг_1889.pdf#page=23

This edition includes Manchu, Mongolian, Latin and Cyrillic. Some unusual
variants and consonant clusters use shared Mongolian forms. The shared
outlines and shaping rules are adapted from Noto Sans Mongolian. See
OFL.txt for license and credits.

Source and build instructions
https://github.com/sora-xor/sora-font/blob/master/documentation/Manchu.md
"""


def check_pair(desktop, web):
    """WOFF2 can repack glyf and loca. Compare the actual points and metrics."""
    with TTFont(desktop) as a, TTFont(web) as b:
        if a.getGlyphOrder() != b.getGlyphOrder() or a["hmtx"].metrics != b["hmtx"].metrics:
            raise ValueError(f"Desktop and web glyphs or advances differ for {desktop.name}")
        for tag in ("cmap", "GDEF", "GSUB", "GPOS", "fvar", "gvar", "STAT", "name"):
            if a.reader[tag] != b.reader[tag]:
                raise ValueError(f"Different {tag} tables for {desktop.name} and {web.name}")
        for name in a.getGlyphOrder():
            ga, gb = a["glyf"][name], b["glyf"][name]
            if ga.getCoordinates(a["glyf"]) != gb.getCoordinates(b["glyf"]):
                raise ValueError(f"Different outlines for {name} in {desktop.name} and {web.name}")


def package(fonts):
    license_text = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    files = {"OFL.txt": license_text.encode(), "AUTHORS.txt": (ROOT / "AUTHORS.txt").read_bytes(),
             "README.txt": README.encode()}
    html = (DOCS / "manchu.html").read_text(encoding="utf-8")
    css = read_core("specimen.css")
    html = html.replace('<link rel="stylesheet" href="specimen.css">', f"<style>{css}</style>")
    logo = b64encode((DOCS / "sora.svg").read_bytes()).decode()
    html = html.replace("sora.svg", "data:image/svg+xml;base64," + logo)
    html = html.replace('<a class="brand" href="index.html">', '<a class="brand" href="#title">')
    html = html.replace('<a href="index.html">Full specimen', '<a href="#letters-title">Alphabet')
    images = re.findall(r'src="(manchu/[a-z0-9-]+\.jpg)"', html)
    if len(images) != len(set(images)) or set(images) != {
            f"manchu/{p.name}" for p in (DOCS / "manchu").glob("*.jpg")}:
        raise ValueError("Each Manchu scan detail must appear once in the specimen")
    for image in images:
        data = b64encode((DOCS / image).read_bytes()).decode()
        html = html.replace(f'src="{image}"', f'src="data:image/jpeg;base64,{data}"')
    html = html.replace("</body>", f'<script type="text/plain" id="license">{license_text}</script>\n</body>')
    coverage = None
    for italic in (False, True):
        name = variable_name(italic)
        ttf = f"variable/{name}.ttf"
        web = f"woff2/{name}.woff2"
        for path in (ttf, web):
            with TTFont(fonts / path) as font:
                if "fvar" not in font or "u1808.mnc" not in font.getGlyphOrder():
                    raise ValueError(f"Expected a variable Sora with Manchu in {path}")
                if coverage is None:
                    coverage = set(font.getBestCmap())
            check_font(fonts / path, italic, None, coverage)
            files[path] = (fonts / path).read_bytes()
        check_pair(fonts / ttf, fonts / web)
        url = "fonts/" + quote(name + ".woff2")
        if url not in html:
            raise ValueError(f"Missing reference to {url}")
        html = html.replace(url, "data:font/woff2;base64," + b64encode(files[web]).decode())
    if re.search(r'href="(?!#|data:)|url\("(?!data:)', html):
        raise ValueError("Review external links in the offline specimen")
    files["Sora-Manchu.html"] = html.encode()
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    archive_path = dist / "Sora-Manchu.zip"
    archive(archive_path, files)
    with ZipFile(archive_path) as packed:
        if set(packed.namelist()) != set(files) or any(packed.read(k) != v for k, v in files.items()):
            raise ValueError("Manchu archive differs from the tested files")
    for name, data in files.items():
        path = ROOT / "output" / "Sora-Manchu" / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
        if name.startswith("woff2/"):
            preview = DOCS / "fonts" / path.name.replace("Sora", "SoraManchu", 1)
            preview.parent.mkdir(exist_ok=True)
            preview.write_bytes(data)
    specimen = dist / "Sora-Manchu.html"
    specimen.write_bytes(files[specimen.name])
    (dist / "Sora-Manchu-SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
        for path in (archive_path, specimen)
    ), encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, help="Directory produced by build.sh --manchu")
    package(parser.parse_args().fonts)
