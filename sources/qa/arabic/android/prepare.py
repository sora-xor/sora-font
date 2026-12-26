"""Prepare Sora binaries and test strings without generating Android glyph data."""

import sys
from hashlib import sha256
from pathlib import Path
from shutil import copyfile

from fontTools.subset import Subsetter
from fontTools.ttLib import TTFont

folder, p, mode = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3]
out = p / "payload"
out.mkdir(parents=True, exist_ok=True)
manifest = []
weights = [100, 200, 300, 400, 500, 600, 700, 800]
names = [
    "Thin",
    "ExtraLight",
    "Light",
    "Regular",
    "Medium",
    "SemiBold",
    "Bold",
    "ExtraBold",
]
sources = []
for slant, suffix in [("r", ""), ("i", "Italic")]:
    vf = "Sora" + ("-Italic" if suffix else "") + "[wght].ttf"
    sources.append((folder / "variable" / vf, "v", weights + [375, 625], slant))
    if mode == "full":
        for ext, kind in [("ttf", "s"), ("otf", "o")]:
            for w, name in zip(weights, names):
                style = suffix if suffix and name == "Regular" else name + suffix
                sources.append((folder / ext / f"Sora-{style}.{ext}", kind, [w], slant))
cmap = None
hashes = []
for src, kind, locations, slant in sources:
    data = src.read_bytes()
    digest = sha256(data).hexdigest()
    with TTFont(src, lazy=True) as f:
        chars = set(f.getBestCmap())
        if cmap is None:
            cmap = chars
        assert cmap == chars, src
        assert bool(f["post"].italicAngle) == (slant == "i")
        if kind == "v":
            assert f["fvar"].axes[0].axisTag == "wght"
        else:
            assert f["OS/2"].usWeightClass == locations[0]
    filename = kind + str(locations[0] if kind != "v" else 400) + slant + src.suffix
    (out / filename).write_bytes(data)
    hashes.append(f"{digest}\t{filename}\t{src}")
    for weight in locations:
        manifest.append(
            f"{filename}\t{kind}{weight}{slant}\t{weight if kind == 'v' else '-'}\t{digest}"
        )
assert len(sources) == (34 if mode == "full" else 2)
assert len(manifest) == (52 if mode == "full" else 20)
divehi = 0x0780 in cmap
(p / "mode").write_text("dv" if divehi else "ar")
(out / "manifest.tsv").write_text("\n".join(manifest) + "\n")
(p / "sources.tsv").write_text("\n".join(hashes) + "\n")
words = []


def cases(locale, direction, strings, feature="plain"):
    for s in strings:
        assert all(ord(c) in cmap for c in s), (
            s,
            [hex(ord(c)) for c in s if ord(c) not in cmap],
        )
        line = f"{locale}\t{direction}\t{feature}\t{s}"
        if line not in words:
            words.append(line)


cases(
    "ar",
    "rtl",
    [
        "سماء صافية",
        "أَهْلًا وَسَهْلًا",
        "السلام عليكم",
        "السَّلَامُ عَلَيْكُمْ",
        "مَرْحَبًا",
        "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
        "ب",
        "ببب",
        "بـب",
        "ببببب",
        "بِبَبُ",
        "هو",
        "نهر",
        "وجه",
        "ة",
        "ـة",
        "ـحـ",
        "ـعـ",
        "ـلا",
        "ـمـ",
        "لِإِعَادَةِ",
        "ـلِإ",
        "لَأْلَأَ",
        "لِآثَارِ",
        "ـلِآثَارِ",
        "آزَادٌ",
        "آزُ",
        "ـئّ",
        "جَزِيرَةٌ",
        "لأزّ",
        "ـلأزّ",
        "مُدَرِّسَةٌ",
        "الْعَرَبِيَّةُ",
        "يٍ",
        "ـيٍ",
        "أُ",
        "لٌّ",
        "شٌّ",
        "أُّ",
        "إِ",
        "لِإِ",
        "بَ",
        "تُ",
        "بَّ",
        "بِ",
        "بٌّ",
        "شَّ",
        "ريـ",
        "زيـ",
        "ويـ",
        "ؤيـ",
        "آآ",
        "ء آ أ ؤ إ ئ ا ب ة ت ث ج ح خ د ذ ر ز س ش ص ض ط ظ ع غ ف ق ك ل م ن ه و ى ي ٱ",
        "بً بٌ بٍ بَ بُ بِ بّ بْ بٓ بٔ بٕ بٰ",
        "، ؛ ؟ ٪ ٫ ٬ ٭",
    ],
)
cases("ar", "rtl", ["ب" + c + "ب" for c in "ئبتثجحخسشصضطظعغفقكلمنهىيآأؤإاةدذرزوٱء"])
for prefix in ["", "ب"]:
    for mark in ["", "َ"]:
        cases(
            "ar",
            "rtl",
            [prefix + "ل" + mark + c for c in "اأإآ"],
            "noliga" if mark else "plain",
        )
for feat in ["plain", "tnum"]:
    cases("ar", "ltr", ["٠١٢٣٤٥٦٧٨٩"], feat)
cases("en", "ltr", ["Sora", "Clear skies", "Affinity AV To", "123,456.78%"])
cases(
    "ar",
    "mix",
    [
        "سماء صافية · Clear skies",
        "Sora 2026 · سُورَا",
        "سورا ١٢٣٬٤٥٦٫٧٨٪ · Sora 123,456.78%",
    ],
)
if 0x0679 in cmap:
    cases("ur", "rtl", ["نیلا آسمان", "کاغذ کی کشتیاں", "ٹھنڈی ہوا چل رہی ہے۔"])
if divehi:
    cases("dv", "rtl", ["ދިވެހި ބަސް", "ޤޫ ފޭ ޕޫ ތާ ވި", "ދިވެހިރާއްޖެ", "މާލެ"])
    cases(
        "dv",
        "rtl",
        [
            " ".join(chr(b) + chr(m) for b in [*range(0x780, 0x7A6), 0x7B1])
            for m in range(0x7A6, 0x7B1)
        ],
    )
    cases("dv", "mix", ["މާލެ · Malé", "ދިވެހި ބަސް · العربية · Sora"])
(out / "words.tsv").write_text("\n".join(words) + "\n")
with TTFont(folder / "ttf/Sora-Regular.ttf" if mode == "full" else sources[0][0]) as f:
    subset = Subsetter()
    subset.populate(unicodes=range(32, 127))
    subset.subset(f)
    assert max(f.getBestCmap()) < 128
    f.save(out / "control.ttf")
copyfile(p / "probe.jar", out / "probe.jar")
print(
    p.name,
    len(cmap),
    "codepoints,",
    len(sources),
    "files,",
    len(manifest),
    "configurations,",
    len(words),
    "samples per configuration",
)
