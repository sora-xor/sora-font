"""Build an optional unicode-range web package from the four Sora TC variable TTFs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from io import BytesIO
from itertools import batched, groupby, product
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

import brotli
import uharfbuzz as hb
from fontTools.ttLib.woff2 import WOFF2FlavorData, WOFF2Writer, pad

from check import check_shaping, require
from check_traditional_chinese import (COUNTS, EXT, HAN_RANGES, HK_EXTRA, MAIN, MOE_EXTRA,
                                       check_layout, check_variants, check_vertical, sanitized_font)
from extensions.tc_metadata import VERSION
from metadata import WEIGHTS, style
from package import STAMP

ROOT = Path(__file__).resolve().parent.parent
README = f"""Sora TC {VERSION} · 繁體中文 · Web

將 Web 資料夾複製到網站，並在網頁中載入 Web/sora-tc.css。
繁體中文段落請標示 zh-Hant、zh-TW、zh-HK 或 zh-MO。
瀏覽器會依照文字內容及樣式下載所需的字型檔案。

Copy the entire Web folder to your site. Keep all WOFF2 files beside the
stylesheet. Include the stylesheet once, then set the language on the page
or on individual passages. For example,

<link rel="stylesheet" href="Web/sora-tc.css">
<p lang="zh-Hant">Sora 山海之間　臺北</p>
<p lang="zh-HK">香港　搭小輪去尖沙咀</p>

Use zh-Hant or zh-TW for Taiwan, zh-HK for Hong Kong and zh-MO for Macao.
The CSS selects Sora TC followed by Sora TC Ext for rare characters. Both
families support font-weight from 100 through 800 and font-style italic.
Regular is 400. Browsers fetch files on demand. Text changes, other
characters or italics may request additional files.

Use this stylesheet on its own. Its subsets replace the complete Sora TC
webfonts and are intended for the web. Use the full TTFs for installation.
Keep OFL.txt with redistributed copies. See it for credits and license terms.
"""


class WebWriter(WOFF2Writer):
    """Encode HarfBuzz's packed tables directly, choosing a moderate Brotli effort."""

    def encode(self):
        # The pinned fontTools writer's close() always uses Brotli quality 11.
        # Reuse its directory, table handling and checksum logic without changing
        # the global encoder or reprocessing the TrueType outlines in Python.
        self._setHeadTransformFlag()
        self.totalSfntSize = self._calcSFNTChecksumsLengthsAndOffsets()
        data = brotli.compress(self._transformTables(), mode=brotli.MODE_FONT, quality=6)
        self.totalCompressedSize = len(data)
        self.length = self._calcTotalSize()
        self.majorVersion, self.minorVersion = self._getVersion()
        self.reserved = 0
        return pad(self._packTableDirectory() + data, size=4)


def encode(face):
    writer = WebWriter(BytesIO(), len(face.table_tags), flavorData=WOFF2FlavorData(transformedTables=set()))
    for tag in sorted(face.table_tags):
        writer[tag] = face.reference_table(tag).data
    return writer.encode()


def common_han():
    # First Big5 level A440–C67E, excluding gaps between valid byte trails.
    common = {ord(bytes((a, b)).decode("big5"))
              for a, b in product(range(0xA4, 0xC7), range(0x40, 0xFF))
              if b <= 0x7E or (b >= 0xA1 and a < 0xC6)}
    require(len(common) == 5401, "Unexpected Big5 level 1 repertoire")
    # Include additional Hong Kong and Taiwan test characters, the local
    # specimen's lift character and both ideographs with registered variants.
    return common | set(map(ord, HK_EXTRA + MOE_EXTRA + "𨋢兀嗀"))


def is_han(cp):
    return any(a <= cp <= b for a, b in HAN_RANGES)


def partitions(face, family):
    codes = set(face.unicodes)
    han = {cp for cp in codes if is_han(cp)}
    require(len(han) == COUNTS[family], f"Unexpected repertoire for {family}")
    common = codes - han
    if family == MAIN:
        common.update(common_han())
    require(common <= codes, f"Missing common characters in {family}")
    yield "common", common
    remaining = sorted(codes - common)
    # Balance the last file instead of leaving a short tail.
    parts = (len(remaining) + 3599) // 3600
    for i, group in enumerate(batched(remaining, (len(remaining) + parts - 1) // parts), 1):
        yield f"{i:02d}", set(group)


def ranges(codes):
    """Coalesce consecutive Unicode scalars. Keep rare and common ranges disjoint."""
    for _, run in groupby(enumerate(sorted(codes)), lambda item: item[1] - item[0]):
        values = [cp for _, cp in run]
        first, last = values[0], values[-1]
        yield f"U+{first:X}" if first == last else f"U+{first:X}-{last:X}"


def face_rule(family, italic, filename, codes):
    return f"""@font-face {{
  font-family: "{family}";
  src: url("{filename}") format("woff2");
  font-weight: 100 800;
  font-style: {"italic" if italic else "normal"};
  font-display: swap;
  unicode-range: {','.join(ranges(codes))};
}}
"""


def subset_plan(face, codes):
    request = hb.SubsetInput()
    for items in (request.layout_feature_tag_set, request.name_id_set, request.name_lang_id_set):
        items.clear()
        items.invert()
    request.unicode_set.update(codes)
    request.flags = (hb.SubsetFlags.NOTDEF_OUTLINE | hb.SubsetFlags.GLYPH_NAMES |
                     hb.SubsetFlags.NO_BIDI_CLOSURE | hb.SubsetFlags.PASSTHROUGH_UNRECOGNIZED)
    return hb.SubsetPlan(face, request)


def shape(font, codes, language, direction, remap=None):
    buf = hb.Buffer()
    buf.add_codepoints(codes)
    buf.script = "Hani"
    buf.direction = direction
    buf.language = language
    hb.shape(font, buf)
    return [(remap[g.codepoint] if remap else g.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)]


def verify(path, original, plan, codes, family, common):
    """Check what a browser decodes, including aliases reached only through GSUB."""
    font = sanitized_font(path)
    face = font.face
    require(set(face.unicodes) == codes, f"Wrong subset cmap in {path.name}")
    require(face.axis_infos == original.face.axis_infos and len(face.named_instances) == len(WEIGHTS),
            f"Missing weight axis or instances in {path.name}")
    require(face.get_name(0) == original.face.get_name(0), f"Lost copyright notice in {path.name}")
    if common:
        check_shaping(font, 400)
        if family == MAIN:
            check_layout(font)
            check_variants(font)
            check_vertical(font)
    # Compare remapped HarfBuzz glyph IDs and metrics to the original at a
    # non-master weight for every Han character in each regional form.
    han = sorted(cp for cp in codes if is_han(cp))
    if not han:
        return
    original.set_variations({"wght": 613})
    font.set_variations({"wght": 613})
    mapping = dict(plan.new_to_old_glyph_mapping.items())
    for language, direction in product(("zh-TW", "zh-HK", "zh-MO"), ("ltr", "ttb")):
        expected = shape(original, han, language, direction)
        actual = shape(font, han, language, direction, mapping)
        require(all(item[0] for item in actual) and actual == expected,
                f"{path.name} shaping differs for {language} {direction}")


def build_style(job):
    fonts, folder, family, italic = job
    name = family.replace(" ", "") + ("-Italic" if italic else "")
    file = fonts / "variable" / (name + "[wght].ttf")
    source = hb.Face(file.read_bytes())
    require(source.get_name(1) == family and source.get_name(2) == style(400, italic)
            and source.get_name(5) == "Version " + VERSION, f"Unexpected identity for {file}")
    original = hb.Font(source)
    rules, repertoire = [], set()
    for label, codes in partitions(source, family):
        target = folder / f"{name}-{label}.woff2"
        selectors = set(source.variation_selectors) if label == "common" else set()
        plan = subset_plan(source, codes | selectors)
        target.write_bytes(encode(plan.execute()))
        verify(target, original, plan, codes, family, label == "common")
        require(repertoire.isdisjoint(codes), f"Overlapping subsets for {name}")
        repertoire.update(codes)
        rules.append(face_rule(family, italic, target.name, codes | selectors))
        print(f"Verified {target.name}: {len(codes):,} characters, {target.stat().st_size:,} bytes", flush=True)
    require(repertoire == set(source.unicodes), f"Incomplete subsets for {name}")
    return "".join(rules), repertoire, source.get_name(0)


def write_package(folder, output, results):
    for normal, italic in batched(results, 2):
        require(normal[1] == italic[1], "Upright and italic coverage differ")
    require(not any(map(is_han, results[0][1] & results[2][1])), "Overlapping Han families")
    terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    license_text = results[0][2] + "\n\n" + terms[terms.index("This Font Software is licensed"):]
    css = "".join(result[0] for result in results) + """:lang(zh-Hant), :lang(zh-TW), :lang(zh-HK), :lang(zh-MO) {
  font-family: "Sora TC", "Sora TC Ext", sans-serif;
}
"""
    (folder / "sora-tc.css").write_text(css, encoding="utf-8")
    (folder.parent / "OFL.txt").write_text(license_text, encoding="utf-8")
    (folder.parent / "README.txt").write_text(README, encoding="utf-8")
    files = sorted(p for p in folder.parent.rglob("*") if p.is_file())
    archive = folder.parent / output.name
    with ZipFile(archive, "w") as z:
        for file in files:
            entry = ZipInfo(file.relative_to(folder.parent).as_posix(), STAMP)
            entry.external_attr = 0o100644 << 16
            method = ZIP_STORED if file.suffix == ".woff2" else ZIP_DEFLATED
            z.writestr(entry, file.read_bytes(), compress_type=method)
    with ZipFile(archive) as z:
        require(z.testzip() is None, "Invalid web archive")
    archive.replace(output)
    with output.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    output.with_suffix(".zip.sha256").write_text(f"{digest}  {output.name}\n", encoding="ascii")
    print(f"Created {output}")


def package(fonts, dest, jobs):
    dest.mkdir(parents=True, exist_ok=True)
    output = dest / f"SoraTC-{VERSION}-Web.zip"
    with TemporaryDirectory(dir=dest) as temp:
        folder = Path(temp) / "Web"
        folder.mkdir()
        inputs = [(fonts, folder, family, italic) for family, italic in product((MAIN, EXT), (False, True))]
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            results = list(pool.map(build_style, inputs))
        write_package(folder, output, results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    args = parser.parse_args()
    package(args.fonts, args.output, args.jobs)
