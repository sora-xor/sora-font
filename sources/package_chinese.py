"""Validate Sora SC, then package the desktop and web fonts for release."""

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from fontTools.ttLib import TTFont

from check_chinese import check_files
from metadata import VERSION, variable_name
from package import STAMP

ROOT = Path(__file__).resolve().parent.parent
README = f"""Sora SC {VERSION} · 简体中文

请安装 Desktop 文件夹内的两款 TTF 可变字体，然后在应用中选择 Sora SC。
直体和斜体均支持 100 至 800 的字重，默认字重为 400。
若已安装早期的 2.100 版本，请同时替换两个文件并重启应用。
如需修复旧 PDF 中的拼音声调和省略号复制问题，请从原文档重新导出 PDF。
在网页上使用时，请将 Web 文件夹中的两个 WOFF2 文件和 sora-sc.css
放在同一目录下，加载该样式表，并将简体中文文本的字体设为 Sora SC。

早上好，Sora！   山中日出   北京 Běijīng   上海 Shànghǎi

Install both variable TTFs from Desktop and choose Sora SC in your app.
Use an application that supports variable fonts. Upright and italic each
cover weights 100 to 800, with Regular at 400.
If you have an earlier 2.100 build, replace both files and restart your
applications. Re-export existing PDFs from the original document to fix
copying of Pinyin tone marks and Chinese ellipses.

For websites, copy the Web folder and load sora-sc.css. Keep both WOFF2
files beside it. To load these large files only on Chinese passages, use

:lang(zh-CN), :lang(zh-Hans) {{ font-family: "Sora SC", sans-serif; }}

Sora SC includes Sora's Latin and Cyrillic, Hanyu Pinyin and 34,184 Han
characters. These cover all 8,105 entries in the 2013 通用规范汉字表 and all
simplified forms listed in the Unicode 18.0 variant data. Some historical
and rare characters outside these sets still need a fallback.

The Chinese drawings include original Sora forms and outlines adapted
from Source Han Sans SC 2.005 and Plangothic V2.9.5795. The additional
3,865 rare characters use weights derived from Plangothic Regular.

Released under the SIL Open Font License 1.1. See OFL.txt for credits
and license terms. SHA256SUMS lists the files in this release.

https://github.com/sora-xor/sora-font
"""


def entries(fonts):
    files = {"README.txt": README.encode(), "Sora SC.png": (ROOT / "docs/sora-sc.png").read_bytes()}
    rules = []
    for italic in (False, True):
        name = variable_name(italic, simplified_chinese=True)
        desktop = fonts / "variable" / (name + ".ttf")
        web = fonts / "woff2" / (name + ".woff2")
        files["Desktop/" + desktop.name] = desktop
        files["Web/" + web.name] = web
        if fonts.resolve() == ROOT / "fonts" and web.read_bytes() != (ROOT / "docs/fonts" / web.name).read_bytes():
            raise ValueError(f"Specimen font differs from {web}")
        if not italic:
            with TTFont(desktop, lazy=True) as ttf:
                notices = ttf["name"].getDebugName(0)
            terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
            files["OFL.txt"] = (notices + "\n\n" + terms[terms.index("This Font Software is licensed"):]).encode()
        rules.append(f"""@font-face {{
  font-family: "Sora SC";
  src: url("{web.name}") format("woff2");
  font-style: {'italic' if italic else 'normal'};
  font-weight: 100 800;
  font-display: swap;
}}
""")
    files["Web/sora-sc.css"] = "\n".join(rules).encode()
    return files


def archive(files, dest):
    dest.mkdir(parents=True, exist_ok=True)
    output = dest / f"SoraSC-{VERSION}.zip"
    with TemporaryDirectory(dir=dest) as temp:
        path = Path(temp) / output.name
        hashes = {}
        with ZipFile(path, "w") as z:
            def write(name, data):
                info = ZipInfo(name, STAMP)
                info.external_attr = 0o100644 << 16
                method = ZIP_STORED if name.endswith(".woff2") else ZIP_DEFLATED
                z.writestr(info, data, compress_type=method, compresslevel=5)

            for name, item in sorted(files.items()):
                data = item.read_bytes() if isinstance(item, Path) else item
                hashes[name] = sha256(data).hexdigest()
                write(name, data)
            manifest = "".join(f"{digest}  {name}\n" for name, digest in hashes.items()).encode()
            write("SHA256SUMS", manifest)
        with ZipFile(path) as z:
            if z.read("SHA256SUMS") != manifest or set(z.namelist()) != files.keys() | {"SHA256SUMS"}:
                raise ValueError("Unexpected Sora SC archive contents")
            for name, digest in hashes.items():
                if sha256(z.read(name)).hexdigest() != digest:
                    raise ValueError(f"Incorrect archive checksum for {name}")
        path.replace(output)
    print(f"Created {output} (SHA-256 {sha256(output.read_bytes()).hexdigest()})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    files = entries(args.fonts)
    check_files(item for item in files.values() if isinstance(item, Path))
    archive(files, args.output)
