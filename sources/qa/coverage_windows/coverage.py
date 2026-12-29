"""Reproduce Windows DirectWrite coverage checks for Sora 2.200 and later."""

import argparse
import gzip
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import re
import shutil
import sys
from unicodedata import normalize

from fontTools import unicodedata
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

SOURCES = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SOURCES / "qa" / "windows"))
from spacing_directwrite import DESKTOP, examples

AXIS = (100, 150, 200, 300, 350, 400, 437, 500, 575, 600, 625, 700, 800)
COUNTS = {"2.200": 5750, "2.201": 5756, "2.202": 5756}
# Retain the literal earlier lines for byte-exact replay of the 2.200 captures.
EARLIER = {
    "yo": "Èdè Yorùbá Ẹ káàárọ̀ Ọjọ́ Ilé ẹ̀kọ́ Ṣṣ É̩ è̩ Ó̩ ò̩",
    "ig": "Asụsụ Igbo Ụlọ akwụkwọ Ị́ ị̀ Ọ́ ọ̀ Ụ́ ụ̀ Ṅṅ Ḿḿ Ǹǹ",
}
SYMBOLS = "‐‑←↑→↓↔↗○●✓✗∞≈≠√∑∫ ₦₨₫₱₵₼₭ ⁰¹²³⁴⁵⁶⁷⁸⁹ ₀₁₂₃₄₅₆₇₈₉ ⅓⅔⅛⅜⅝⅞"


def language_samples(version="2.200"):
    source = (SOURCES / "check_coverage_macos.swift").read_text(encoding="utf-8")
    pairs = re.findall(r'^    \("([^"]+)", "([^"]+)"\),$', source, flags=re.M)
    if len(pairs) != 24:
        raise ValueError("Expected the 24-language Core Text sample set")
    for language, text in pairs:
        if version == "2.200":
            text = EARLIER.get(language, text)
        script, = {unicodedata.script(c) for c in text} - {"Zyyy", "Zinh"}
        for value in dict.fromkeys(normalize(form, text) for form in ("NFC", "NFD")):
            yield script, language, value


def supplemental_samples():
    # Each canonical Arabic pair appears alone and in three contextual positions.
    for letter in "آأؤإئۀۂۓ":
        text = f"{letter} {letter}س س{letter} س{letter}س"
        for form in ("NFC", "NFD"):
            yield "Arab", "ar", normalize(form, text)
    for form in ("NFC", "NFD"):
        yield "Sinh", "si", normalize(form, "බේ බො බෝ බෞ කේ කෝ ක්‍රේ ක්‍රෝ ක්‍යේ ක්‍යෝ ර්‍යෝ ර්‍කෝ ර්‍ගේ")
    yield "Sinh", "si", "◌් කා◌් බො\u2009◌් බෙ\u2009◌්"


def samples(canonical=False, version="2.200"):
    base = list(examples())
    new = list(language_samples(version))
    return base[:23] + new + [
        ("Latn", "en", SYMBOLS), ("Grek", "el", "ʹ ʹ π Π ά ά Ά Ά"),
        ("Latn", "en", "A₂ |AB×DUN₃@g|"), ("Arab", "fa", "خانۀ من خانۀ من"),
    ] + base[23:] + (list(supplemental_samples()) if canonical else [])


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stream_data(src, name):
    """Accept either raw guest files or the compressed published evidence."""
    raw = src / name
    if raw.exists():
        return raw.read_bytes()
    data = gzip.decompress((src / (name + ".gz")).read_bytes())
    recorded = json.loads((src / "summary.json").read_text(encoding="utf-8"))
    if hashlib.sha256(data).hexdigest() != recorded["sha256"][name]:
        raise ValueError(f"Changed {name} for the tested run")
    return data


def prepare(fonts, stage, folder, copy_inputs=False, canonical=False):
    folder.mkdir(exist_ok=True, parents=True)
    with TTFont(fonts / DESKTOP[0][0], lazy=True) as first:
        version = first["name"].getDebugName(5).removeprefix("Version ")
    if version not in COUNTS:
        raise ValueError(f"Unrecognized Sora version {version}")
    rows = samples(canonical, version)
    extra = []
    if version != "2.200":
        from optional import controls
        extra = list(controls())
    scripts = {tag for tag, _, _ in rows}
    if len(scripts) != 29:
        raise ValueError(f"Unexpected script count {len(scripts)}")
    representatives = {}
    for tag, _, text in rows:
        for c in text:
            if unicodedata.script(c) == tag:
                representatives.setdefault(tag, c)
    manifest, lines = [], []
    if copy_inputs:
        shutil.copyfile(Path(__file__).with_name("run.cmd"), folder / "run.cmd")
    for rel, italic, weight in DESKTOP:
        path = fonts / rel
        if copy_inputs:
            shutil.copyfile(path, folder / path.name)
        manifest.append(f"{digest(path)}  {rel.as_posix()}")
        with TTFont(path, lazy=True) as font:
            cmap = font.getBestCmap()
            if (set(font["meta"].data["slng"].split(", ")) != scripts
                    or len(cmap) != COUNTS[version] or font["name"].getDebugName(5) != f"Version {version}"
                    or ("fvar" in font) != (weight is None)):
                raise ValueError(f"Unexpected {version} face {path}")
            if not weight:
                original = stage / rel
                if copy_inputs:
                    shutil.copyfile(original, folder / ("old-" + original.name))
                manifest.append(f"{digest(original)}  stage/{rel.as_posix()}")
                with TTFont(original, lazy=True) as old:
                    if font.getGlyphOrder()[:len(old.getGlyphOrder())] != old.getGlyphOrder():
                        raise ValueError(f"Changed glyph order in {path}")
        for axis in AXIS if not weight else (0,):
            for idx, (tag, language, text) in enumerate(rows):
                letter = representatives[tag]
                rtl = int(tag in ("Arab", "Hebr", "Thaa"))
                proof = int(not weight and axis == (800 if italic else 400) and idx < 23 + 35 + 4)
                line = (path.name, axis, letter, language, rtl, proof, text)
                lines.append("\t".join(map(str, line)))
            for tag, language, text, feature, capture in extra:
                proof = int(capture and not weight and axis == (800 if italic else 400))
                line = [path.name, axis, representatives[tag], language, 0, proof, text]
                if feature:
                    line.append(feature)
                lines.append("\t".join(map(str, line)))
    (folder / "fonts.sha256").write_text("\n".join(manifest) + "\n", encoding="utf-8")
    (folder / "samples.tsv").write_bytes(("\n".join(lines) + "\n").encode())
    print(f"Prepared {len(lines)} runs and {len(scripts)} script tags from {len(DESKTOP)} files")
    return version


def canonical_results(fonts, cases, records, strict):
    """Compare adjacent canonical equivalents using the actual DirectWrite run."""
    identifiers = {}
    for rel, _, _ in DESKTOP:
        with TTFont(fonts / rel, lazy=True) as tt:
            identifiers[rel.name] = str(tt.getGlyphID(tt.getBestCmap()[0x25CC]))
    report = {"unintended_dotted_circles": 0, "pairs": 0, "by_locale": {}}
    previous = None
    for i, (case, record) in enumerate(zip(cases, records, strict=True), 1):
        name, weight, _, locale, _, _, text, *features = case.split("\t")
        glyphs = record.split("\t")[4:]
        circles = sum(g.partition(",")[0] == identifiers[name] for g in glyphs)
        if circles != text.count("\u25cc"):
            report["unintended_dotted_circles"] += 1
            if strict:
                raise ValueError(f"Dotted circle mismatch at row {i}")
        key = name, weight, locale, features, normalize("NFC", text)
        width = sum(float(g.split(",")[1]) for g in glyphs)
        if previous and previous[0] == key and previous[1] != text:
            same = previous[2] == glyphs
            same_width = previous[3] == width
            counts = report["by_locale"].setdefault(locale, {
                "pairs": 0, "identical_glyphs_and_positions": 0, "identical_widths": 0})
            counts["pairs"] += 1
            counts["identical_glyphs_and_positions"] += int(same)
            counts["identical_widths"] += int(same_width)
            report["pairs"] += 1
            if strict and (not same_width or (locale in {"ar", "fa", "ug", "si"} and not same)):
                raise ValueError(f"Canonical shaping mismatch on {locale} rows {i-1} and {i}")
        previous = key, text, glyphs, width
    return report


def verify(fonts, stage, src, output, canonical=False):
    """Validate the logs generated in a private Windows guest and retain a portable record."""
    if output.resolve() == src.resolve():
        raise ValueError("Supply a separate directory for the replay")
    output.mkdir(parents=True, exist_ok=True)
    version = prepare(fonts, stage, output, canonical=canonical)
    sample_bytes = (output / "samples.tsv").read_bytes()
    for name in ("samples.tsv", "fonts.sha256"):
        if (src / name).read_bytes() != (output / name).read_bytes():
            raise ValueError(f"Changed {name} for the tested run")
    cases = sample_bytes.decode().splitlines()
    boot = (src / "boot.txt").read_text(encoding="ascii")
    if not all(f"{key} 0" in boot for key in ("coverage", "regular", "italic")):
        raise ValueError(f"Windows test command failed in {src}: {boot}")
    streams = {name: stream_data(src, name) for name in ("run.tsv", "proof.bin")}
    records = streams["run.tsv"].decode("ascii").splitlines()
    engine = (src / "engine.txt").read_text(encoding="ascii")
    for path in ("boot.txt", "engine.txt", "regular.tsv", "italic.tsv"):
        (output / path).write_bytes((src / path).read_bytes())
    changes, advances = 0, 0
    for name in ("regular", "italic"):
        rel = next(p for p, italic, w in DESKTOP if w is None and italic == (name == "italic"))
        with TTFont(stage / rel, lazy=True) as tt:
            expected = tt["maxp"].numGlyphs
        rows = (src / f"{name}.tsv").read_text(encoding="ascii").splitlines()
        for weight, line in zip(range(100, 801, 25), rows, strict=True):
            axis, count, changed = map(int, line.split("\t"))
            if axis != weight or count != expected or changed:
                raise ValueError(f"{rel} advance discrepancy at {weight}: {line}")
            changes += changed
            advances += count
    faces, groups, myanmar = set(), {}, {}
    settings, total, pixels, captures = {}, 0, 0, 0
    with BytesIO(streams["proof.bin"]) as proof:
        for n, (case, record) in enumerate(zip(cases, records, strict=True), 1):
            path, axis, script, lang, rtl, save, text, *feature = case.split("\t")
            faces.add((path, axis))
            no, tag, ascent, descent, *glyphs = record.split("\t")
            if int(no) != n or int(tag) < 0 or (ascent, descent) != ("1200", "640") or not glyphs:
                raise ValueError(f"Invalid DirectWrite record on line {n}")
            width = 0
            for glyph in glyphs:
                gid, advance, dx, dy = glyph.split(",")
                if int(gid) <= 0 or not all(map(math.isfinite, map(float, (advance, dx, dy)))):
                    raise ValueError(f"Missing glyph or invalid position on line {n}")
                total += 1
                width += float(advance)
            if width <= 0:
                raise ValueError(f"No advance for line {n}")
            if axis != "0":
                settings.setdefault(path, {}).setdefault(axis, []).append(tuple(glyphs))
            if save == "1":
                line, left, top, w, h = map(int, proof.readline().split())
                if n != line or not 0 < w <= 4096 or not 0 < h <= 512:
                    raise ValueError(f"Wrong alpha header on line {n}")
                img = Image.frombytes("L", (w, h), proof.read(w * h))
                if img.getextrema()[1] < 20:
                    raise ValueError(f"Empty proof on line {n}")
                captures += 1
                pixels += w * h
                groups.setdefault((path, axis), []).append((feature[0] if feature else lang or "und", top, img))
                if version != "2.200" and lang == "my" and not feature:
                    myanmar[axis, text] = (left, top, img, width)
        if proof.read(1):
            raise ValueError("Extra data in raster stream")
    for path, instances in settings.items():
        if len({tuple(value) for value in instances.values()}) != len(AXIS):
            raise ValueError(f"Variable weights are not distinct in {path}")
    summary = (f"{len(faces)} faces, {len(records)} shaped runs, {3 * len(records)} checked textures, "
               f"{captures} captured proofs")
    if summary not in engine or "\\system32\\dwrite.dll" not in engine.lower():
        raise ValueError(f"Unexpected DirectWrite engine log: {engine}")
    normalization = canonical_results(fonts, cases, records, canonical)
    if normalization["pairs"] != (20 if canonical else 11) * len(faces):
        raise ValueError("Unexpected number of NFC/NFD comparisons")
    for (filename, axis), items in groups.items():
        width = max(img.width for _, _, img in items) + 128
        above = max(-top for _, top, _ in items)
        below = max(top + img.height for _, top, img in items)
        step = above + below + 14
        page = Image.new("L", (width, len(items) * step + 32), 255)
        draw = ImageDraw.Draw(page)
        for i, (lang, top, img) in enumerate(items):
            base = 16 + i * step + above
            draw.text((12, base - 14), lang, fill=96)
            page.paste(0, (100, base + top, 100 + img.width, base + top + img.height), img)
        page.save(output / f"{'Italic' if 'Italic' in filename else 'Upright'}-{axis}.png")
    for name, data in streams.items():
        (output / (name + ".gz")).write_bytes(gzip.compress(data, mtime=0))
    report = {
        "files": len(DESKTOP),
        "faces": len(faces),
        "coverage_languages": sorted({locale for _, locale, _ in language_samples(version)}),
        "scripts": sorted({s for s, _, _ in samples(version=version)}),
        "variable_weights": AXIS,
        "runs": len(records),
        "glyphs": total,
        "checked_textures": 3 * len(records),
        "captures": captures,
        "capture_pixels": pixels,
        "advances": advances,
        "changed_advances": changes,
        "normalization": normalization,
        "windows": [line.strip() for line in boot.splitlines() if line.strip()],
        "sha256": {**{name: hashlib.sha256(data).hexdigest() for name, data in streams.items()},
                   "engine.txt": digest(src / "engine.txt")},
    }
    if version != "2.200":
        from optional import check_controls, proof_endings, proof_page
        report["optional"] = check_controls(fonts, DESKTOP, cases, records, len(faces), output)
        proof_page(groups, output, version)
        proof_endings(myanmar, output)
    (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(summary, f"and {advances} unchanged advances.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verify", type=Path, help="Windows output directory")
    parser.add_argument("--canonical", action="store_true",
                        help="Add canonical controls and require the corrected shaping behavior")
    args = parser.parse_args()
    if args.verify:
        verify(args.fonts, args.stage, args.verify, args.output, canonical=args.canonical)
    else:
        prepare(args.fonts, args.stage, args.output, copy_inputs=True, canonical=args.canonical)


if __name__ == "__main__":
    main()
