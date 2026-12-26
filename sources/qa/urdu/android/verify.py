"""Prepare APK assets and compare native Android positions to HarfBuzz."""

import argparse
from collections import Counter, defaultdict
from math import isfinite
from pathlib import Path
import shutil
import sys
import zlib

import uharfbuzz as hb

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "sources"))
from check_urdu import LETTERS, DIGITS, MARKS

FONTS = ROOT / "output/Sora-Urdu"
# Preserve fractional advances on interpolated instances. Rounding each
# glyph to an integer at 1,000 px can shift the end of a long run.
SCALE = 256
WEIGHTS = (100, 200, 300, 375, 400, 500, 600, 625, 700, 800)
WORDS = (
    "نیلا آسمان", "ٹھنڈی ہوا چل رہی ہے۔", "آپ کیسے ہیں؟", "ٹھیک", "پتنگیں", "پڑھیے",
    "گھڑی", "چائے", "ڈاکٹر", "بچّے", "آئیے", "آئینہ", "آتشیں", "بالآخر", "گھر",
    "لا", "لآ", "بلا", "لاہور", "پپ", "پ\u200cپ", "مسلسل", "مُسَلْسَل", "ۂ", "ۓ", "ة",
    "پٍ", "رِشتہ", "خُشکی", "اللّٰہِ", "قُرآنِ", "الرَّحْمٰنِ", "فُّببب", "زاویہ",
    "۔،؍؛؟٫٬", DIGITS, LETTERS, " ".join("ب" + c for c in MARKS)
)
PAIRS = {
    "plain": "وجہ\nقیمت",
    "vowels": "خُشکی\nرِشتہ",
    "stack": "اللّٰہِ\nقُرآنِ",
    "stress": "فُّببب\nپٍ",
}
WORDS_ALONE = (
    "اُردُو", "اَلسَّلام", "اِسلام", "ٹھیلے،", "گُھٹْنے", "خُشکی", "اللّٰہِ", "فُّببب", "پٍ",
    "آئیے", "ڈاکٹر", "مُسَلْسَل", "قُرآنِ", "ء", "باِّ", "۸", "۲۰۲۶؍۰۴",
)
MODES = ("default", "noPad")


def shaping_cases():
    for word in WORDS:
        yield "ur-PK", "default", word
    yield "ur-PK", "tnum", DIGITS
    for lang in ("ar", "en"):
        yield lang, "default", "مسلسل"


def layout_cases(name, weight, variable_only=False):
    """Compare every face at 100 px and scan ink on representative faces."""
    detailed = (variable_only or name.startswith("@") or weight in (100, 400, 800)
                or name in ("Sora-Regular.ttf", "Sora-BoldItalic.otf"))
    for group, text in PAIRS.items():
        yield group, text, 100, detailed
    if detailed:
        for size in (16, 24, 40, 100):
            for word in WORDS_ALONE:
                yield word, word, size, False
            if size < 100:
                for group, text in PAIRS.items():
                    yield group, text, size, False


def settings(fonts, variable_only=False):
    """Map each requested Android face to the exact reference binary."""
    if variable_only:
        for name in ("Sora[wght].ttf", "Sora-Italic[wght].ttf"):
            for w in WEIGHTS:
                yield (name, w), fonts / "variable" / name
    elif (fonts / "res/font").is_dir():
        folder = fonts / "res/font"
        for path in sorted(folder.glob("*.ttf")):
            yield ("@" + path.stem, 0), path
        # Android Typeface.NORMAL, BOLD, ITALIC and BOLD_ITALIC.
        for code, style in enumerate(("regular", "bold", "italic", "bold_italic")):
            yield ("@sora_urdu", code), folder / f"sora_urdu_{style}.ttf"
    else:
        for fmt in ("variable", "ttf", "otf"):
            for path in sorted((fonts / fmt).glob("*")):
                if path.suffix in (".ttf", ".otf"):
                    for w in (WEIGHTS if fmt == "variable" else [0]):
                        yield (path.name, w), path


def prepare(dest, fonts, before, variable_only=False):
    if not variable_only and (fonts / "res/font").is_dir():
        shutil.copytree(fonts / "res", dest.parent / "res")
    if before:
        (dest / "before").mkdir(exist_ok=True)
        for name in ("Sora[wght].ttf", "Sora-Italic[wght].ttf"):
            shutil.copyfile(before / name, dest / "before" / name)
    with (dest / "cases.tsv").open("w", encoding="utf-8") as out:
        for (name, w), path in settings(fonts, variable_only):
            if not name.startswith("@") and not (dest / name).exists():
                shutil.copyfile(path, dest / name)
            print("font", name, w, zlib.crc32(path.read_bytes()), sep="\t", file=out)
            for group, text, size, scan in layout_cases(name, w, variable_only):
                print("layout", group, text.replace("\n", "\\n"), size,
                      "scan" if scan else "compare", sep="\t", file=out)
            for sample in shaping_cases():
                print(*sample, sep="\t", file=out)


def verify(report, fonts, views_only=False, variable_only=False):
    lines = report.read_text(encoding="utf-8").splitlines()
    if not lines or lines[-1] != "END":
        raise ValueError("Incomplete Android instrumentation report")
    platform, _, api = lines[0].split("\t")
    if platform != "Android" or int(api) < 26:
        raise ValueError(f"Unexpected Android version {lines[0]}")
    glyph_positions = int(api) >= 31
    # At 1,000 px Android 8–10 return integral glyph advances. Let HarfBuzz
    # round each glyph at that scale before adding the run, including GPOS.
    # Android 11 and later retain fractional advances between glyphs.
    scale = 1 if int(api) <= 29 else SCALE
    print(lines[0])
    references = dict(settings(fonts, variable_only))
    faces = set()
    samples = list(shaping_cases())
    expected_runs = iter(())
    glyphs = runs = 0
    errors = []
    max_error = 0
    clips = defaultdict(list)
    scanned = set()
    views = {}
    losses = []
    for line in lines[1:-1]:
        kind, *cells = line.split("\t")
        if kind == "font":
            if next(expected_runs, None) is not None:
                raise ValueError(f"Missing Android shaping samples for {face}")
            name, w, crc, *_ = cells
            face = (name, int(w))
            expected_runs = iter(()) if views_only else iter(samples)
            if face in faces or face not in references:
                raise ValueError(f"Unexpected or duplicate Android face {face}")
            data = references[face].read_bytes()
            if int(crc) != zlib.crc32(data):
                raise ValueError(f"Android font does not match {name} on disk")
            faces.add(face)
            font = hb.Font(hb.Face(data))
            font.scale = (1000 * scale, 1000 * scale)
            if face[1] and not name.startswith("@"):
                font.set_variations({"wght": face[1]})
            continue
        if kind == "fallback":
            errors.append((face, line))
            continue
        if kind == "view":
            group, size, mode, matching = cells
            key = face, group, int(size), mode
            if key in views:
                raise ValueError(f"Duplicate view {key}")
            views[key] = matching == "true"
            if not views[key]:
                errors.append((face, "TextView pixels", group, int(size), mode))
            continue
        if kind == "loss":
            losses.append((face, *cells))
            continue
        if kind == "clip":
            group, size, mode, *metrics = cells
            key = face, group, int(size), mode
            if key in scanned:
                raise ValueError(f"Duplicate Android layout scan {key}")
            scanned.add(key)
            step, top, bottom, left, right = map(int, metrics)
            clips[group, int(size), mode].append((step, top, bottom, left, right))
            if min(top, bottom, left, right) < 0:
                errors.append((face, "StaticLayout", group, mode, top, bottom, left, right))
            continue
        if kind != ("shape" if glyph_positions else "advance"):
            raise ValueError(f"Unknown record {kind}")
        lang, feature, text, width, *positions = cells
        # A duplicate run can otherwise mask an untested word or language.
        if next(expected_runs, None) != (lang, feature, text):
            raise ValueError(f"Unexpected Android shaping sample for {face}: {line}")
        buf = hb.Buffer()
        buf.add_str(text)
        buf.direction, buf.language, buf.script = "rtl", lang, "Arab"
        hb.shape(font, buf, {"tnum": feature == "tnum"})
        runs += 1
        if not glyph_positions:
            expected_width = sum(p.x_advance for p in buf.glyph_positions) / scale
            delta = abs(float(width) - expected_width)
            max_error = max(max_error, delta)
            if not isfinite(delta) or delta > 2:
                errors.append((face, "advance", lang, text, float(width), expected_width))
            continue
        actual = [tuple(map(float, token.split(","))) for token in positions]
        if not isfinite(float(width)) or any(not isfinite(v) for glyph in actual for v in glyph):
            raise ValueError(f"Non-finite Android glyph position for {face}: {line}")
        glyphs += len(actual)
        if [g[0] for g in actual] != [g.codepoint for g in buf.glyph_infos]:
            errors.append((face, "glyph IDs", lang, text, [int(g[0]) for g in actual],
                           [g.codepoint for g in buf.glyph_infos]))
            continue
        advance = 0
        delta = 0
        for (_, x, y), p in zip(actual, buf.glyph_positions):
            delta = max(delta, abs(x - advance - p.x_offset / scale), abs(y + p.y_offset / scale))
            advance += p.x_advance / scale
        delta = max(delta, abs(float(width) - advance))
        max_error = max(max_error, delta)
        if delta > 2:
            errors.append((face, "position", lang, text, delta))
    if not views_only and glyph_positions:
        print(f"{len(faces)} face settings, {runs} runs, {glyphs} glyphs, {max_error:g} max position difference at 1000 px")
    elif not views_only:
        print(f"{len(faces)} face settings, {runs} runs, {max_error:g} max advance difference at 1000 px")
    print(f"{sum(views.values())}/{len(views)} TextView pixel comparisons passed across {len(faces)} settings")
    for size in sorted({key[2] for key in views}):
        for mode in MODES:
            result = [ok for key, ok in views.items() if key[2:] == (size, mode)]
            print(f"{size:3} px {mode:8} {sum(result)}/{len(result)}")
    if clips:
        print("StaticLayout           steps (px)       min. margins (T B L R)   clips")
    for (group, size, mode), rows in sorted(clips.items()):
        steps = sorted(set(row[0] for row in rows))
        edges = tuple(min(col) for col in list(zip(*rows))[1:])
        print(f"{size} {group:8} {mode:8} {str(steps):16} {str(edges):22} "
              f"{sum(min(r[1:]) < 0 for r in rows)}/{len(rows)}")
    expected_count = 20 if variable_only or (fonts / "res/font").is_dir() else 52
    if (faces != references.keys() or len(faces) != expected_count
            or (not views_only and runs != len(faces) * len(samples))):
        raise ValueError("Unexpected number of Android samples")
    expected = {(face, group, size, mode) for face in faces for group, _, size, _ in layout_cases(*face, variable_only)
                for mode in MODES}
    if views.keys() != expected:
        raise ValueError("Missing Android TextView comparisons")
    scans = {(face, group, size, mode) for face in faces for group, _, size, scan in layout_cases(*face, variable_only)
             for mode in MODES if scan}
    if not views_only and scanned != scans:
        raise ValueError("Missing Android layout comparisons")
    if errors:
        print(Counter(item[1].split("\t")[0] for item in errors))
        for case in losses[:15]:
            print("Uncropped margins", *case)
        for case in errors[:15]:
            print(case)
        raise ValueError(f"{len(errors)} Android rendering discrepancies")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=FONTS, help="Release directory to check")
    parser.add_argument("--variable-only", action="store_true", help="Test just the variable pair at every size")
    parser.add_argument("--before", type=Path, help="Previous variable font directory for a comparison image")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--prepare", type=Path)
    action.add_argument("--report", type=Path)
    action.add_argument("--views", type=Path, help="Verify an instrumentation run with -e viewsOnly true")
    args = parser.parse_args()
    if args.prepare:
        prepare(args.prepare, args.fonts, args.before, args.variable_only)
    else:
        verify(args.report or args.views, args.fonts, views_only=bool(args.views), variable_only=args.variable_only)
