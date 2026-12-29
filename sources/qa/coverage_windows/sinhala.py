"""Generate narrow Sinhala NFC/NFD probes for the Windows DirectWrite harness."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
from unicodedata import category, normalize

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw


def cases():
    for cp in range(0x0D9A, 0x0DC7):
        consonant = chr(cp)
        if category(consonant) != "Lo":
            continue
        for base in (consonant, consonant + "්‍ර", consonant + "්‍ය", "ර්‍" + consonant):
            for mark in ("ේ", "ෝ"):
                for form in ("NFC", "NFD"):
                    yield normalize(form, base + mark)
    for text in ("◌්", "කා◌්", "බො◌්", "බෙ◌්", "බො\u2009◌්", "බෙ\u2009◌්",
                 "බො\u200B◌්", "බො\u200C◌්", "ස්ත්‍රී"):
        yield text


def prepare(before, after, output, transferring=True):
    output.mkdir(exist_ok=True, parents=True)
    lines, fonts = [], []
    for folder, source in (("before", before), ("after", after)):
        filename = folder + "-Sora-Regular.ttf"
        fonts.append(f"{hashlib.sha256(source.read_bytes()).hexdigest()}  {folder}/Sora-Regular.ttf")
        if transferring:
            shutil.copyfile(source, output / filename)
        for text in cases():
            lines.append(f"{filename}\t0\tස\tsi\t0\t1\t{text}")
    (output / "fonts.sha256").write_text("\n".join(fonts) + "\n", encoding="utf-8")
    (output / "samples.tsv").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    print(f"Prepared {len(lines)} Sinhala samples")


def verify(before, after, output, directory):
    prepare(before, after, output, transferring=False)
    for filename in ("fonts.sha256", "samples.tsv"):
        if (directory / filename).read_bytes() != (output / filename).read_bytes():
            raise ValueError(f"Different input {filename}")
    if "coverage 0" not in (directory / "boot.txt").read_text(encoding="ascii"):
        raise ValueError("Checking the Windows exit code failed")
    samples = list(cases())
    size = len(samples)
    rows = (directory / "run.tsv").read_text(encoding="ascii").splitlines()
    expected = (f"2 faces, {size * 2} shaped runs, {size * 6} checked textures, "
                f"{size * 2} captured proofs")
    if len(rows) != 2 * size or expected not in (directory / "engine.txt").read_text(encoding="ascii"):
        raise ValueError("Incomplete Sinhala coverage")
    positions, masks = [], []
    with (directory / "proof.bin").open("rb") as stream:
        for i, row in enumerate(rows, 1):
            n, _, ascent, descent, *glyphs = row.split("\t")
            line, x, y, width, height = map(int, stream.readline().split())
            if (i != int(n) or i != line or not glyphs or (ascent, descent) != ("1200", "640")
                    or not 0 < width <= 4096 or not 0 < height <= 512):
                raise ValueError(f"Incorrect row {i}")
            positions.append(glyphs)
            image = Image.frombytes("L", (width, height), stream.read(width * height))
            if not image.getbbox():
                raise ValueError(f"Empty image on row {i}")
            masks.append((x, y, image))
        if stream.read(1):
            raise ValueError("Extra Sinhala captures")
    summary = {}
    for name, font, start in (("before", before, 0), ("after", after, size)):
        with TTFont(font, lazy=True) as tt:
            circle = str(tt.getGlyphID(tt.getBestCmap()[0x25CC]))

        def count(i):
            return sum(g.partition(",")[0] == circle for g in positions[i])

        different, circles, controls = [], 0, []
        changed_nfc, different_masks = [], []
        for i in range(start, start + 656, 2):
            if positions[i] != positions[i + 1]:
                different.append(i + 1)
            if masks[i] != masks[i + 1]:
                different_masks.append(i + 1)
            if count(i):
                raise ValueError(f"Unexpected NFC circle on row {i + 1}")
            circles += count(i + 1)
            if start and (positions[i] != positions[i - size] or masks[i] != masks[i - size]):
                changed_nfc.append(i + 1)
                if not (samples[i - size].startswith("ර්‍") and samples[i - size].endswith("ෝ")):
                    raise ValueError(f"Unexpected NFC change on row {i + 1}")
        for i in range(start + 656, start + size):
            text = samples[i - start]
            controls.append({"row": i + 1, "input": text, "dotted_circles": count(i)})
            if text not in {"බො◌්", "බෙ◌්"} and start and positions[i] != positions[i - size]:
                raise ValueError(f"Changed control on row {i + 1}")
        summary[name] = {
            "nfc_nfd_pairs": 328,
            "distinct_nfc_inputs": len(set(samples[:656:2])),
            "same_positioned_glyphs": 328 - len(different),
            "same_rasters": 328 - len(different_masks),
            "different_pairs_starting_at": different,
            "unintended_nfd_dotted_circles": circles,
            "controls": controls,
        }
        if start:
            summary[name]["changed_nfc_rows"] = changed_nfc
            summary[name]["distinct_changed_nfc"] = len({samples[i - 1 - size] for i in changed_nfc})
            if different or different_masks or circles:
                raise ValueError("Inconsistent corrected Sinhala text")
    for filename in ("boot.txt", "engine.txt"):
        shutil.copyfile(directory / filename, output / filename)
    for name in ("proof.bin", "run.tsv"):
        (output / (name + ".gz")).write_bytes(gzip.compress((directory / name).read_bytes(), mtime=0))
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    proof(samples, masks, output)


def proof(samples, masks, output):
    rows = ["කේ", "බෝ", "ක්‍රේ", "ක්‍යෝ", "ර්‍කෝ", "ර්‍යෝ"]
    columns = ("NFC before", "NFD before", "NFC and NFD after")
    page = Image.new("L", (760, 68 + len(rows) * 88), 255)
    draw = ImageDraw.Draw(page)
    draw.text((18, 15), "Sora Regular    /    Sinhala    /    Windows DirectWrite    /    48 ppem",
              fill=36, font_size=16)
    for k, title in enumerate(columns):
        draw.text((244 + k * 174, 45), title, fill=68, font_size=14)
    for j, text in enumerate(rows):
        i = samples.index(text)
        top = 68 + j * 88
        draw.line((18, top, 738, top), fill=190)
        draw.text((18, top + 33), " ".join(f"{ord(c):04X}" for c in text), fill=72, font_size=13)
        for k, index in enumerate((i, i + 1, i + 1 + len(samples))):
            x, y, mask = masks[index]
            left = 238 + k * 174 + x
            baseline = top + 58
            page.paste(0, (left, baseline + y, left + mask.width, baseline + y + mask.height), mask)
    page.save(output / "Sinhala.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("before", "after", "output"):
        parser.add_argument(label, type=Path)
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.verify:
        verify(args.before, args.after, args.output, args.verify)
    else:
        prepare(args.before, args.after, args.output)
