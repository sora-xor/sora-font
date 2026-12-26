"""Compare Android glyph order, origins and advances against HarfBuzz."""

import collections
import sys
from hashlib import sha256
from pathlib import Path

import uharfbuzz as hb


def verify(output):
    rows = (output / "native.tsv").read_text().splitlines()
    if not rows or not rows[-1].startswith("END\t"):
        raise ValueError("Incomplete Android report")
    manifest = (output / "payload/manifest.tsv").read_text().splitlines()
    words = (output / "payload/words.tsv").read_text().splitlines()
    mixed = sum(w.split("\t")[1] == "mix" for w in words)
    expected = len(manifest) * (len(words) - mixed)
    counts = [int(v) for v in rows[-1].split("\t")[1:]]
    assert (counts[0], counts[1], counts[3]) == (
        len(manifest),
        expected,
        len(manifest) * mixed,
    ), counts
    print(rows[0])
    print(
        "Configurations, runs, glyphs, mixed paragraphs and directional runs:", *counts
    )
    expected_faces = [
        (key, name, h) for name, key, _, h in (w.split("\t") for w in manifest)
    ]
    received_faces = []
    seen = collections.defaultdict(list)
    fonts = {}
    rasters = []
    for row in rows:
        q = row.split("\t")
        if q[0] == "RASTER":
            _, face, size, joined, separate = q
            # At small sizes, antialiasing can fill the last empty pixel
            # column between two disjoint contours. Require five distinct
            # spans for the ZWNJ control at the largest size.
            if joined != "1" or (size == "64" and separate != "5"):
                raise ValueError(f"Unexpected Arabic joins: {row}")
            rasters.append((face, int(size)))
        if q[0] == "FACE":
            _, key, name, digest = q
            received_faces.append((key, name, digest))
            if name not in fonts:
                data = (output / "payload" / name).read_bytes()
                assert sha256(data).hexdigest() == digest, name
                fonts[name] = hb.Face(data)
            f = hb.Font(fonts[name])
            f.scale = (256000, 256000)
            if key[0] == "v":
                f.set_variations({"wght": int(key[1:-1])})
        if q[0] != "S":
            continue
        _, key, locale, direction, feature, text, advance, *positions = q
        buf = hb.Buffer()
        buf.add_str(text)
        buf.language = locale
        buf.direction = direction
        buf.script = {"ar": "Arab", "ur": "Arab", "en": "Latn", "dv": "Thaa"}[locale]
        hb.shape(
            f,
            buf,
            {"tnum": True}
            if feature == "tnum"
            else {"liga": False}
            if feature == "noliga"
            else {},
        )
        ids = [g.codepoint for g in buf.glyph_infos]
        received = [int(entry.split(",")[0]) for entry in positions]
        if ids != received:
            seen["IDS"].append((text, key, ids, received))
            continue
        errors = []
        x = 0
        for position, pos in zip(positions, buf.glyph_positions):
            _, xx, yy = position.split(",")
            errors += [
                abs(float(xx) - x - pos.x_offset / 256),
                abs(-float(yy) - pos.y_offset / 256),
            ]
            x += pos.x_advance / 256
        delta = max(max(errors), abs(x - float(advance)))
        seen[locale].append((delta, key, text))
    assert received_faces == expected_faces
    assert rasters == [
        (face, size) for face, _, _ in expected_faces for size in (16, 32, 64)
    ]
    print(f"{len(rasters)} joined and non-joining raster pairs")
    assert sum(map(len, seen.values())) == expected, seen.keys()
    if "IDS" in seen:
        raise ValueError(
            f"Glyph order mismatch in {len(seen['IDS'])} runs: {seen['IDS'][:2]}"
        )
    for locale, values in seen.items():
        delta, key, text = max(values)
        print(
            f"{locale} {len(values)} runs, max position or width difference {delta:.4f} px at 1000 px/em"
        )
        if delta > 2:
            raise ValueError(f"Unexpected displacement for {key} {text}: {delta}")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
