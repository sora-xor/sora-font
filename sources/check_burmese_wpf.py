"""Validate WPF's measured glyph advances, line spacing and captured pixels."""

import argparse
from pathlib import Path, PureWindowsPath

from PIL import Image, ImageOps
import uharfbuzz as hb

from check_burmese import shape
from metadata import WEIGHTS, static_name, variable_name

NYA = frozenset("ဉ ဉကု ဉစု ဉပု ဉစုံ ဉမှ ဉမျှ ဉမြန်".split())
PUNCT = frozenset("ခေါ်” ပေါ်’ ပေါ်% ပေါ်! ပေါ်) ဉ, ဉ]".split())
DIGITS = ("၀၁၂၃၄၅၆၇၈၉", "0123456789")


def check_image(path):
    with Image.open(path) as image:
        ink = ImageOps.invert(image.convert("L"))
    box = ink.getbbox()
    if not box or min(box[:2]) < 1 or box[2] >= ink.width or box[3] >= ink.height:
        raise ValueError(f"{path} is blank or ink reaches the edge")
    rows = ink.getprojection()[1]
    starts = [i for i, row in enumerate(rows) if row and not rows[i - 1]]
    ends = [i for i, row in enumerate(rows) if not row and rows[i - 1]]
    if len(starts) != 8 or len(ends) != 8:
        raise ValueError(f"{path} expected eight separate rows of ink")
    # The first two lines contain the same word at the default line spacing.
    first, second = (ink.crop((0, starts[i], ink.width, ends[i])) for i in range(2))
    if first.size != second.size or first.tobytes() != second.tobytes():
        raise ValueError(f"{path} repeated lines have different pixels")
    return min(a - b for a, b in zip(starts[1:], ends[:-1]))


def check(fonts, proof, family, *, require_digits=False):
    prefix = family.replace(" ", "-")
    lines = (proof / (prefix + ".log")).read_text(encoding="utf-8-sig").splitlines()
    if not lines or lines[-1] != f"{family}: 34/34 faces passed, 0 failed, 1122 samples passed.":
        raise ValueError(f"Incomplete WPF run for {family}")
    # Archived proofs predate the explicit comparison of the two digit sets.
    check_digits = lines[0].endswith(" | DIGITS")
    if require_digits and not check_digits:
        raise ValueError(f"Missing WPF digit comparisons for {family}")
    # The main variable folder also contains independent regional families.
    expected = {Path("variable") / (variable_name(italic) + ".ttf") for italic in (False, True)}
    expected.update(Path(fmt) / (static_name(weight, italic) + "." + fmt)
                    for fmt in ("ttf", "otf") for italic in (False, True) for weight in WEIGHTS)
    gaps, errors, images = [], [], set()
    current = None
    for line in lines[1:-1]:
        kind, source, *data = line.split("\t")
        rel = Path(*PureWindowsPath(source).parts[-2:])
        if rel not in expected or current not in (None, rel):
            raise ValueError(f"Unexpected font in WPF log: {source}")
        if current is None:
            current = rel
            font = hb.Font(hb.Face((fonts / rel).read_bytes()))
            pending = set(NYA | PUNCT)
            digits_pending = check_digits
        if kind == "DIGITS":
            ids = [[font.get_nominal_glyph(ord(char)) for char in digits] for digits in DIGITS]
            if (not digits_pending or [list(map(int, row.split(","))) for row in data] != ids
                    or not all(ids[0] + ids[1]) or len(set(ids[0] + ids[1])) != 20):
                raise ValueError(f"Unexpected WPF digits in {rel}")
            digits_pending = False
            continue
        if kind == "PASS":
            samples, step, png = data
            image = proof / PureWindowsPath(png).name
            style = rel.stem.removeprefix("Sora-")
            if rel.parent.name == "variable":
                style = "Italic" if "Italic" in rel.stem else "Regular"
            if image.name != f"{prefix}-{rel.parent.name}-{style}.png":
                raise ValueError(f"Unexpected WPF image for {rel}: {image.name}")
            metrics = font.get_font_extents("ltr")
            line_step = (metrics.ascender - metrics.descender + metrics.line_gap) / font.face.upem
            if (pending or digits_pending or samples != "33 samples" or image in images
                    or float(step.split()[2].replace(",", ".")) != line_step):
                raise ValueError(f"Incomplete proof or line spacing mismatch for {rel}")
            images.add(image)
            gaps.append(check_image(image))
            expected.remove(rel)
            current = None
            continue
        text = data[0]
        fields = dict(field.split("=", 1) for field in data[1:])
        if (text not in pending or kind != ("NYA" if text in NYA else "PUNCT")
                or int(fields["upem"]) != font.face.upem):
            raise ValueError(f"Unexpected measurement in {rel}: {text!r}")
        pending.remove(text)
        run = shape(font, text)
        if kind == "NYA" and (int(fields["gid"]) != run[0][0]
                              or float(fields["advance"]) != run[0][1]):
            raise ValueError(f"Wrong initial NYA glyph or advance in {rel}: {text!r}")
        delta = abs(float(fields["width"]) - sum(glyph[1] for glyph in run))
        if not delta <= 2:
            raise ValueError(f"Unexpected WPF width for {text!r} in {rel}: {delta} units off")
        errors.append(delta)
    if expected:
        raise ValueError(f"Missing WPF proofs for {expected}")
    print(f"{family} passed {len(images)} WPF images and {len(errors)} width checks. "
          f"Minimum gap {min(gaps)} px, largest width difference {max(errors):.3f} units.")
    if check_digits:
        print(f"Verified both digit sets in {len(images)} faces against the font maps.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--proof", type=Path, required=True)
    parser.add_argument("--family", choices=["Sora", "Sora Burmese"], required=True)
    parser.add_argument("--require-digits", action="store_true",
                        help="Reject older logs that omit the two digit sets.")
    args = parser.parse_args()
    check(args.fonts, args.proof, args.family, require_digits=args.require_digits)
