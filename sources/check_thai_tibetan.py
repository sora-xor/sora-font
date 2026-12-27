"""Check Thai stacked tones and Tibetan punctuation on the multilingual family."""

from check_thai import check_text
from check_tibetan import check_clearance, shape as shape_tibetan


THAI = (
    "ใช้สิทธิ์ปั๊มบัตร", "สิทธิ์ปั๊ม", "มีสิทธิ์ปั๊มบัตรจอดรถฟรี",
    "ชี้ปั๊บ", "ชี้ปั๊ม", "(จิ๊)",
)
TIBETAN = ("དུ/རུ", "༼ཚྭ༽")


def check_thai_tibetan(font):
    """Test complete shaped clusters at the currently selected weight."""
    outlines = {}
    for text in THAI:
        check_text(font, text, outlines)

    for text in TIBETAN:
        run = shape_tibetan(font, text)
        if len(run) != 3 or any(width <= 0 for _, width, _, _ in run):
            raise ValueError(f"Expected two Tibetan stacks and a slash or one bracketed stack in {text!r}")
        # Check both sides of the slash and both Tibetan brackets.
        check_clearance(font, text, run[:2])
        check_clearance(font, text, run)


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    from check import ROOT, files, load_font
    from metadata import WEIGHTS

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    count = 0
    for rel, _, weight in files(args.variable_only):
        font = load_font(args.fonts / rel)
        for w in (weight,) if weight else WEIGHTS:
            if not weight:
                font.set_variations({"wght": w})
            try:
                check_thai_tibetan(font)
            except ValueError as error:
                raise ValueError(f"{rel} at {w}: {error}") from error
            count += 1
    print(f"Thai and Tibetan spacing passed in {count} font instances.")
