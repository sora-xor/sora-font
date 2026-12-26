"""Validate and package the compact Sora Urdu family, web CSS and offline tester."""

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from check import check_font, files, require
from check_urdu import REQUIRED
from metadata import URDU_VERSION, VENDOR_ID, WEIGHTS, static_name, style, variable_name
from package import archive
from specimen import bundle

ROOT = Path(__file__).resolve().parent.parent
STEM = "Sora-Urdu"
FAMILY = "Sora Urdu"
LICENSE = ROOT / "documentation/googlefonts/OFL.txt"

README = f"""Sora Urdu {URDU_VERSION}    اردو

Open Sora-Urdu.html offline to try the fonts. This edition includes Latin,
Cyrillic, Arabic and Urdu. The family appears as Sora Urdu in font menus
and can coexist with the main Sora family.

Desktop
Install the two TTF files in variable/ for adjustable weights from 100 to
800. In apps without variable font support, choose individual styles from
ttf/ or otf/. Install only one of these three formats at a time. If upgrading
an older compact build listed as Sora, remove that old compact build first.

Typing
Use a right-to-left paragraph and natural letter spacing. The compact edition
defaults to descending Urdu joins. Tag Arabic text as Arabic for level joins.
The full Sora family uses the descending joins when the language is Urdu.
Use an app with OpenType Arabic shaping and cursive positioning.
The default line height allows for high vowels and deep marks. In web or
print layouts with room for overhangs, try 1.65 em baseline spacing for
ordinary text and 2 em for vocalized text. Use 2.5 em for dense stacks.
Enable tabular figures (tnum) to align Urdu and English numbers.

Web
Keep Sora-Urdu.css next to the woff2/ folder. Include the stylesheet and
use the class below. Add the vocalized class for lines with many marks.

<link rel="stylesheet" href="Sora-Urdu.css">
<p class="sora-urdu" lang="ur" dir="rtl">ٹھنڈی ہوا چل رہی ہے۔</p>
<p class="sora-urdu vocalized" lang="ur" dir="rtl">اُردُو کی کِتاب</p>

Android
Use the same variable TTFs on Android 8.0, 8.1 and later. Copy the files
you need from variable/ into app/src/main/assets/. For example, in Kotlin
on API 26 or later, set a TextView's weight between 100 and 800 with

textView.typeface = Typeface.Builder(textView.context.assets, "Sora[wght].ttf")
    .setFontVariationSettings("'wght' 625").build()

For italic, use Sora-Italic[wght].ttf. Replace older copies with {URDU_VERSION}.
No extra package, layout helper or added padding is needed. Use the default
line height and wrap_content for height. A shorter fixed height can crop
text. Include OFL.txt when distributing the fonts.

Licensed under the SIL Open Font License 1.1. See OFL.txt and AUTHORS.txt.
SHA256SUMS lists the checksums of the files in this archive.
"""


def stylesheet():
    faces = []
    for italic in (False, True):
        name = quote(variable_name(italic) + ".woff2")
        faces.append(f'''@font-face {{
  font-family: "Sora Urdu";
  src: url("woff2/{name}") format("woff2");
  font-weight: 100 800;
  font-style: {"italic" if italic else "normal"};
  font-display: swap;
}}''')
    return ("\n\n".join(faces) + '''

.sora-urdu {
  font-family: "Sora Urdu", sans-serif;
  font-synthesis: none;
  letter-spacing: normal;
  line-height: 1.65;
}

.sora-urdu.vocalized {
  line-height: 2;
}
''').encode()


def checked_fonts(folder):
    entries = {}
    with TTFont(folder / "variable" / (variable_name(False) + ".ttf")) as reference:
        cmap = set(reference.getBestCmap())
    require(set(map(ord, REQUIRED)) <= cmap, "incomplete Urdu coverage")
    for rel, italic, weight in files():
        path = folder / rel
        check_font(path, italic, weight, cmap)
        with TTFont(path, lazy=True) as font:
            name = font["name"].getDebugName
            ps = static_name(weight or 400, italic, FAMILY)
            full = FAMILY + " " + style(weight or 400, italic)
            require((name(16) or name(1)) == FAMILY and name(6) == ps and name(4) == full
                    and name(3) == f"{URDU_VERSION};{VENDOR_ID};{ps}", f"{rel} is not the --urdu edition")
            if weight is None:
                require(name(25) == "SoraUrdu" + ("Italic" if italic else ""), f"{rel} prefix")
                for instance in font["fvar"].instances:
                    w = int(instance.coordinates["wght"])
                    require(name(instance.postscriptNameID) == static_name(w, italic, FAMILY),
                            f"{rel} incorrect PostScript instance {w}")
            if "CFF " in font:
                cff = font["CFF "].cff
                top = cff.topDictIndex[0]
                require((cff.fontNames[0], top.FamilyName, top.FullName) == (ps, FAMILY, full),
                        f"{rel} incorrect CFF names")
            if rel.suffix == ".woff2":
                desktop = folder / ("variable" if weight is None else "ttf") / rel.with_suffix(".ttf").name
                with TTFont(desktop, lazy=True) as ttf:
                    # WOFF2 transforms glyf and loca. Compare the untransformed
                    # layout data directly to catch a stale webfont in any style.
                    for tag in ("cmap", "name", "OS/2", "hmtx", "GSUB", "GPOS", "GDEF", "STAT", "fvar", "gvar"):
                        if tag in ttf or tag in font:
                            require(tag in ttf and tag in font and ttf.getTableData(tag) == font.getTableData(tag),
                                    f"{rel} differs from {desktop.name} in {tag}")
        entries[rel.as_posix()] = path.read_bytes()
    return entries


def checksums(entries):
    return "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(entries.items())).encode()


def android_bundle(entries):
    """Use precomputed outlines and positioning for every Android weight."""
    android = {name: entries[name] for name in ("OFL.txt", "AUTHORS.txt")}
    xml = ['<?xml version="1.0" encoding="utf-8"?>',
           '<font-family xmlns:android="http://schemas.android.com/apk/res/android">']
    for weight in WEIGHTS:
        for italic in (False, True):
            filename = static_name(weight, italic) + ".ttf"
            resource = "sora_urdu_" + style(weight, italic).lower().replace(" ", "_")
            slant = "italic" if italic else "normal"
            android[f"res/font/{resource}.ttf"] = entries["ttf/" + filename]
            xml.append(f'    <font android:font="@font/{resource}" android:fontStyle="{slant}" '
                       f'android:fontWeight="{weight}" />')
    android["res/font/sora_urdu.xml"] = ("\n".join(xml) + "\n</font-family>\n").encode()
    android["README.txt"] = f"""Sora Urdu {URDU_VERSION} for Android    اردو

This optional XML family is for apps that use static weights. For adjustable
weights on Android 8.0 and later, use the standard Sora Urdu variable fonts.

Copy res/font into the app's src/main/res directory. Use the family
in a standard TextView on Android 8.0 and later.

<TextView
    android:layout_width="match_parent"
    android:layout_height="wrap_content"
    android:fontFamily="@font/sora_urdu"
    android:textSize="24sp"
    android:text="اُردُو کی کِتاب" />

Set android:textStyle to bold, italic or bold|italic as needed.
For a specific weight on any supported version, select the file directly,
for example @font/sora_urdu_thin or @font/sora_urdu_semibold_italic.
To ship just one weight, copy only its TTF and reference it directly.

These static fonts include the Urdu line metrics, joins and vowel positions
for each weight. No layout helper, extra padding or variation settings
are needed. A fixed-height view can still crop text at larger font sizes.
Keep OFL.txt with the fonts when distributing your app.
""".encode()
    android["SHA256SUMS"] = checksums(android)
    return android


def offline_tester(fonts, preview_dir=None):
    html, _, assets = bundle(fonts, LICENSE, urdu=True)
    if preview_dir:
        preview_dir.mkdir(exist_ok=True, parents=True)
        for name, data in assets.items():
            if name.startswith("docs/fonts/SoraUrduPreview"):
                (preview_dir / Path(name).name).write_bytes(data)
    license_uri = "data:text/plain;charset=utf-8," + quote(LICENSE.read_text(encoding="utf-8"))
    html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                        f'download="OFL.txt" href="{license_uri}"')
    html = html.replace("All formats <span>GitHub", "Full Sora family <span>GitHub")
    html = html.replace(">Sora Variable <span>", ">Sora Urdu Variable <span>")
    html = html.replace(">Sora Italic Variable <span>", ">Sora Urdu Italic Variable <span>")
    require('data-sample="ur"' in html and 'download="OFL.txt"' in html, "incomplete offline tester")
    return html.encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True, help="complete --urdu build")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--preview-dir", type=Path, help="write editor-only WOFF2 copies for the shared website")
    args = parser.parse_args()
    entries = checked_fonts(args.fonts)
    entries.update({
        "AUTHORS.txt": (ROOT / "AUTHORS.txt").read_bytes(),
        "OFL.txt": LICENSE.read_bytes(),
        "README.txt": README.encode(),
        STEM + ".png": (ROOT / "docs/sora-urdu.png").read_bytes(),
        STEM + "-Before-After.png": (ROOT / "docs/sora-urdu-before-after.png").read_bytes(),
        STEM + "-Reading.png": (ROOT / "docs/sora-urdu-reading.png").read_bytes(),
        STEM + ".html": offline_tester(args.fonts, args.preview_dir),
        STEM + ".css": stylesheet(),
    })
    entries["SHA256SUMS"] = checksums(entries)
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output) as stage:
        path = Path(stage) / (STEM + ".zip")
        archive(path, entries)
        with ZipFile(path) as z:
            require(sorted(z.namelist()) == sorted(entries), "unexpected archive contents")
            for name, data in entries.items():
                require(z.read(name) == data, f"archive mismatch in {name}")
        mobile = Path(stage) / (STEM + "-Android.zip")
        resources = android_bundle(entries)
        archive(mobile, resources)
        with ZipFile(mobile) as z:
            require(z.namelist() == sorted(resources) and all(z.read(k) == v for k, v in resources.items()),
                    "Android font package mismatch")
        downloads = {path.name: path.read_bytes(), STEM + ".html": entries[STEM + ".html"],
                     mobile.name: mobile.read_bytes()}
        downloads[STEM + "-SHA256SUMS"] = checksums(downloads)
        for name, data in downloads.items():
            item = Path(stage) / name
            if item not in (path, mobile):
                item.write_bytes(data)
            item.replace(args.output / name)
    print(f"Verified {len(entries)} entries in {args.output / path.name}")


if __name__ == "__main__":
    main()
