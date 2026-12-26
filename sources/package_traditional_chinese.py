"""Package both Sora TC families, web stylesheet and offline specimen."""

import argparse
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

from fontTools.ttLib import TTFont

from check import require
from check_traditional_chinese import (COUNTS, EXT, MAIN, check_font, check_pair, check_unihan,
                                       sanitized_font, traditional_repertoire)
from extensions.tc_metadata import VERSION
from metadata import variable_name
from package import STAMP
from specimen import DOCS

ROOT = Path(__file__).resolve().parent.parent
README = f"""Sora TC {VERSION}  ·  繁體中文

解壓縮後，用瀏覽器開啟 Web/index.html，即可離線試排。
請安裝 Desktop 資料夾內的四個 TTF 檔案。一般排版請選擇 Sora TC。
如需顯示罕用字，請將 Sora TC Ext 設為後備字型。若軟體無法指定
後備字型，可選取個別罕用字，將字型改為 Sora TC Ext。

預設採用臺灣字形。若排版軟體支援 OpenType 在地化字形功能，
可將文字語言設為香港或澳門，查看「香、骨、直、返、邊、茶」等字的差異。
字重從 100 到 800，標準字重為 400，直體與斜體各有八種字重。

Extract the ZIP and open Web/index.html in a browser to try Sora TC offline.

Install all four variable TTFs from Desktop. Choose Sora TC for Traditional
Chinese and English. Set Sora TC Ext as the next fallback for rare characters.
In apps without a fallback setting, select individual rare characters and
apply Sora TC Ext. For example, 𠀀 and 𪚥 use the extension.

Each family includes upright and italic styles, with a continuous weight
range of 100 to 800. Regular is 400. Taiwan forms are the default. Use the
Hong Kong or Macao language setting to select localized forms where supported.

For the web, copy the Web folder and load sora-tc.css. Set the text language
to zh-Hant or zh-TW for Taiwan, zh-HK for Hong Kong or zh-MO for Macao.
All four WOFF2 files should be beside the stylesheet.

The two families cover 65,905 distinct Han characters, including the Taiwan,
Hong Kong and Macao source references in Unicode 18.0 Unihan.
Sora TC includes Zhuyin, Big5, CP950 and the Hong Kong supplement.
The fonts adapt Source Han Sans TC 2.005 and Plangothic 2.9.5795.
See OFL.txt for credits and license terms.

https://github.com/sora-xor/sora-font
"""


def package(fonts, dest, unihan=None):
    html = (DOCS / "sora-tc.html").read_text(encoding="utf-8")
    html = html.replace('href="fonts/sora-tc.css"', 'href="sora-tc.css"')
    html = html.replace("https://openfontlicense.org/open-font-license-official-text/", "../OFL.txt")
    entries = {
        "README.txt": README.encode(),
        "Sora TC.png": DOCS / "sora-tc.png",
        "Web/index.html": html.encode(),
        "Web/sora-tc.css": DOCS / "fonts/sora-tc.css",
    }
    required = traditional_repertoire()
    families = {}
    for family in COUNTS:
        for italic in (False, True):
            name = variable_name(italic, traditional_chinese=True).replace("SoraTC", family.replace(" ", ""))
            path = fonts / "variable" / (name + ".ttf")
            web = fonts / "woff2" / (name + ".woff2")
            with path.open("rb") as desktop_file, web.open("rb") as web_file:
                require(desktop_file.read(4) == b"\x00\x01\x00\x00" and web_file.read(4) == b"wOF2",
                        f"Incorrect file format for {name}")
            desktop_font, web_font = sanitized_font(path), sanitized_font(web)
            for file, decoded in ((path, desktop_font), (web, web_font)):
                actual, han = check_font(file, required, font=decoded)
                require(actual == family and families.setdefault(family, han) == han,
                        f"Unexpected family or coverage in {file}")
            check_pair(desktop_font, web_font)
            print(f"Verified {name} desktop and web files", flush=True)
            if family == MAIN and not italic:
                with TTFont(path, lazy=True) as font:
                    names = font["name"]
                    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
                    license_text = names.getDebugName(0) + "\n\n" + terms[terms.index("This Font Software is licensed"):]
                    entries["OFL.txt"] = license_text.encode()
            entries["Desktop/" + path.name] = path
            entries["Web/" + web.name] = web

    require(families[MAIN].isdisjoint(families[EXT]), "Overlapping Traditional Chinese repertoires")
    if unihan:
        check_unihan(unihan, families)

    dest.mkdir(parents=True, exist_ok=True)
    output = dest / f"SoraTC-{VERSION}.zip"
    with TemporaryDirectory(dir=dest) as folder:
        path = Path(folder) / output.name
        with ZipFile(path, "w") as z:
            for target, value in sorted(entries.items()):
                info = ZipInfo(target, STAMP)
                info.external_attr = 0o100644 << 16
                # WOFF2 already uses Brotli compression.
                method = ZIP_STORED if target.endswith(".woff2") else ZIP_DEFLATED
                z.writestr(info, value if isinstance(value, bytes) else value.read_bytes(),
                           compress_type=method, compresslevel=4)
        with ZipFile(path) as z:
            require(z.testzip() is None, "Invalid Traditional Chinese archive")
        path.replace(output)
    with output.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    output.with_suffix(".zip.sha256").write_text(f"{digest}  {output.name}\n", encoding="ascii")
    print(f"Created {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--unihan", type=Path, help="also check the Unicode 18 Unihan.zip inventory")
    args = parser.parse_args()
    package(args.fonts, args.output, args.unihan)
