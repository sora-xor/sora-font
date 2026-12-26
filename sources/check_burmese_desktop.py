"""Compare Win32 EDIT logs with the manifest and the actual control captures."""

import argparse
from pathlib import Path, PureWindowsPath
import re

from PIL import Image, ImageOps


ROW = re.compile(
    r"row=(\d+) gdi_advance=(\d+) gdi_ink=(\d+) edit_ink=(\d+) "
    r"width_delta=(-?\d+) box=(\d+),(\d+)\.\.(\d+),(\d+)"
)


def check_capture(path, block):
    layout = re.search(r"EDIT first_y=(\d+) line_step=(\d+) pixels_per_em=(\d+)", block)
    capture = re.search(r"capture (.+) (\d+)x(\d+)", block)
    summary = re.search(r"repeated_line_pixel_delta=0 minimum_blank_rows=(\d+)", block)
    if not layout or not capture or not summary or PureWindowsPath(capture[1]).name != path.name:
        raise ValueError(f"Missing or inconsistent capture data for {path}")
    top, step, pixels = map(int, layout.groups())
    rows = ROW.findall(block)
    with Image.open(path) as image:
        gray = image.convert("L")
    if (len(rows) != 10 or not step or not pixels or top + 10 * step > gray.height
            or gray.size != (int(capture[2]), int(capture[3]))):
        raise ValueError(f"Unexpected image or line dimensions in {path}")

    # Match the green-channel threshold used by desktop.cpp on the saved BMP.
    ink = ImageOps.invert(gray).point(lambda x: 255 if x > 35 else 0)
    box = ink.getbbox()
    if (not box or box[0] < 1 or box[2] >= gray.width
            or box[1] < top or box[3] > top + 10 * step):
        raise ValueError(f"Missing or clipped ink in {path}")
    gaps, differences = [], []
    previous_bottom = None
    for j, row in enumerate(rows):
        i, advance, reference, count, delta, left, y, right, bottom = map(int, row)
        start = top + j * step
        tile = ink.crop((0, start, ink.width, start + step))
        if (i != j + 1 or min(advance, reference, count) <= 0 or abs(delta) > 2
                or tile.getbbox() != (left, y, right + 1, bottom + 1)
                or tile.histogram()[255] != count):
            raise ValueError(f"Row {j + 1} differs from the expected ink in {path}")
        if previous_bottom is not None:
            gaps.append(step - previous_bottom + y - 1)
        differences.append(abs(delta))
        previous_bottom = bottom
    if min(gaps) < 1 or min(gaps) != int(summary[1]):
        raise ValueError(f"Incorrect line clearance in {path}")
    first = gray.crop((0, top, gray.width, top + step))
    second = gray.crop((0, top + step, gray.width, top + 2 * step))
    if first.tobytes() != second.tobytes():
        raise ValueError(f"Repeated lines have different pixels in {path}")
    return min(gaps), max(differences)


def check(manifest, log, proof):
    paths = [PureWindowsPath(line) for line in manifest.read_text(encoding="utf-8-sig").splitlines()
             if line and not line.startswith("#")]
    text = log.read_text(encoding="utf-8-sig")
    blocks = text.split("case=")[1:]
    if (not paths or len(set(paths)) != len(paths) or len(blocks) != len(paths)
            or "FAIL" in text or not text.rstrip().endswith(f"Desktop EDIT cases={len(paths)} failures=0")):
        raise ValueError(f"Incomplete or failed desktop run in {log}")
    results = {}
    for index, (font, block) in enumerate(zip(paths, blocks), 1):
        number, filename = block.splitlines()[0].split(" file=", 1)
        if (int(number) != index or PureWindowsPath(filename) != font
                or "EDIT 10 lines font_handle=match text=match" not in block
                or "byte-identical" not in block or "PASS" not in block.splitlines()):
            raise ValueError(f"Unverified font or text for case {index} in {log}")
        results[font] = check_capture(proof / f"DESK{index:04d}.BMP", block)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("--proof", type=Path, required=True)
    args = parser.parse_args()
    results = check(args.manifest, args.log, args.proof)
    gaps, deltas = zip(*results.values())
    print(f"{len(results)} EDIT captures passed. Minimum gap {min(gaps)} px, "
          f"maximum ink width difference {max(deltas)} px.")
