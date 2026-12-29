"""Measure the controls added in Sora 2.201 using the Windows glyphs and positions."""

from collections import Counter

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

from check import require
from check_burmese import _touching
from check_mixed_signs import LANG, MARGIN, OVERHANGS, PREFIXES, SIGNS, TERMINALS, check, outline

LOWER = "abcdeghikmnorstuvyz əɔɛɓɗƙɲŋƴ ǐǒɵ ẹịọụṅṣ ậợỳ"
MARKED = "ǐ Ǐ ǒ Ǒ ǒ̩ Ǒ̩"
BARRED = "Ɵ ɵ Ɵ́ ɵ̀"
PROOF = ("န့်", "လှူ့")
FOLLOWERS = ("က", "ဉ", "၂", "၊", "။", ")", " က")
SHOW_FOLLOWERS = ("က", "၂")


def controls():
    """Return script, language, sample, optional OpenType tag and capture flag."""
    yield "Latn", "yo", MARKED, "", True
    yield "Latn", "ig", BARRED, "", True
    yield "Latn", "en", LOWER, "smcp", True
    yield "Latn", "en", LOWER.upper(), "c2sc", True
    # Keep independent script runs to verify layout even in apps that split
    # the signs from their Myanmar neighbours. Also test uninterrupted text.
    for prefix in PREFIXES:
        yield "Mymr", "my", prefix, "", prefix in TERMINALS
    yield "Mymr", "my", "န", "", False
    for prefix in TERMINALS:
        for suffix in FOLLOWERS:
            yield "Mymr", "my", prefix + suffix, "", suffix in SHOW_FOLLOWERS
    for script, forms in OVERHANGS.values():
        for letter in forms:
            yield script, LANG[script], letter, "", False
    for feature in ("", "tnum"):
        for sign in SIGNS:
            yield "Deva", "hi", sign, feature, False
            for prefix in PREFIXES:
                yield "Mymr", "my", prefix + sign, feature, prefix in PROOF


def native_run(record):
    x = 0
    positions = []
    for entry in record.split("\t")[4:]:
        gid, advance, dx, dy = entry.split(",")
        positions.append((int(gid), x + float(dx), float(dy)))
        x += float(advance)
    return positions, x


def measure(left, right, label, closest, required):
    """Find the narrowest whole-unit outline clearance in a group of boundaries."""
    require(right and any(left), f"Missing ink in {label}")
    for path in left:
        if not path or not _touching(path, right, closest["units"]):
            continue
        require(not _touching(path, right, required),
                f"Less than {required} units of clearance in {label}")
        low, high = required, closest["units"]
        while high - low > 1:
            middle = (low + high) // 2
            if _touching(path, right, middle):
                high = middle
            else:
                low = middle
        closest.update(units=low, case=label)


def check_endings(font, runs, advances, label, count, measurements, rows):
    """Join separately shaped scripts at the recorded advance of the Myanmar run."""
    for prefix in TERMINALS:
        positions, advance = runs[prefix, ""]
        # The longstanding 104-unit spacing between NA and its dot remains.
        # No additional width may be introduced just because the run ends.
        _, base_width = runs["န", ""]
        require(advance == base_width + 104,
                f"Unexpected width for {prefix} in {label}: {advance} vs NA {base_width} + 104")
        row = [label, prefix, base_width, advance]
        for suffix in FOLLOWERS:
            joined, _ = runs[prefix + suffix, ""]
            reference = joined[:len(positions)]
            require(positions == reference and len(joined) > len(reference),
                    f"Changed {prefix} glyphs or origins before {suffix!r} in {label}")
            # Sum just the prefix. The placement offset on a following
            # letter must not influence the measured width of its neighbour.
            in_run = sum(advances[prefix + suffix][:len(reference)])
            require(in_run == advance,
                    f"Trailing adjustment {advance - in_run} for {prefix} vs {suffix!r} in {label}")
            row.append(in_run)
            count["terminal_widths"] += 1
        rows.append(row)
        count["prefix_positions"] += 1
        left = [outline(font, p, -advance) for p in positions]
        check([left[0]], left[1], f"NA and dot in {prefix} in {label}")
        count["base_clearance"] += 1
        for _, forms in OVERHANGS.values():
            for char in forms:
                following, _ = runs[char, ""]
                (glyph,) = following
                measure(left, outline(font, glyph), f"{prefix + char} in {label}", measurements, 1)
                count["other_split"] += 1


def substitutions(tt, tag):
    """Read direct single-glyph substitutions from the tested face's GSUB."""
    table = tt["GSUB"].table
    # Donor scripts such as Greek have separate small-cap substitutions.
    script = "dev2" if tag == "tnum" else "latn"
    default, = (s.Script.DefaultLangSys for s in table.ScriptList.ScriptRecord if s.ScriptTag == script)
    indices = {idx for n, f in enumerate(table.FeatureList.FeatureRecord)
               if n in default.FeatureIndex and f.FeatureTag == tag
               for idx in f.Feature.LookupListIndex}
    mapping = {}
    for index in indices:
        for sub in table.LookupList.Lookup[index].SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            for base, glyph in getattr(sub, "mapping", {}).items():
                if isinstance(glyph, list):
                    if len(glyph) != 1:
                        continue
                    glyph = glyph[0]
                mapping[tt.getGlyphID(base)] = tt.getGlyphID(glyph)
    return mapping


def check_controls(fonts, desktop, cases, records, faces, output=None):
    """Apply recorded advances and offsets directly, without re-shaping."""
    by_file = {path.name: fonts / path for path, _, _ in desktop}
    count = Counter()
    synthetic = {"case": None, "units": 1000}
    north_indic = {"case": None, "units": 1000}
    widths = []
    per_face = len(cases) // faces
    extra = list(controls())
    previous = None
    for start in range(0, len(cases), per_face):
        runs, advances = {}, {}
        for j, (_, lang, text, feature, _) in enumerate(extra, start + per_face - len(extra)):
            name, axis, _, locale, _, _, sample, *flags = cases[j].split("\t")
            require((lang, text, feature) == (locale, sample, "".join(flags)), "Unexpected control row")
            runs[text, feature] = native_run(records[j])
            if not feature:
                advances[text] = [float(item.split(",")[1]) for item in records[j].split("\t")[4:]]
        if previous != name:
            previous = name
            path = by_file[name]
            # HarfBuzz reads outlines and nominal glyph IDs only. Windows
            # supplied every substitution, advance and position under test.
            font = hb.Font(hb.Face(path.read_bytes()))
            with TTFont(path, lazy=True) as tt:
                features = {tag: substitutions(tt, tag) for tag in ("smcp", "c2sc", "tnum")}
        if axis != "0":
            font.set_variations({"wght": int(axis)})
        label = f"{name} at {axis}"
        for text, feature in ((LOWER, "smcp"), (LOWER.upper(), "c2sc")):
            positions, _ = runs[text, feature]
            require(len(positions) == len(text), f"Unexpected {feature} run length in {label}")
            for c, (gid, _, _) in zip(text, positions, strict=True):
                base = font.get_nominal_glyph(ord(c))
                if c == " ":
                    require(gid == base, f"Unexpected space in {feature} for {label}")
                else:
                    require(gid != base and gid == features[feature].get(base),
                            f"{feature} failed for {c} in {label}, glyph {gid}")
                    count[feature] += 1
        require(runs[LOWER, "smcp"] == runs[LOWER.upper(), "c2sc"],
                f"Lowercase and capitals produced different small caps in {label}")
        for text, letters in ((MARKED, "ǐǏǒǑ"), (BARRED, "Ɵɵ")):
            ids = {g for g, _, _ in runs[text, ""][0]}
            for c in letters:
                require(font.get_nominal_glyph(ord(c)) in ids, f"Missing nominal {c} in {label}")
                count["new_letters"] += 1
        check_endings(font, runs, advances, label, count, synthetic, widths)
        for feature in ("", "tnum"):
            mode = feature or "default"
            for sign in SIGNS:
                (position,), width = runs[sign, feature]
                standard = font.get_nominal_glyph(ord(sign))
                expected = features[feature].get(standard, standard) if feature else standard
                require(position[0] == expected and width > 0, f"Unexpected {mode} {sign} in {label}")
                if feature and sign == "꠸":
                    require(expected != standard and width == 676, f"Wrong tabular {sign} in {label}")
                right = outline(font, position)
                for prefix in PREFIXES:
                    text = prefix + sign
                    context = f"{text} {mode} in {label}"
                    positions, advance = runs[prefix, ""]
                    measure([outline(font, p, -advance) for p in positions], right,
                            "split " + context, north_indic, MARGIN)
                    count["split_" + mode] += 1
                    joined, _ = runs[text, feature]
                    require(joined[-1][0] == expected, f"Wrong final glyph for {context}")
                    measure([outline(font, p) for p in joined[:-1]], outline(font, joined[-1]),
                            "adjacent " + context, north_indic, MARGIN)
                    count["adjacent_" + mode] += 1
    if output is not None:
        heading = ["setting", "prefix", "NA", "terminal", *(s if s[0] != " " else "space" for s in FOLLOWERS)]
        with (output / "EndingWidths.tsv").open("w", encoding="utf-8") as stream:
            print(*heading, sep="\t", file=stream)
            for row in widths:
                print(*row, sep="\t", file=stream)
    return {"rows_per_face": len(extra), "checks": dict(count),
            "north_indic_clearance_units": north_indic["units"], "north_indic_closest": north_indic["case"],
            "other_split_clearance_units": synthetic["units"], "other_split_closest": synthetic["case"],
            "other_split_below_target": synthetic["case"] if synthetic["units"] < MARGIN else None,
            "maximum_prefix_origin_difference": 0, "maximum_extra_terminal_advance": 0, "contacts": 0}


def proof_endings(masks, output):
    """Compare native masks with and without an ordinary following glyph."""
    suffixes = ("", *SHOW_FOLLOWERS)
    cells = [masks[axis, prefix + suffix] for axis in ("400", "800")
             for prefix in TERMINALS for suffix in suffixes]
    above = max(-3 * top for _, top, _, _ in cells)
    below = max(3 * (top + mask.height) for _, top, mask, _ in cells)
    step = above + below + 72
    page = Image.new("RGB", (1380, 220 + len(suffixes) * step), "white")
    draw = ImageDraw.Draw(page)
    ink, red, gray = "#181e2c", "#a41a30", "#515b6a"
    draw.text((32, 22), "Burmese endings   /   Windows DirectWrite", fill=ink, font_size=33)
    draw.text((32, 76), "The red bars show the advance of NA and its marks. Masks at 48 pixels per em, enlarged 3x.",
              fill=gray, font_size=20)
    draw.line((32, 122, 1348, 122), fill="#a6acb4")
    for index, (axis, style) in enumerate((("400", "Upright 400"), ("800", "Italic 800"))):
        start = 180 + index * 600
        draw.text((start, 136), style, fill=red, font_size=22)
        for col, (prefix, title) in enumerate(zip(TERMINALS, ("NA + dot", "NA + dot + asat"), strict=True)):
            x = start + col * 292
            width = masks[axis, prefix][3]
            draw.text((x, 172), f"{title}  /  {width:g} units", fill=ink, font_size=17)
            labels = ("Run end", "Before KA", "Before 2")
            for row, (suffix, label) in enumerate(zip(suffixes, labels, strict=True)):
                baseline = 220 + above + row * step
                if index == col == 0:
                    draw.text((32, baseline - 44), label, fill=gray, font_size=20)
                left, top, mask, _ = masks[axis, prefix + suffix]
                enlarged = mask.resize((3 * mask.width, 3 * mask.height), Image.Resampling.NEAREST)
                page.paste("black", (x + 3 * left, baseline + 3 * top), enlarged)
                end = x + round(width * 3 * 48 / 1000)
                y = baseline + below + 22
                draw.line((x, y, end, y), fill=red, width=2)
                for mark in (x, end):
                    draw.line((mark, y - 5, mark, y + 5), fill=red, width=2)
    page.save(output / "Endings.png")


def proof_page(groups, output, version):
    """Place the captured 48 ppem alpha planes on shared baselines, without re-rendering."""
    keep = [(text, feature) for _, _, text, feature, capture in controls() if capture]
    styles = {}
    for (_, axis), items in groups.items():
        styles[axis] = dict(zip(keep, items[-len(keep):], strict=True))
    require(sorted(styles) == ["400", "800"], "Missing optional Windows proof")
    width = max(1280, max(img.width for rows in styles.values() for _, _, img in rows.values()) + 218)
    page = Image.new("RGB", (width, 1180), "#ffffff")
    draw = ImageDraw.Draw(page)
    ink, red, gray = "#181e2c", "#a41a30", "#515b6a"
    draw.text((32, 22), f"Sora {version}   /   Windows DirectWrite", fill=ink, font_size=34)
    draw.text((32, 75), "48 pixels per em. The two small-cap lines use lowercase and uppercase source letters.",
              fill=gray, font_size=20)

    def paste(item, left, baseline, zoom=1):
        _, top, mask = item
        if zoom > 1:
            mask = mask.resize((mask.width * zoom, mask.height * zoom), Image.Resampling.NEAREST)
        y = baseline + top * zoom
        page.paste("black", (left, y, left + mask.width, y + mask.height), mask)

    for index, (axis, label) in enumerate((("400", "Upright 400"), ("800", "Italic 800"))):
        top = 120 + index * 524
        group = styles[axis]
        draw.line((32, top, width - 32, top), fill="#a6acb4")
        draw.text((32, top + 16), label, fill=red, font_size=24)
        for i, (text, title, feature) in enumerate(((MARKED, "Yoruba", ""), (LOWER, "smcp", "smcp"),
                                                     (LOWER.upper(), "c2sc", "c2sc"))):
            baseline = top + 107 + i * 68
            draw.text((32, baseline - 20), title, fill=gray, font_size=20)
            paste(group[text, feature], 174, baseline)
        draw.text((width // 2, top + 87), "Igbo", fill=gray, font_size=20)
        paste(group[BARRED, ""], width // 2 + 100, top + 107)
        draw.text((32, top + 270), "Burmese and North Indic signs   /   No spaces   /   2x enlargement",
                  fill=gray, font_size=18)
        for col, (sign, feature) in enumerate((s, f) for s in SIGNS for f in ("", "tnum")):
            left = 32 + col * ((width - 64) // 4)
            draw.text((left, top + 316), f"U+{ord(sign):04X}   /   {feature or 'default'}", fill=red, font_size=18)
            for n, prefix in enumerate(PROOF):
                paste(group[prefix + sign, feature], left + n * 144, top + 446, 2)
    page.save(output / "Optional.png")
