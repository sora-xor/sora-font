"""Build the on-demand Sora JP web edition with disjoint CSS Unicode ranges."""

import argparse
import unicodedata
from itertools import batched
from pathlib import Path
from tempfile import TemporaryDirectory

import ots
import uharfbuzz as hb

from jp_checks import require
from check_japanese import check_kana_drawings, check_vertical, check_widths, jis_kanji
from jp_metadata import VERSION, style, variable_name
from package_japanese import ROOT, write_archive
from jp_woff2 import encode, face_rule, subset_plan

README = f"""Sora JP {VERSION} ・ Web

Web フォルダーをサイトにコピーして sora-jp.css を読み込みます。
日本語の文章には lang="ja" を指定してください。
ひらがな・カタカナ・JIS 第1水準漢字などをまとめて読み込みます。
そのほかの漢字は必要に応じてダウンロードされます。

Copy the entire Web folder to your site. Serve the WOFF2 files next to
sora-jp.css. Load just this stylesheet and mark Japanese passages with
lang="ja". Avoid preloading the fonts. The browser selects the files.

<link rel="stylesheet" href="Web/sora-jp.css">
<p lang="ja">Sora 空　そら・ソラ・ｿﾗ</p>
<p lang="ja" style="font-feature-settings: 'hwid' 1">ひらがな</p>

Upright and italic both support weights 100 to 800. Each style has one
file for kana, Latin, Cyrillic, symbols and the 2,965 JIS level 1 kanji.
Further kanji load on demand. This delivery option retains the complete
Sora JP character set. Use the desktop TTFs for installation.

Keep OFL.txt with redistributed copies. It includes the license and credits.
"""


def groups(codes):
    """Keep kana, their combining marks and all width conversions together."""
    han = {cp for cp in codes if unicodedata.name(chr(cp), "").startswith(
        ("CJK UNIFIED IDEOGRAPH-", "CJK COMPATIBILITY IDEOGRAPH-"))}
    # JIS X 0208 rows 16–47. The last row stops after position 51.
    common = {ord(bytes((0xA0 + row, 0xA0 + cell)).decode("euc_jp"))
              for row in range(16, 48) for cell in range(1, 52 if row == 47 else 95)}
    require(len(common) == 2965 and common <= han, "Incomplete JIS level 1")
    require(len(han) >= 30290 and jis_kanji() <= han, "Incomplete Japanese repertoire")
    yield "common", codes - han | common
    for number, page in enumerate(batched(sorted(han - common), 1600), 1):
        yield f"{number:02}", set(page)


def variants(face):
    return {(cp, vs) for vs in face.variation_selectors for cp in face.variation_unicodes(vs)}


def verify(path, original, plan, codes, sequences, common):
    """Test the decoded webfont, including glyphs reached only through GSUB."""
    ttf = path.with_suffix(".ttf")
    ots.sanitize(str(path), str(ttf), capture_output=True, check=True)
    font = hb.Font(hb.Face(ttf.read_bytes()))
    require(set(font.face.unicodes) == codes, f"Wrong character coverage in {path.name}")
    require(variants(font.face) == sequences, f"Wrong variation sequences in {path.name}")
    require(font.face.axis_infos == original.face.axis_infos, f"Incorrect axis in {path.name}")
    require(font.face.get_name(0) == original.face.get_name(0), f"Lost credits in {path.name}")
    if common:
        check_kana_drawings(font, ttf)
        check_vertical(font)
        check_widths(font)

    # Subsetting renumbers glyphs. Compare the actual substituted IDs against
    # the source in both widths, including each character with a selector.
    remap = dict(plan.new_to_old_glyph_mapping.items())
    points = sorted(c for c in codes if c >= 0x3400)
    points.extend(cp for pair in sorted(sequences) for cp in pair)

    def run(face, narrow, mapping=None):
        buf = hb.Buffer()
        buf.add_codepoints(points)
        buf.script, buf.language, buf.direction = "Hani", "ja", "ltr"
        hb.shape(face, buf, {"hwid": narrow})
        return [(mapping[g.codepoint] if mapping else g.codepoint, p.x_advance)
                for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)]

    for narrow in (False, True):
        require(run(original, narrow) == run(font, narrow, remap), f"Shaping mismatch in {path.name}")


def package(fonts, dest):
    output = dest / f"SoraJP-{VERSION}-Web.zip"
    dest.mkdir(exist_ok=True, parents=True)
    entries = {"README.txt": README.encode()}
    rules = []
    with TemporaryDirectory(dir=dest) as tmp:
        work = Path(tmp)
        for italic in (False, True):
            path = fonts / "variable" / (variable_name(italic, japanese=True) + ".ttf")
            face = hb.Face(path.read_bytes())
            require(face.get_name(1) == "Sora JP" and face.get_name(2) == style(400, italic)
                    and face.get_name(5) == "Version " + VERSION, f"Unexpected font {path}")
            codes, sequences = set(face.unicodes), variants(face)
            require(len(sequences) >= 14788, f"Missing variation sequences in {path}")
            if not italic:
                repertoire = codes, sequences
                terms = (ROOT / "OFL.txt").read_text(encoding="utf-8")
                entries["OFL.txt"] = (face.get_name(0) + "\n\n" + terms[terms.index("This Font Software is licensed"):]).encode()
            else:
                require(repertoire == (codes, sequences), "Different upright and italic repertoires")
            seen = set()
            for label, part in groups(codes):
                require(seen.isdisjoint(part), "Duplicate character in Japanese web subsets")
                seen.update(part)
                selected = {(cp, vs) for cp, vs in sequences if cp in part}
                plan = subset_plan(face, part | {vs for _, vs in selected})
                target = work / f"SoraJP{'-Italic' if italic else ''}-{label}.woff2"
                data = encode(plan.execute())
                target.write_bytes(data)
                verify(target, hb.Font(face), plan, part, selected, label == "common")
                entries["Web/" + target.name] = data
                rules.append(face_rule("Sora JP", italic, target.name, part))
                print(f"Verified {target.name}, {len(part):,} characters, {len(data):,} bytes", flush=True)
            require(seen == codes, f"Missing characters from {path}")
        rules.append(':lang(ja) { font-family: "Sora JP", sans-serif; }\n')
        entries["Web/sora-jp.css"] = "".join(rules).encode()
        write_archive(entries, work, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    package(args.fonts, args.output)
