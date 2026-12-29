"""Compare verified DirectWrite runs before and after the normalization repair."""

import argparse
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path
from unicodedata import normalize

from PIL import Image, ImageDraw


def read_results(path):
    summary = json.loads((path / "summary.json").read_text(encoding="utf-8"))

    def expand(name):
        raw = gzip.decompress((path / (name + ".gz")).read_bytes())
        if hashlib.sha256(raw).hexdigest() != summary["sha256"][name]:
            raise ValueError(f"Check {name} in {path}")
        return raw

    cases = (path / "samples.tsv").read_text(encoding="utf-8").splitlines()
    records = expand("run.tsv").decode("ascii").splitlines()
    masks = BytesIO(expand("proof.bin"))
    results, images = {}, {}
    for i, (sample, record) in enumerate(zip(cases, records, strict=True), 1):
        name, axis, script, lang, rtl, capture, text = sample.split("\t")
        number, *positions = record.split("\t")
        if i != int(number):
            raise ValueError(f"Line mismatch at {i}")
        if sample in results and results[sample] != positions:
            raise ValueError(f"Inconsistent repeated sample {i}")
        results[sample] = positions
        if capture == "1":
            row, left, top, width, height = map(int, masks.readline().split())
            if row != i:
                raise ValueError(f"Mask mismatch at {i}")
            pixels = masks.read(width * height)
            images[sample] = (left, top, width, height, pixels)
    if masks.read(1):
        raise ValueError("Excess mask data")
    return results, images, cases


def proof(before, after, output):
    lines = []
    for language, title in (("fa", "Persian"), ("ug", "Uyghur"), ("si", "Sinhala")):
        keys = [case for case in before if case.split("\t")[1:4:2] == ["400", language]]
        pairs = [(a, b) for a, b in zip(keys, keys[1:]) if a != b and normalize("NFD", a) == b]
        if len(pairs) != 1:
            raise ValueError(f"Expected one 400 pair for {language}")
        nfc, nfd = pairs[0]
        if after[nfc] != after[nfd]:
            raise ValueError(f"Inconsistent 400 proof for {language}")
        lines += [(title, "NFC", after[nfc]), (title, "NFD before", before[nfd]),
                  (title, "NFD after", after[nfd])]
    above = max(-m[1] for _, _, m in lines)
    below = max(m[1] + m[3] for _, _, m in lines)
    step = above + below + 18
    left = 145
    end = left + max(m[2] for _, _, m in lines)
    page = Image.new("L", (end + 24, 56 + step * len(lines)), 255)
    draw = ImageDraw.Draw(page)
    draw.text((18, 13), "Sora 2.200    /    DirectWrite    /    Upright 400    /    48 ppem",
              fill=36, font_size=16)
    for i, (lang, label, (x, y, w, h, pixels)) in enumerate(lines):
        baseline = 47 + step * i + above
        if i % 3 == 0:
            draw.line((18, baseline - above - 10, end, baseline - above - 10), fill=190)
        draw.text((18, baseline - 28), lang, fill=16, font_size=16)
        draw.text((18, baseline - 7), label, fill=80, font_size=14)
        origin = end + x if x < -100 else left + x
        page.paste(0, (origin, baseline + y, origin + w, baseline + y + h),
                   Image.frombytes("L", (w, h), pixels))
    page.save(output)


def compare(before, after, output):
    output.mkdir(parents=True, exist_ok=True)
    initial, old_masks, cases = read_results(before)
    final, new_masks, _ = read_results(after)
    changed, masks, other, nfc = {}, {}, [], 0
    for count, left, right in ((changed, initial, final), (masks, old_masks, new_masks)):
        for line, result in left.items():
            locale, text = line.split("\t")[3::3]
            if left is initial and text == normalize("NFC", text):
                nfc += 1
            if result != right[line]:
                if text == normalize("NFC", text) or locale not in {"si", "fa", "ug"}:
                    other.append(line)
                count[locale] = count.get(locale, 0) + 1
    if other:
        raise ValueError(f"Unexpected change in {len(other)} rows including {other[0]}")
    proof(old_masks, new_masks, output / "Normalization.png")
    report = {
        "shared_rows": len(cases),
        "distinct_shared_rows": len(initial),
        "unchanged_distinct_nfc_rows": nfc,
        "changed_nfd_positions": changed,
        "shared_rasters": len(old_masks),
        "changed_nfd_rasters": masks,
        "other_changes": len(other),
    }
    (output / "comparison.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("before", "after", "output"):
        parser.add_argument(argument, type=Path)
    params = parser.parse_args()
    compare(params.before, params.after, params.output)
