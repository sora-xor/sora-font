"""Enlarge the exact Windows mask pixels for Latin NFC and NFD review."""

import argparse
import json
from pathlib import Path
from unicodedata import normalize

from PIL import Image, ImageDraw

from compare import read_results

WORDS = {"yo": ("Yoruba", 8, 12), "ig": ("Igbo", 4, 10), "pcm": ("Nigerian Pidgin", 4, 8)}
SCALE = 3


def word_bounds(text, positions, first, end, space):
    # Use the center of each interword gap, so overhangs stay in the excerpt.
    boundaries = [0]
    x = 0.0
    for item in positions[3:]:
        gid, advance, dx, dy = item.split(",")
        if gid == space:
            boundaries.append(round((x + float(advance) / 2) * 48 / 1000))
        x += float(advance)
    if len(boundaries) != len(text.split(" ")):
        raise ValueError("Unexpected space glyph count")
    boundaries.append(round(x * 48 / 1000) + 10)
    return boundaries[first], boundaries[end]


def draw_proof(directory):
    records, masks, _ = read_results(directory)
    clips = {}
    measurements = {}
    cell_width = 0
    for key, (x, y, width, height, data) in masks.items():
        name, weight, _, language, rtl, save, text = key.split("\t")
        if language not in WORDS:
            continue
        title, first, end = WORDS[language]
        form = "NFC" if text == normalize("NFC", text) else "NFD"
        # The space ID in both variable fonts is stable across these builds.
        start, stop = word_bounds(text, records[key], first, end, "416")
        if start <= x or start >= x + width:
            raise ValueError("Invalid word boundary")
        mask = Image.frombytes("L", (width, height), data)
        clip = mask.crop((start - x, 0, stop - x, height))
        box = clip.getbbox()
        if box is None:
            raise ValueError("Missing excerpt")
        cell_width = max(cell_width, clip.width)
        clips[language, weight, form] = y, clip
        measurements.setdefault(language, {}).setdefault(weight, {})[form] = {
            "text": " ".join(text.split(" ")[first:end]),
            "left": start,
            "right": stop,
            "ink_top": box[1] + y,
            "ink_bottom": box[3] - 1 + y,
        }
    page_width = 164 + 2 * cell_width * SCALE
    line = 66 * SCALE
    header, gap = 126, 64
    page = Image.new("L", (page_width, header + 3 * (gap + 2 * line) + 36), 255)
    draw = ImageDraw.Draw(page)
    draw.text((24, 16), "Sora 2.200    /    Latin accents    /    Windows DirectWrite", fill=18, font_size=28)
    draw.text((24, 60), "48 ppem at 3x magnification. Each pair uses the same baseline and scale.",
              fill=74, font_size=18)
    for j, title in enumerate(("Upright 400", "Italic 800")):
        draw.text((112 + j * (cell_width * SCALE + 20), 96), title, fill=44, font_size=21)
    for i, (lang, (title, _, _)) in enumerate(WORDS.items()):
        top = header + i * (gap + 2 * line)
        draw.line((24, top, page_width - 24, top), fill=174)
        draw.text((24, top + 13), title, fill=25, font_size=24)
        for k, form in enumerate(("NFC", "NFD")):
            baseline = top + gap + (k * 66 + 51) * SCALE
            draw.text((24, baseline - 66), form, fill=70, font_size=19)
            for j, weight in enumerate(("400", "800")):
                y, clip = clips[lang, weight, form]
                left = 112 + j * (cell_width * SCALE + 20)
                y0 = baseline + y * SCALE
                out = clip.resize((clip.width * SCALE, clip.height * SCALE), Image.Resampling.NEAREST)
                page.paste(0, (left, y0, left + out.width, y0 + out.height), out)
    page.save(directory / "Latin.png")
    (directory / "Latin.json").write_text(json.dumps(measurements, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    draw_proof(parser.parse_args().directory)
