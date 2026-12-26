"""Verify exact Unicode extraction from Sora KR PDFs without normalizing text."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from pypdf import PdfReader
from reportlab.lib.pagesizes import A4

from check_korean import LEADING, TRAILING, VOWELS
from export_korean_pdf import desktop, export
from korean_pdf_proof import proof


SAMPLES = (
    "ᄒᆞᆫ글 ᄒᆞᄂᆞᆯ ᄉᆞᄅᆞᆷ ᄆᆞᆯ",
    "ᄆᆞᆯ〮 ᄆᆞᆯ〯 나랏〮말〯ᄊᆞ미",
    "ᄒᆞᆫ〮ᄆᆞᆯ〯 ᄒᆞ〯ᄒᆞ〮 가〮한〯",
    "ꥵᅨ ᄤᅨ ᄐᆋᇫ ᄽᅡᆶ ᅀᆎᆶ ꥠힰퟋ",
    "ᄒᆞᆫᆫ ᄒᆞᇿ 한 한 Sora ᄒᆞᆫ글",
    "民⺠ 音⾳ 大⼤ 大韓民國 訓民正音",
    "金 金 𠀋 龜 龜\U000e0108 城 城\U000e0105",
)


def sample_text():
    # Every assigned conjoining jamo, including the fillers. Deliberately
    # include more than 100 mappings and enough text to cross a page break.
    blocks = ([c + "ᆞᆫ" for c in LEADING] + ["ᅙ" + c + "ᇫ" for c in VOWELS]
              + ["ᄒᆞ" + c for c in TRAILING])
    return "\n".join([*SAMPLES, *(" ".join(blocks[i:i + 10]) for i in range(0, len(blocks), 10))])


def check_long_lines(font, weight, path):
    # The first blank row would straddle the A4 page boundary. The lines
    # include spaces, adjacent tone-bearing blocks and no break opportunities.
    passage = "\n".join([SAMPLES[0]] * 25 + ["", SAMPLES[0] * 12, "", "", "ᄆᆞᆯ〯" * 50]
                        + [SAMPLES[2]] * 26)
    for source, fit, low, high in ((passage, False, A4[0] + 1, 14400),
                                   (passage, True, A4[0], A4[0]),
                                   ("ᄆᆞᆯ〯" * 1100 + "\nᄒᆞᆫ글", False, 14400, 14400)):
        export(source, path, font, weight, fit_a4=fit)
        reader = PdfReader(path, strict=True)
        if not all(low - 0.001 <= page.mediabox.width <= high + 0.001 for page in reader.pages):
            raise ValueError(f"{font.name}: unexpected page width with fit_a4={fit}")
        copied = "\n".join(page.extract_text().removesuffix("\n") for page in reader.pages)
        if copied != source:
            raise ValueError(f"{font.name}: long lines changed with fit_a4={fit}")
    print(f"Passed {font.name} long lines, blank rows, A4 fitting and page width limit")


def check(fonts):
    source = sample_text()
    with TemporaryDirectory() as folder:
        path = Path(folder) / "sample.pdf"
        for filename, weight in (("SoraKR[wght].ttf", 400), ("SoraKR-Italic[wght].ttf", 625)):
            export(source, path, fonts / filename, weight)
            pdf = PdfReader(path, strict=True)
            copied = "\n".join(page.extract_text().rstrip("\n") for page in pdf.pages)
            if copied != source:
                for expected, actual in zip(source.splitlines(), copied.splitlines()):
                    if expected != actual:
                        raise ValueError(f"{filename}: expected {expected!r}, got {actual!r}")
                raise ValueError(f"{filename}: extracted an incorrect number of lines")
            print(f"Passed {filename} ({len(pdf.pages)} pages, {len(source)} Unicode characters)")
            check_long_lines(fonts / filename, weight, path)
        proof(fonts, path)
        text = PdfReader(path, strict=True).pages[0].extract_text()
        for sample in [SAMPLES[0], SAMPLES[3], "ᄆᆞᆯ〮 ᄆᆞᆯ〯", "나랏〮말〯ᄊᆞ미", "大韓民國", "訓民正音"]:
            if sample not in text:
                raise ValueError(f"Proof lost {sample!r}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=desktop(), help="TTF folder")
    check(parser.parse_args().fonts)
