"""Check the published reader strings in the Sora desktop fonts on macOS.

Run from the project root with Swift and the coverage Python environment:
    .venv/bin/python -B sources/qa/coverage_readers/audit.py

Each nonempty sample line is one HarfBuzz buffer with the proof's language.
Core Text itemizes the same UTF-8 text. Both use a 1000-unit em. The bounds
test checks ink against the font's vertical metrics, not application line
spacing. The report contains aggregate technical data and no reader responses.
"""

import argparse
from base64 import b64decode
from collections import Counter, defaultdict
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from unicodedata import normalize

from fontTools.ttLib import TTFont
import uharfbuzz as hb

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from check import require
from check_burmese import _ink, _touching
from metadata import static_name, variable_name
from review_coverage import KIT, OUT, REVIEW_VERSION, SCHEMA, compact, digest, write_json

FONTS = KIT / "fonts"
WEIGHTS = (100, 400, 700, 800)
BOTTOM, TOP = -640, 1200
CONTROLS = (("yo", "i\u030c"), ("yo", "\u01d0"), ("yo", "I\u030c"),
            ("yo", "\u01cf"), ("ig", "\u0275"))


def read_proof(directory):
    """Validate both the file and the generator's canonical JSON payload."""
    raw = (directory / "Reader.html").read_bytes()
    manifest = json.loads((directory / "Review.json").read_text(encoding="utf-8"))
    require(digest(raw) == manifest["html_sha256"], "Reader.html differs from Review.json")
    source = raw.decode("utf-8")
    data = json.loads(source.split('id="data" type="application/json">', 1)[1].split("</script>", 1)[0])
    payload = {k: v for k, v in data.items() if k != "proof"}
    require(data["proof"] == manifest["proof"] == digest(compact(payload).encode("utf-8")),
            "Reader proof digest mismatch")
    require(data["schema"] == SCHEMA and data["release"] == REVIEW_VERSION, "Wrong proof version")
    for key in ("schema", "release", "sources", "fonts"):
        require(data[key] == manifest[key], f"Reader manifest mismatch for {key}")
    embedded = re.findall(r"data:font/woff2;base64,([A-Za-z0-9+/=]+)", source)
    hashes = [digest(b64decode(body, validate=True)) for body in embedded]
    require(len(hashes) == 2 and sorted(hashes) == sorted(data["fonts"].values()),
            "Embedded fonts differ from Review.json")
    labels = {code: sample["label"] for code, sample in data["samples"].items()}
    require(labels and labels == manifest["languages"], "Unexpected reader languages")
    return data, manifest["html_sha256"]


def samples(data, controls=CONTROLS):
    for code, sample in data["samples"].items():
        lines = {}
        for field in ("name", "passage", "forms", "label", "prompt"):
            for i, line in enumerate(sample[field].splitlines()):
                if line:
                    lines[field + str(i)] = line
        # The same example can be rendered several times at different weights.
        rows = data["comparisons"].get(code, [])
        if code == "my":
            rows = data["burmese"]["rows"][0]["records"]
        for i, text in enumerate(dict.fromkeys(row["text"] for row in rows)):
            lines["comparison" + str(i)] = text
        for field, line in lines.items():
            yield code, sample["lang"], field, "as supplied", line
            for variant in ("NFC", "NFD"):
                text = normalize(variant, line)
                if text != line:
                    yield code, sample["lang"], field, variant, text
    # These isolated characters test optional coverage outside the supplied lines.
    for code, text in controls:
        key = " ".join(f"U+{ord(c):04X}" for c in text)
        yield code, code, key, "control", text


def faces(fonts=FONTS):
    for italic in (False, True):
        for weight in WEIGHTS:
            for ext in ("ttf", "otf"):
                yield fonts / ext / (static_name(weight, italic) + "." + ext), weight
        for weight in WEIGHTS:
            yield fonts / "variable" / (variable_name(italic) + ".ttf"), weight


def coretext(tests, files, count):
    payload = "".join(lang + "\t" + text + "\n" for _, lang, _, _, text in tests)
    with TemporaryDirectory() as tmp:
        tool = Path(tmp) / "native-reader"
        subprocess.run(["swiftc", HERE / "native-reader.swift", "-o", tool], check=True)
        output = subprocess.check_output([tool, ",".join(map(str, WEIGHTS)), *files],
                                         input=payload, encoding="utf-8")
    rows = output.splitlines()
    require(len(rows) == len(tests) * count, "Unexpected Core Text row count")
    for row in rows:
        sub, bottom, top, *glyphs = row.split()
        positions = [tuple(map(int, cell.split(","))) for cell in glyphs]
        yield sub, (int(bottom), int(top), positions)


def shape(font, text, language, tabular=False):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = language
    hb.shape(font, buf, {"tnum": tabular})
    x, low, high, positions = 0, 0, 0, []
    for info, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
        g = info.codepoint
        y = p.y_offset
        positions.append((g, x + p.x_offset, y))
        x += p.x_advance
        box = font.get_glyph_extents(g)
        if box:
            low = min(low, box.y_bearing + y + box.height)
            high = max(high, box.y_bearing + y)
    return low, high, positions


def check_line(result, circle, totals, limits, context):
    low, high, positions = result
    totals["lines"] += 1
    totals["empty"] += int(not positions)
    totals[".notdef"] += sum(g == 0 for g, _, _ in positions)
    totals["dotted_circle"] += sum(g == circle for g, _, _ in positions)
    totals["outside_vertical_metrics"] += int(low < BOTTOM or high > TOP)
    for issue, value in totals.items():
        if issue != "lines" and value:
            raise ValueError(f"{context}: {issue}, ink spans {low} to {high}")
    limits[0], limits[1] = min(low, limits[0]), max(high, limits[1])


def measure_marks(font, path, code, field, text, ct, hb_run, deltas):
    # Compare the upper ring in the two short Burmese words. Restrict the
    # longer Lao passage to static TTFs to avoid variable advance accumulation.
    if code == "my" and field.startswith("comparison"):
        mark, label = 0x1036, text
    elif code == "lo" and field == "passage0" and "ອ່ານ" in text and path.parent.name == "ttf":
        mark, label = 0x0EC8, "ອ່ານ · U+0EC8, static TTF"
    else:
        return
    gid = font.get_nominal_glyph(mark)
    xs = [[x for g, x, _ in run if g == gid] for run in (ct, hb_run)]
    for actual, anchor in zip(*xs, strict=True):
        if code == "my" or actual != anchor:
            deltas[label].append(actual - anchor)


def check_contacts(font, contacts, context):
    # The lower dot is the second inked glyph. _ink omits spaces. The two
    # adjacent mixed-script cases are diagnostics. A separator must clear both.
    for sep in ("", " ", "\u2009", "\u202f"):
        for cp in (0xA838, 0xA839):
            for tab in (False, True):
                ink = _ink(font, "န့်" + sep + chr(cp), tnum=tab)
                gap = f"U+{ord(sep):04X}" if sep else "adjacent"
                key = f"{gap} U+{cp:04X} " + ("tnum" if tab else "default")
                require(len(ink) == 4, f"{context} {key}: unexpected glyph count")
                touching = _touching(ink[1], ink[-1])
                contacts[key] += int(touching)
                require(not sep or not touching, f"{context} {key}: contact after spacing")


def audit(data, html_hash, fonts=FONTS, version=REVIEW_VERSION, probes=CONTROLS):
    tests = list(samples(data, probes))
    instances = list(faces(fonts))
    files = list(dict.fromkeys(path for path, _ in instances))
    rows = coretext(tests, files, len(instances))
    totals = defaultdict(Counter)
    limits = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    fallbacks = defaultdict(Counter)
    controls = defaultdict(Counter)
    contacts = Counter()
    deltas = defaultdict(list)
    for path, weight in instances:
        face = f"{path.name} at {weight}"
        with TTFont(path, lazy=True) as t:
            require(t["head"].unitsPerEm == 1000 and (t["hhea"].descent, t["hhea"].ascent) == (BOTTOM, TOP),
                    f"{face}: unexpected metrics")
            require(t["name"].getDebugName(5) == "Version " + version, f"{face}: wrong version")
        font = hb.Font(hb.Face(path.read_bytes()))
        font.set_variations({"wght": weight})
        circle = font.get_nominal_glyph(0x25CC)
        require(circle, f"{face}: no dotted circle in cmap")
        for code, lang, field, form, text in tests:
            sub, ct = next(rows)
            normal = shape(font, text, lang)
            if form == "control":
                record = controls[code + " " + field]
                record["CoreText " + ("Sora" if sub == "-" else sub)] += 1
                record["HB .notdef" if any(g == 0 for g, _, _ in normal[2]) else "HB Sora"] += 1
                continue
            key = f"{code} {field} {form}"
            if sub != "-":
                # The optional caron can become a single unmapped code point
                # under NFC. The proof itself deliberately uses i + U+030C.
                require(form == "NFC" and code == "yo" and any(c in text for c in "ǐǏ"),
                        f"{face} {key}: unexpected Core Text fallback to {sub}")
                fallbacks[key][sub] += 1
            for engine, run in (("CoreText", ct), ("HarfBuzz", normal),
                                ("HarfBuzz tnum", shape(font, text, lang, True))):
                check_line(run, circle, totals[engine + " " + form], limits[engine][code],
                           f"{face} {key} {engine}")
            if form == "as supplied":
                measure_marks(font, path, code, field, text, ct[2], normal[2], deltas)
        check_contacts(font, contacts, face)
    method = "Positioned ink of the lower dot in န့် versus a following North Indic sign, with one unit of tolerance"
    return dict(
        scope="Technical checks only. No reader verdicts. Counts cover the listed fonts and weights.",
        platform=dict(macOS=platform.mac_ver()[0], uharfbuzz=hb.__version__, HarfBuzz=hb.version_string()),
        proof=data["proof"], reader_sha256=html_hash,
        fonts={path.relative_to(fonts).as_posix(): digest(path.read_bytes()) for path in files},
        weights=list(WEIGHTS), styles=["upright", "italic"], instances=len(instances),
        languages=len(data["samples"]), lines_per_instance=Counter(t[3] for t in tests),
        normalization="Only variants differing from the exact text are counted. Comparison words count once per spelling.",
        vertical_metrics=[BOTTOM, TOP], engine_checks=totals, extents=limits, coretext_fallbacks=fallbacks,
        optional_isolated_controls=controls,
        coretext_minus_harfbuzz_x_units={s: [min(v), max(v)] for s, v in deltas.items()},
        burmese_dot_contacts={"method": method, f"contacts_out_of_{len(instances)}": contacts},
    )


def current():
    """Replay the hash-checked source text against current files, keeping the archived report intact."""
    from build_coverage import KIT as candidate, ROOT
    from metadata import EXPANDED_VERSION

    probes = (*CONTROLS, ("ig", "Ɵ"), *(("yo", s) for s in ("ǒ", "Ǒ", "ǒ̩", "Ǒ̩")))
    report = audit(*read_proof(OUT), candidate / "fonts", EXPANDED_VERSION, probes)
    n = report["instances"]
    require(not report["coretext_fallbacks"], "Core Text fallback on a reader line")
    expected = {"CoreText Sora": n, "HB Sora": n}
    checks = report["optional_isolated_controls"]
    require(len(checks) == len(probes) and all(row == expected for row in checks.values()),
            f"Missing or substituted auxiliary glyphs: {checks}")
    require(not any(report["burmese_dot_contacts"][f"contacts_out_of_{n}"].values()), "Burmese dot contact")
    report.update(text_source=REVIEW_VERSION, version=EXPANDED_VERSION)
    directory = ROOT / "output" / (candidate.name + "-QA")
    directory.mkdir(exist_ok=True, parents=True)
    write_json(directory / "Desktop.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", action="store_true", help="check the current release against archived text")
    if parser.parse_args().current:
        report = current()
    else:
        report = audit(*read_proof(OUT))
        write_json(OUT / "Desktop.json", report)
    print(f"Checked {report['languages']} languages on {report['instances']} desktop instances.")
