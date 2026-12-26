"""Verify DirectWrite against HarfBuzz, font bounds and outline clearances."""

import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

folder = Path(sys.argv[1])
previous = None
required_runs = (52 if (folder / "ttf").exists() else 20) * (
    129 if 0x780 in TTFont(folder / "variable/Sora[wght].ttf").getBestCmap() else 119
)

fail = Counter()
extras = Counter()
errors = []
counts = Counter()
hashes = defaultdict(set)
tracked = defaultdict(set)

clearance = (
    "لِإِعَادَةِ",
    "ـلِإ",
    "لَأْلَأَ",
    "لِآثَارِ",
    "ـلِآثَارِ",
    "آزَادٌ",
    "آزُ",
    "ـئّ",
    "جَزِيرَةٌ",
    "لأزّ",
    "ـلأزّ",
    "مُدَرِّسَةٌ",
    "الْعَرَبِيَّةُ",
)
connected = {"ـحـ": 1, "ـح": 1, "هـ": 3, "ـعـ": 2, "ـلا": 2, "ـمـ": 2, "ة": 4, "ـة": 4}
ink_min = 0
ink_max = 0
for i, (req, line) in enumerate(
    zip(
        (folder / "runs.tsv").read_text(encoding="utf-8").splitlines(),
        (folder / "positions.txt").read_text(encoding="utf-8").splitlines(),
        strict=True,
    )
):
    name, wgt, flags, text = req.split("\t")
    if previous != name:
        path = folder / name.replace("\\", "/")
        data = path.read_bytes()
        assert sha256(data).hexdigest() in (folder / "sums.txt").read_text(
            encoding="utf-8"
        )
        font = hb.Font(hb.Face(data))
        os2 = TTFont(path, lazy=True)["OS/2"]
        previous = name
        counts["files"] += 1
    if int(wgt):
        font.set_variations({"wght": int(wgt)})
    tracked[name].add(wgt)
    lang, script, direction = [
        ("ar", "Arab", "rtl"),
        ("dv", "Thaa", "rtl"),
        ("en", "Latn", "ltr"),
        ("ar", "Arab", "ltr"),
    ][int(flags[0])]
    counts[lang] += 1
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = lang
    buf.direction = direction
    buf.script = script
    hb.shape(font, buf)
    x = 0
    expected = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        expected.append((info.codepoint, x + pos.x_offset, pos.y_offset, pos.x_advance))
        x += pos.x_advance
    cells, *rasters = line.split("\t")
    height, width, *glyphs = cells.split()
    actual = [
        (int(g), float(a), float(b), float(c))
        for g, a, b, c in (glyph.split(",") for glyph in glyphs)
    ]
    if direction == "rtl":
        actual.reverse()
    step = os2.sTypoAscender - os2.sTypoDescender + os2.sTypoLineGap

    def bad(code, detail=None, i=i, req=req):
        fail[code] += 1
        errors.append((code, i, req, detail))

    if int(height) != step:
        bad("line step", (height, step))
    if not all(g for g, _, _, _ in actual):
        bad("glyph zero")
    if abs(float(width) - x) > max(2, len(expected) * 0.51):
        bad("width", (width, x))
    if [p[0] for p in actual] != [p[0] for p in expected]:
        bad("glyph order", (actual, expected))
    else:
        dx = max(abs(a[1] - e[1]) for a, e in zip(actual, expected))
        dy = max(abs(a[2] - e[2]) for a, e in zip(actual, expected))
        if dx > max(2, len(expected) * 0.51) or dy > 2:
            bad("position", (dx, dy, actual, expected))
    for px, raster in zip([16, 32, 64], rasters, strict=True):
        size, ww, hh, low, high, digest = raster.split(",")
        assert int(size) == px and int(ww) > 0 and int(hh) > 0
        counts["textures"] += 1
        if (
            int(low) < -((px * os2.usWinAscent + 999) // 1000)
            or int(high) >= (px * os2.usWinDescent + 999) // 1000
        ):
            bad("Win raster", (size, low, high))
        if (
            int(low) < -((px * os2.sTypoAscender + 999) // 1000)
            or int(high) >= (px * -os2.sTypoDescender + 999) // 1000
        ):
            extras["outside Typo box " + lang] += 1
        if px == 64 and text in ("AV", "ببب", "ޛޮ") and int(wgt):
            hashes[(name, text)].add(digest)
    if (
        text in clearance
        or text in connected
        or text in ("ريـ", "زيـ", "ويـ", "ؤيـ", "آآ")
        or lang == "dv"
        and len(text) == 2
    ):
        paths = []
        widths = []
        for gid, gx, gy, adv in actual:
            p = pathops.Path()
            font.draw_glyph_with_pen(
                gid, TransformPen(p.getPen(), (1, 0, 0, 1, gx, gy))
            )
            paths.append(p)
            widths.append(adv)
            ink_min = min(ink_min, p.bounds[1])
            ink_max = max(ink_max, p.bounds[3])
            if p.bounds[1] < -os2.usWinDescent or p.bounds[3] > os2.usWinAscent:
                bad("Win geometry", p.bounds)
        if text in connected:
            union = pathops.Path()
            for p in paths:
                union.addPath(p)
            union.simplify()
            if sum(c.area > 100 for c in union.contours) != connected[text]:
                bad("connection")
        elif lang == "dv":
            a, b = paths
            gap = (
                b.bounds[1] - a.bounds[3]
                if ord(text[1]) in (0x7A8, 0x7A9)
                else a.bounds[1] - b.bounds[3]
            )
            if gap < 20:
                bad("Thaana gap", gap)
        elif text in clearance:
            for j, p in enumerate(paths):
                for k, q in enumerate(paths[:j]):
                    if widths[j] and widths[k]:
                        continue
                    area = pathops.op(p, q, pathops.PathOp.INTERSECTION).area
                    if area > 1:
                        bad("mark overlap", (j, k, area))
        elif pathops.op(paths[-2], paths[-1], pathops.PathOp.INTERSECTION).area > 1:
            bad("unintended join")
        counts["clearances"] += 1
assert counts["en"] + counts["ar"] + counts["dv"] == required_runs, counts
for ident, digests in hashes.items():
    if len(digests) != len(tracked[ident[0]]):
        bad("static variable image", (ident, len(digests)))
print(
    folder.name,
    "counts",
    dict(counts),
    "locations",
    sum(map(len, tracked.values())),
    "outline bounds",
    ink_min,
    ink_max,
    "informational",
    dict(extras),
)
print("Failures", dict(fail))
for err in errors[:6]:
    print(*err)
(folder / "issues.txt").write_text(
    "".join(str(err) + "\n" for err in errors), encoding="utf-8"
)
print("Sample failures", Counter(e[2].split("\t")[-1] for e in errors).most_common(15))
raise SystemExit(bool(fail))
