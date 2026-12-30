"""Package the Mongolian edition and its self-contained specimen."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import OverlapMode, instantiateVariableFont

from check import check_font, files, load_font, require
from check_mongolian import CJK, CYRILLIC, MONGOLIAN, check_dagalga, check_mongolian, check_reading
from metadata import add_stat, finish, static_name, style, variable_name
from mongolian_reading import reading_proof
from package import archive
from package_manchu import check_pair
from specimen import bundle

ROOT = Path(__file__).resolve().parent.parent
TEXT_CUTS = (("Sora Small Text", 11.5, "small-text"), ("Sora Micro", 8, "micro"),
             ("Sora Mini", 5.5, "mini"), ("Sora Tiny", 3.5, "tiny"))
README = """# Sora · Монгол хэл

Open Sora-Mongolian.html in a browser to try the fonts offline. The first
sample is traditional Mongolian. Go back one sample for Cyrillic. Click
the text to edit it, or choose a character in the glyph browser.

Open Sora-Mongolian-Reading.html for side-by-side vertical and Cyrillic
paragraphs. Choose a weight and size, compare the upright and italic
versions, or print both on one sheet.

For desktop use, install the two variable TTF files. They share the Sora
family name with other editions. Use one edition at a time. Both the
upright and italic fonts support weights from 100 to 800.

For 3–13 px text, enable automatic optical sizing. On the web, use
`font-optical-sizing: auto`. To reproduce a specific size, set the
`opsz` axis to the pixel size, for example `font-variation-settings: "opsz" 6`
for 6 px labels. The standard drawing starts at 14. Below 3 the axis
stays at its strongest setting.

For apps without optical sizing, the static package includes Sora Tiny
for 3–4 px, Sora Mini for 5–6 px, Sora Micro for 7–9 px and Sora Small
Text for 10–13 px.
All four offer Thin and ExtraBold in upright and italic. At 3–4 px,
dots and counters can still merge. Use short labels, check the target
display and increase the size for text that needs to be read reliably.

For websites, use the two WOFF2 files with font-weight set to 100 800.
Use lang="mn" for horizontal Cyrillic. For traditional writing use
lang="mn-Mong" with the following CSS.

```css
:lang(mn-Mong) {
  font-family: Sora, sans-serif;
  writing-mode: vertical-lr;
  text-orientation: sideways;
  letter-spacing: normal;
}
```

Keep each word together so the letters can join. The tabular figures
option (tnum) aligns Latin and Mongolian numbers and the tugrik sign ₮.

The font includes 、。〈〉《》「」『』！（），：；？［］ and the ideographic space.
It also supports ∙ and the vertical parentheses ︵ and ︶ in existing text.
The second vertical sample shows the double angle brackets in use.

Sora is by Jonathan Barnbrook and Julián Moncada. Traditional forms and
OpenType rules were adapted from Noto Sans Mongolian by the Monotype
Design Team. See OFL.txt for the copyright notices and license.
"""
STATIC_README = """# Sora · Монгол хэл

Install the weights and styles you want from `ttf/`. These files share
the Sora family name with the variable fonts. Use one format at a time.

For short labels, choose a family based on the display size.

- At 3–4 px, use Sora Tiny from `tiny/` (optical size 3.5).
- At 5–6 px, use Sora Mini from `mini/` (optical size 5.5).
- At 7–9 px, use Sora Micro from `micro/` (optical size 8).
- At 10–13 px, use Sora Small Text from `small-text/` (optical size 11.5).

All four include Thin and ExtraBold in upright and italic. They can be
installed alongside Sora. Check small labels on the target display. Below
5 px, some details can merge. Increase the size for reliable reading.

Cyrillic Mongolian uses horizontal text. For traditional Mongolian, choose
vertical columns running from left to right, set the text language to
Mongolian and keep tracking at zero so the letters join.

The font includes 、。〈〉《》「」『』！（），：；？［］ and the ideographic space.
It also supports ∙ and the vertical parentheses ︵ and ︶ in existing text.

The traditional script adapts Noto Sans Mongolian 3.103. The original
Latin family was designed by Jonathan Barnbrook and Julián Moncada.
See OFL.txt for the license and credits.
"""


def fixed_text_faces(path, italic, repertoire, family, size, directory):
    """Pin both axes and check the packaged files without re-hinting them."""
    from build import clean_static_contours
    from extensions.mongolian import prune
    from extensions.mongolian_text import pin_dotless_spacing

    variable = load_font(path)
    with TTFont(path, recalcTimestamp=False) as source, TemporaryDirectory() as temp:
        entries = {}
        for weight in (100, 800):
            location = {"wght": weight, "opsz": size}
            face = instantiateVariableFont(source, location, overlap=OverlapMode.REMOVE)
            clean_static_contours(face)
            prune(face)
            pin_dotless_spacing(face)
            finish(face, weight, italic, family_name=family, mongolian_text=True)
            add_stat(face, italic, weight)
            stem = static_name(weight, italic, family)
            target = Path(temp) / (stem + ".ttf")
            face.save(target)

            with TTFont(target, lazy=True) as saved:
                name = saved["name"].getDebugName
                require((name(16), name(17), name(6)) == (family, style(weight, italic), stem)
                        and name(1) == family + " " + style(weight, False) and name(2) == style(400, italic),
                        f"Incorrect family or style in {stem}")
                os2 = saved["OS/2"]
                require(os2.usWeightClass == weight and bool(os2.fsSelection & 1) == italic
                        and saved["head"].macStyle == 2 * italic,
                        f"Incorrect weight or slant in {stem}")
                require({"fvar", "gvar", "avar", "HVAR", "MVAR"}.isdisjoint(saved.keys()),
                        f"Unresolved variation in {stem}")
                stat = saved["STAT"].table
                require([axis.AxisTag for axis in stat.DesignAxisRecord.Axis] == ["wght", "ital"]
                        and [v.Value for v in stat.AxisValueArray.AxisValue] == [weight, int(italic)],
                        f"Incorrect static axes in {stem}")
                require(set(saved.getBestCmap()) == repertoire, f"Different character coverage in {stem}")
                # The variable font uses HVAR while the static instancer
                # derives widths from phantom points. Pruning renumbers
                # glyphs, so match by name when comparing the two paths.
                variable.set_variations(location)
                for glyph, (advance, _) in saved["hmtx"].metrics.items():
                    gid = variable.get_glyph_from_name(glyph)
                    require(gid is not None and variable.get_glyph_h_advance(gid) == advance,
                            f"Incorrect advance for {glyph} in {stem}")
            font = load_font(target)
            check_mongolian(font)
            check_dagalga(font)
            check_reading(font)
            entries[f"{directory}/{target.name}"] = target.read_bytes()
        return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--static", action="store_true", help="also package 16 standard TTFs and the Tiny, Mini, Micro and Small Text faces")
    parser.add_argument("--publish", action="store_true",
                        help="also refresh output/Sora-Mongolian and the Mongolian specimen webfonts")
    args = parser.parse_args()
    license_file = ROOT / "OFL.txt"
    common = {"OFL.txt": license_file, "AUTHORS.txt": ROOT / "AUTHORS.txt"}
    entries = {**common, "README.md": README.encode(),
               "Sora-Mongolian.png": ROOT / "docs/sora-mongolian.png"}
    static = {}
    required = MONGOLIAN | CJK | set(map(ord, CYRILLIC + CYRILLIC.lower() + "₮∙"))
    # Validate the complete set before writing either archive. The two
    # editions share the same Mongolian and Manchu glyphs and layout.
    with TTFont(args.fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as font:
        repertoire = set(font.getBestCmap())
    require(required <= repertoire, "Missing Mongolian characters")
    for rel, italic, weight in files(variable_only=not args.static):
        if weight is not None and rel.suffix != ".ttf":
            continue
        path = args.fonts / rel
        check_font(path, italic, weight, repertoire)
        if weight is None:
            entries["fonts/" + rel.as_posix()] = path
        else:
            static[rel.as_posix()] = path
    for italic in (False, True):
        stem = variable_name(italic)
        desktop = args.fonts / "variable" / (stem + ".ttf")
        with TTFont(desktop, lazy=True) as font:
            require([axis.axisTag for axis in font["fvar"].axes] == ["wght", "opsz"],
                    f"Missing optical sizes in {desktop}. Rebuild with --mongolian.")
        check_pair(desktop, args.fonts / "woff2" / (stem + ".woff2"))

    if args.static:
        with ProcessPoolExecutor(max_workers=4) as pool:
            jobs = [pool.submit(fixed_text_faces,
                                args.fonts / "variable" / (variable_name(italic) + ".ttf"),
                                italic, repertoire, *cut)
                    for italic in (False, True) for cut in TEXT_CUTS]
            for job in jobs:
                static.update(job.result())

    html, _, _ = bundle(args.fonts, license_file, mongolian=True)
    args.output.mkdir(parents=True, exist_ok=True)
    specimen = args.output / "Sora-Mongolian.html"
    specimen.write_text(html, encoding="utf-8")
    entries[specimen.name] = specimen
    reading = args.output / "Sora-Mongolian-Reading.html"
    reading.write_text(reading_proof(args.fonts, license_file), encoding="utf-8")
    entries[reading.name] = reading
    variable_zip = args.output / "Sora-Mongolian.zip"
    archive(variable_zip, entries)
    products = [variable_zip, specimen, reading]
    if args.static:
        static_zip = args.output / "Sora-Mongolian-Static.zip"
        archive(static_zip, {**static, **common, "README.md": STATIC_README.encode()})
        products.append(static_zip)
        entries.update(static)
    (args.output / "Sora-Mongolian-SHA256SUMS").write_text("".join(
        f"{sha256(path.read_bytes()).hexdigest()}  {path.name}\n" for path in products
    ), encoding="ascii")
    if args.publish:
        for name, source in entries.items():
            path = ROOT / "output/Sora-Mongolian" / name.removeprefix("fonts/")
            path.parent.mkdir(parents=True, exist_ok=True)
            data = source if isinstance(source, bytes) else source.read_bytes()
            path.write_bytes(data)
            if name.startswith("fonts/woff2/"):
                # Keep the optical webfonts independent of the Manchu package.
                webfont = ROOT / "docs/fonts" / path.name.replace("Sora", "SoraMongolian", 1)
                if not webfont.exists() or webfont.read_bytes() != data:
                    webfont.parent.mkdir(parents=True, exist_ok=True)
                    webfont.write_bytes(data)


if __name__ == "__main__":
    main()
