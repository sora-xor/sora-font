"""Compare the packaged desktop fonts in Core Text and HarfBuzz on macOS."""

import argparse
from math import isfinite
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import uharfbuzz as hb

SAMPLES = """
ပေါ်ရှိ အပေါ်စီး ခေါ်ခြင်း ထည့်ပါ ကြည့်ပါ အရေးပေါ်နံပါတ် ပေါ်၌ အင်္ဂါ ပေါ်နိုင်
သင်္ဂြိုလ် ကြံ ကြယ်ရောင် ပေါ်ဈိ ပေါ်နှုံ မြှုံး ညံ့ ကၨ ကႃ ကႄ ကႜ
မင်္ဂလာပါ မြန်မာစာ ကျောင်း သင်္ကြန် ကမ္ဘာ သင်္ချာ င်္က က္က ကင်း ကြ ကျ ကိ ကု ကေ ကွ
နွေဦး၊ ဝတ္ထု စက္ကန့် အင်္ကျီ မြို့ အင်္ဂလိပ် ပေါ်၆ အင်္ဂါနေ့ ဥက္ကဋ္ဌ ကတ္တီပါ ကြည့်ရှု ပညာရေး သင်္ဘော ကျန်းမာရေး
ရှု ရှူ ရှူး ရွှဲ ရွှံ့ ရွှင် မြှိုက် ငြှိမ်း ဘဲမြှီး
စက္ကန့်၂ အမိန့်ညွှန်ကြားချက် န့်ဍ န့်ရွှံ့ န့်ဉုံ
ဉကု ဉစု ဉပု ဉစုံ ဉမှ ဉမျှ ဉမြန် ဉ, ဉ; ဉ] ဉ) ပေါ်) ပေါ်% ခေါ်”
""".split()


def visible_runs(font, text, row):
    """Match glyphs by identity and position, independent of mark paint order."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = "my"
    hb.shape(font, buf)

    def visible(gid):
        if not 0 < gid < font.face.glyph_count:
            raise ValueError(f"invalid glyph in {text!r}")
        box = font.get_glyph_extents(gid)
        return box and box.width and box.height

    expected = []
    x = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
        if visible(info.codepoint):
            expected.append((info.codepoint, x + pos.x_offset, pos.y_offset))
        x += pos.x_advance

    # Core Text and DirectWrite can retain a blank placeholder after HA,
    # and the upper and lower signs in မြှိုက် can paint in either order.
    observed = []
    for cell in row.split():
        glyph, cx, cy = cell.split(",")
        gid, x, y = int(glyph), float(cx), float(cy)
        if not isfinite(x) or not isfinite(y):
            raise ValueError(f"invalid position in {text!r}")
        if visible(gid):
            observed.append((gid, x, y))
    if not expected or len(expected) != len(observed):
        raise ValueError(f"visible glyph count mismatch in {text!r}")
    indices = sorted(range(len(expected)), key=expected.__getitem__)
    ordered = [None] * len(expected)
    for index, actual in zip(indices, sorted(observed), strict=True):
        if actual[0] != expected[index][0]:
            raise ValueError(f"visible glyph mismatch in {text!r}")
        ordered[index] = actual
    return expected, ordered


def compare(font, text, row):
    expected, observed = visible_runs(font, text, row)
    for (_, x, y), (gid, cx, cy) in zip(expected, observed, strict=True):
        # Allow rounding in either engine at a 1000-point em.
        if max(abs(x - cx), abs(y - cy)) > 2:
            raise ValueError(f"glyph {gid} position mismatch in {text!r}: {(cx, cy)} vs {(x, y)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    folder = parser.parse_args().fonts
    paths = [folder / "variable" / name for name in ("Sora[wght].ttf", "Sora-Italic[wght].ttf")]
    paths.extend(path for pattern in ("ttf/Sora-*.ttf", "otf/Sora-*.otf")
                 for path in sorted(folder.glob(pattern)))
    if len(paths) != 34:
        raise ValueError("Expected the complete Sora Burmese package with 34 desktop faces")
    with TemporaryDirectory() as work:
        probe = Path(work) / "coretext"
        subprocess.run(["swiftc", Path(__file__).with_suffix(".swift"), "-o", probe], check=True)
        result = subprocess.run([probe, *paths], input="\n".join(SAMPLES) + "\n", encoding="utf-8",
                                check=True, stdout=subprocess.PIPE)
    rows = result.stdout.splitlines()
    if len(rows) != len(paths) * len(SAMPLES):
        raise ValueError("Incomplete Core Text output")
    lines = iter(rows)
    for path in paths:
        font = hb.Font(hb.Face(path.read_bytes()))
        for text in SAMPLES:
            try:
                compare(font, text, next(lines))
            except ValueError as error:
                raise ValueError(f"{path} {error}") from error
    print(f"Core Text and HarfBuzz agreed on {len(rows)} runs in {len(paths)} desktop faces.")


if __name__ == "__main__":
    main()
