"""Stage the exact desktop files and UTF-8 test cases for DirectWrite."""

import sys
from hashlib import sha256
from pathlib import Path
from shutil import copyfile

from fontTools.ttLib import TTFont

root = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=False)
(out / "images").mkdir()
texts = {
    0: [
        "لِإِعَادَةِ",
        "لِآثَارِ",
        "جَزِيرَةٌ",
        "لَأْلَأَ",
        "آزَادٌ",
        "ـئّ",
        "بٌّ",
        "بُ",
        "بَ",
        "بِ",
        "بِبَبُ",
        "يٍ",
        "السَّلَامُ عَلَيْكُمْ",
        "بّ",
        "بَّ",
        "بِّ",
        "تُ",
        "لا",
        "لَا",
        "لأ",
        "لَأ",
        "لإ",
        "لَإ",
        "لآ",
        "لَآ",
        "بلا",
        "بلَا",
        "بلأ",
        "بلَأ",
        "بلإ",
        "بلَإ",
        "بلآ",
        "بلَآ",
        "ـلِإ",
        "ـلِآثَارِ",
        "آزُ",
        "لأزّ",
        "ـلأزّ",
        "مُدَرِّسَةٌ",
        "الْعَرَبِيَّةُ",
        "ريـ",
        "زيـ",
        "ويـ",
        "ؤيـ",
        "آآ",
        "ـحـ",
        "ـح",
        "هـ",
        "ـعـ",
        "ـلا",
        "ـمـ",
        "ة",
        "ـة",
        "ـيٍ",
        "أُ",
        "لٌّ",
        "شٌّ",
        "أُّ",
        "إِ",
        "لِإِ",
        "بـب",
        "مَرْحَبًا بِالْعَالَمِ",
        "نَصٌّ عَرَبِيٌّ",
        "اللّٰه",
        "اللَّهُ",
        "بءب",
        "ببب",
        "التصميم",
        "سماء صافية",
        "سورة",
        "العربية",
    ],
    2: [
        "AV",
        "To",
        "WA",
        "file",
        "office",
        "Sora",
        "Hello World",
        "Café",
        "m̃",
        "į́",
        "ĳ́",
        "0123456789",
    ],
    3: ["٠١٢٣٤٥٦٧٨٩"],
}
texts[0] += ["ب" + c + "ب" for c in "ئبتثجحخسشصضطظعغفقكلمنهىيآأؤإاةدذرزوٱ" if c != "ب"]
main = root / "variable" / "Sora[wght].ttf"
cmap = TTFont(main).getBestCmap()
if 0x780 in cmap:
    texts[1] = ["ދިވެހި ބަސް", "ޤޫ ފޭ ޕޫ ތާ ވި", "ޛޮ", "ޘޯ", "ޣޮ", "ތި", "ޏީ", "ޤޮ", "ން", "ދިވެހި"]
images = [
    "لِإِعَادَةِ",
    "لِآثَارِ",
    "جَزِيرَةٌ",
    "لَأْلَأَ",
    "آزَادٌ",
    "ـئّ",
    "السَّلَامُ عَلَيْكُمْ",
    "الْعَرَبِيَّةُ",
    "ޛޮ",
    "ދިވެހި ބަސް",
    "AV",
    "office",
    "ببب",
]
faces = []
for path in (main, main.with_name("Sora-Italic[wght].ttf")):
    for weight in [100, 200, 300, 375, 400, 500, 600, 625, 700, 800]:
        faces.append((path, weight))
if "--variable-only" not in sys.argv:
    for ext in ["otf", "ttf"]:
        paths = sorted((root / ext).glob("Sora-*." + ext))
        assert len(paths) == 16, (ext, len(paths))
        faces.extend((path, 0) for path in paths)
for path in sorted({path for path, _ in faces}):
    dest = out / path.relative_to(root)
    dest.parent.mkdir(exist_ok=True)
    copyfile(path, dest)
with (out / "runs.tsv").open("w", encoding="utf-8", newline="\n") as f:
    for path, weight in faces:
        for script, strings in texts.items():
            for text in strings:
                flag = "P" if text in images and weight in [100, 400, 800] else "-"
                print(
                    str(path.relative_to(root)).replace("/", "\\"),
                    weight,
                    str(script) + flag,
                    text,
                    sep="\t",
                    file=f,
                )
with (out / "sums.txt").open("w", encoding="utf-8", newline="\n") as f:
    for p in sorted(out.rglob("*")):
        if p.name not in ["sums.txt", "root"] and p.is_file():
            print(
                sha256(p.read_bytes()).hexdigest(),
                p.relative_to(out).as_posix(),
                sep="  ",
                file=f,
            )
print(
    "Prepared",
    out.name,
    "codepoints",
    len(cmap),
    "locations",
    len(faces),
    "runs",
    len((out / "runs.tsv").read_text(encoding="utf-8").splitlines()),
    flush=True,
)
