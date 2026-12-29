"""Build offline A/B images from the release's recorded DirectWrite masks."""

from base64 import b64encode
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from unicodedata import normalize

from PIL import Image


FONTS = {"400": "variable/Sora[wght].ttf", "800": "variable/Sora-Italic[wght].ttf"}
LANGUAGES = ("yo", "ig", "pcm")
BASELINE = 51
HEIGHT = 66


def _manifest(data):
    hashes = {}
    for line in data.decode("utf-8").splitlines():
        digest, name = line.split("  ", 1)
        if name in hashes:
            raise ValueError(f"Repeated checksum entry for {name}")
        hashes[name] = digest
    return hashes


def _checked(root, name, hashes):
    data = (root / name).read_bytes()
    if sha256(data).hexdigest() != hashes[name]:
        raise ValueError(f"Incorrect checksum for {name}")
    return data


def _evidence(windows):
    """Require the two Windows test runs to agree on every input used here."""
    hashes = _manifest((windows / "SHA256SUMS").read_bytes())
    shared = json.loads(_checked(windows, "Architecture.json", hashes))["identical_raw_sha256"]
    files = {}
    for arch in ("ARM64", "x64"):
        for name in ("samples.tsv", "fonts.sha256", "proof.bin.gz", "Latin.json"):
            data = _checked(windows, f"{arch}/{name}", hashes)
            if name.endswith(".gz"):
                data = gzip.decompress(data)
            raw = name.removesuffix(".gz")
            if raw != "Latin.json" and sha256(data).hexdigest() != shared[raw]:
                raise ValueError(f"Incorrect DirectWrite evidence for {arch}/{raw}")
            if files.setdefault(raw, data) != data:
                raise ValueError(f"Windows captures disagree on {raw}")
    return files


def _png(mask, x, y, bounds):
    """Preserve the original pixels and the baseline of the QA accent sheet."""
    left, right = bounds["left"], bounds["right"]
    clip = mask.crop((left - x, 0, right - x, mask.height))
    ink = clip.getbbox()
    if not ink or (ink[1] + y, ink[3] + y - 1) != (bounds["ink_top"], bounds["ink_bottom"]):
        raise ValueError("DirectWrite ink bounds disagree with the Latin proof")
    if ink[1] + y < -BASELINE or ink[3] + y > HEIGHT - BASELINE:
        raise ValueError("Accent exceeds the display area")
    image = Image.new("L", (right - left, HEIGHT), 255)
    top = BASELINE + y
    image.paste(0, (0, top, image.width, top + clip.height), clip)
    output = BytesIO()
    image.save(output, format="PNG")
    return b64encode(output.getvalue()).decode("ascii")


def comparison(kit: Path, windows: Path) -> dict:
    """Return locale → weight → A (NFC) and B (NFD) as plain base64 PNGs.

    Each pair shares a horizontal origin and a baseline. Its width, height and
    baseline are in the captured 48-ppem pixels. The exact source text and the
    kit-relative TTF path and checksum accompany the embedded images.
    """
    evidence = _evidence(windows)
    tested = _manifest(evidence["fonts.sha256"])
    released = _manifest((kit / "SHA256SUMS").read_bytes())
    for font in FONTS.values():
        path = "fonts/" + font
        _checked(kit, path, released)
        if tested[font] != released[path]:
            raise ValueError(f"Windows used a different font for {path}")

    excerpts = json.loads(evidence["Latin.json"])
    result = {lang: {} for lang in LANGUAGES}
    stream = BytesIO(evidence["proof.bin"])
    for number, line in enumerate(evidence["samples.tsv"].decode("utf-8").splitlines(), 1):
        name, weight, _, lang, _, capture, text = line.split("\t")
        if capture != "1":
            continue
        row, x, y, width, height = map(int, stream.readline().split())
        pixels = stream.read(width * height)
        if row != number or len(pixels) != width * height:
            raise ValueError(f"Invalid DirectWrite capture for row {number}")
        if lang not in result:
            continue
        font = FONTS[weight]
        if name != Path(font).name:
            raise ValueError(f"Wrong variable face on row {number}")
        form = "NFC" if text == normalize("NFC", text) else "NFD"
        key = "A" if form == "NFC" else "B"
        measurements = excerpts[lang][weight]
        bounds = measurements[form]
        if bounds["text"] not in text or normalize(form, text) != text:
            raise ValueError(f"Incorrect Latin excerpt on row {number}")
        pair = result[lang].setdefault(weight, {
            "font": "fonts/" + font, "sha256": tested[font],
            "width": bounds["right"] - bounds["left"], "height": HEIGHT, "baseline": BASELINE,
        })
        if key in pair or any(bounds[edge] != measurements["NFC"][edge] for edge in ("left", "right")):
            raise ValueError(f"Duplicate or shifted Latin excerpt on row {number}")
        pair["text" + key] = bounds["text"]
        pair[key] = _png(Image.frombytes("L", (width, height), pixels), x, y, bounds)
    if stream.read(1):
        raise ValueError("Unexpected trailing DirectWrite captures")
    for lang, styles in result.items():
        for weight in FONTS:
            pair = styles.get(weight, {})
            if not {"A", "B"} <= pair.keys() or normalize("NFD", pair["textA"]) != pair["textB"]:
                raise ValueError(f"Incomplete or mismatched pair for {lang} {weight}")
    return result
