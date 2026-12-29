"""Measure mixed-script boundaries against actual positioned Burmese outlines."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
from tempfile import TemporaryDirectory
from unicodedata import category

import pathops
import uharfbuzz as hb

from build_coverage import KIT, ROOT
from check import files, load_font, require
from check_burmese import _touching
from metadata import static_name, variable_name
from qa.coverage_readers import audit

SIGNS = "꠸꠹"
TERMINALS = ("န့", "န့်")
OVERHANGS = {"greek": ("Grek", "Ϳϳϼ"), "malayalam": ("Mlym", "ഽ൰"),
             "lao": ("Laoo", "ງ"), "mongolian": ("Mong", "ᢧ")}
CONTROLS = " ကဉ၂၊။)"
LANG = {"Mymr": "my", "Deva": "hi", "Latn": "en", "Grek": "el", "Mlym": "ml",
        "Laoo": "lo", "Mong": "mn"}
# The simple dot, combinations with lower vowels and medials, and boundary
# probes for the widest composite dots in the three masters.
PREFIXES = "န့် န့ စက္ကန့် နှံ့ နွံ့ သူ့ ငွေ့ လှူ့ ငှူ့ ဟှူ့ ဏွ့".split()
SEPARATORS = (" ", "\u2009", "\u202f")
DIGITS = "०१२३४५६७८९0123456789၀၁၂၃၄၅၆၇၈၉"
MARGIN = 24
WEIGHTS = range(100, 801, 25)
NAMED_WEIGHTS = range(100, 801, 100)


def positioned(font, text, script, tabular, length=-1):
    buffer = hb.Buffer()
    buffer.add_str(text, item_length=length)
    buffer.script = script
    buffer.language = LANG[script]
    buffer.guess_segment_properties()
    hb.shape(font, buffer, {"tnum": tabular})
    positions, x = [], 0
    for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
        positions.append((info.codepoint, x + pos.x_offset, pos.y_offset))
        x += pos.x_advance
    return positions, x


def outline(font, position, offset=0):
    gid, x, y = position
    require(gid and gid != font.get_nominal_glyph(0x25CC), f"Missing or dotted-circle glyph {gid}")
    path = pathops.Path()
    font.draw_glyph_with_pen(gid, path.getPen())
    if path:
        path.simplify()
    return path.transform(translateX=x + offset, translateY=y)


def check(left, right, label):
    require(right and any(left), f"Missing ink in {label}")
    for path in left:
        if path and _touching(path, right, MARGIN):
            raise ValueError(f"Less than {MARGIN} units of clearance in {label}")


def screen(font, label, weight):
    """Check the lower dot against isolated LTR followers, independent of the nine targets."""
    font.set_variations({"wght": weight})
    run, width = positioned(font, "န့်", "Mymr", False)
    dot = outline(font, run[1], -width)
    count = 0
    for cp in font.face.unicodes:
        ch = chr(cp)
        if category(ch)[0] not in "LNPS":
            continue
        buf = hb.Buffer()
        buf.add_str(ch)
        buf.guess_segment_properties()
        if buf.direction != "ltr":
            continue
        hb.shape(font, buf)
        if len(buf.glyph_infos) != 1 or buf.glyph_positions[0].x_advance <= 0:
            continue
        gid, pos = buf.glyph_infos[0].codepoint, buf.glyph_positions[0]
        count += 1
        box = font.get_glyph_extents(gid)
        if box and box.x_bearing + pos.x_offset <= dot.bounds[2] + 2:
            right = outline(font, (gid, pos.x_offset, pos.y_offset))
            require(not _touching(dot, right), f"Contact in န့်{ch} at {weight} in {label}")
    return count


def run_edges(my, following, label, weight, counts, breaks):
    """Check forced adjacency and real script breaks in the seven synthetic probes."""
    for font in (my, *following.values()):
        font.set_variations({"wght": weight})
    # The previous release already reserves 104 units between NA and
    # following text when it carries the dot. Keep that in-run value.
    ordinary = my.get_glyph_h_advance(my.get_nominal_glyph(0x1014)) + 104
    for prefix in TERMINALS:
        run, advance = positioned(my, prefix, "Mymr", False)
        info = f"{prefix} in {label}, wght={weight}"
        require(advance == ordinary, f"Terminal spacing changed by {advance - ordinary} units for {info}")
        breaks["isolated"] += 1
        for char in CONTROLS:
            native, total = positioned(my, prefix + char, "Mymr", False)
            require(native[:len(run)] == run and native[len(run)][1] == advance, f"Changed {info} before {char!r}")
            counts["native_controls"] += 1
            if char in "က ":
                _, suffix = positioned(my, char, "Mymr", False)
                require(total - suffix == advance, f"Changed advance of {info} before {char!r}")
                # Shape just the span preceding the formatting change, with
                # the next character still available as HarfBuzz post-context.
                styled = positioned(my, prefix + char, "Mymr", False, length=len(prefix))
                require(styled == (run, advance), f"Changed {info} at a span boundary before {char!r}")
                breaks["harfbuzz_span"] += 1
        left = [outline(my, g) for g in run]
        check([left[0]], left[1], f"NA and lower dot in {info}")
        breaks["base_clearance"] += 1
        for name, (script, chars) in OVERHANGS.items():
            font = following[name]
            for char in chars:
                (pos,), _ = positioned(font, char, script, False)
                check(left, outline(font, pos, advance), f"split {info} before {char}")
                counts["split" if font is my else "split_web"] += 1
                if font is my:
                    joined, _ = positioned(my, prefix + char, "Mymr", False)
                    require(joined[:-1] == run and joined[-1][1] == advance,
                            f"Unexpected forced positions in {info} before {char}")
                    check(left, outline(my, joined[-1]), f"forced {info} before {char}")
                    counts["forced"] += 1


def style_changes(paths):
    """Switch slants and weights between scripts at all eight named weights."""
    followers, endings = [], []
    for path in paths:
        font = load_font(path)
        for weight in NAMED_WEIGHTS:
            font.set_variations({"wght": weight})
            for script, chars in (("Deva", SIGNS), *OVERHANGS.values()):
                for char in chars:
                    (pos,), _ = positioned(font, char, script, False)
                    followers.append((outline(font, pos), f"{char} in {path.name} at {weight}"))
            for prefix in TERMINALS:
                run, width = positioned(font, prefix, "Mymr", False)
                ink = [outline(font, position, -width) for position in run]
                endings.append((ink, f"{prefix} in {path.name} at {weight}"))
    closest = 1000
    tightest = None
    for left, first in endings:
        for right, second in followers:
            require(not any(_touching(path, right) for path in left),
                    f"Contact across style change from {first} to {second}")
            dot = left[1]
            if _touching(dot, right, closest):
                low, high = 1, closest
                while high - low > 1:
                    gap = (low + high) // 2
                    if _touching(dot, right, gap):
                        high = gap
                    else:
                        low = gap
                closest = low
                tightest = (first, second)
    require(closest >= MARGIN, f"Dot clearance below {MARGIN} across styles at {tightest}")
    return dict(weights=list(NAMED_WEIGHTS), tolerance=1, checks=len(followers) * len(endings),
                contacts=0, minimum_dot_clearance=closest, tightest=tightest,
                scope="Both variable TTFs, all pairs of named weights and slants. Both NA endings "
                      "before each of the nine followers in its own script.")


def coretext_breaks(instances):
    """Compare isolated positions and advances with in-line and attributed text."""
    rows, pairs = [], []
    followers = SIGNS + "".join(chars for _, chars in OVERHANGS.values())
    for path, weight in instances:
        opposite = "Italic" not in path.stem
        other = variable_name(opposite) if "[wght]" in path.stem else static_name(weight, opposite)
        other = path.with_name(other + path.suffix)
        pairs.append((path, other, weight))
        rows.append(f"{path}\t{other}\t{weight}\n")
    with TemporaryDirectory() as tmp:
        tool = Path(tmp) / "styled-run"
        source = Path(__file__).parent / "qa/burmese/styled-run.swift"
        subprocess.run(["swiftc", source, "-o", tool], check=True)
        output = subprocess.check_output([tool, followers], input="".join(rows), encoding="utf-8").splitlines()
    comparisons = int(output.pop())
    require(comparisons == len(instances) * len(TERMINALS) * 2 * 2, "Missing Core Text formatting tests")
    require(len(output) == len(instances) * len(TERMINALS) * len(followers), "Missing Core Text slant tests")
    positions = iter(output)
    for first, second, weight in pairs:
        # Both desktop files were already sanitized in the HarfBuzz pass.
        left, right = (hb.Font(hb.Face(p.read_bytes())) for p in (first, second))
        for font in (left, right):
            font.set_variations({"wght": weight})
        for prefix in TERMINALS:
            for char in followers:
                run = []
                for value in next(positions).split():
                    gid, x, y = value.split(",")
                    run.append((int(gid), float(x), float(y)))
                ink = [outline(left, pos) for pos in run[:-1]]
                next_ink = outline(right, run[-1])
                info = f"{prefix + char} across slants in {first.name}, wght={weight}"
                require(not any(_touching(p, next_ink) for p in ink), f"Core Text contact in {info}")
                check([ink[1]], next_ink, f"Core Text dot in {info}")
    return dict(core_text_plain_and_opposite_slant=comparisons, core_text_opposite_slant_followers=len(output))


def sweep(my, indic, label, counts):
    """Exercise split runs at every integer weight, including rounding transitions."""
    for weight in range(100, 801):
        for font in (my, indic):
            font.set_variations({"wght": weight})
        for tab in (False, True):
            signs = {}
            for sign in SIGNS:
                (pos,), _ = positioned(indic, sign, "Deva", tab)
                box = indic.get_glyph_extents(pos[0])
                require(pos[0] and box and box.width, f"Missing sign {sign} in {label}")
                signs[sign] = pos, pos[1] + box.x_bearing
            for prefix in PREFIXES:
                run, width = positioned(my, prefix, "Mymr", tab)
                right = max(x + box.x_bearing + box.width for gid, x, _ in run
                            if (box := my.get_glyph_extents(gid))) - width
                for sign, (pos, left) in signs.items():
                    # The boxes bound all ink. Check actual curves where the
                    # conservative horizontal projection alone cannot prove a gap.
                    if left - right < MARGIN:
                        check([outline(my, g, -width) for g in run], outline(indic, pos),
                              f"{prefix + sign} in {label}, wght={weight}, tnum={tab}")
                    counts["sweep_web" if my is not indic else "sweep"] += 1


def check_instance(my, indic, weight, label, counts):
    # In web subsets the two scripts belong to separate physical fonts.
    for font in (my, indic):
        font.set_variations({"wght": weight})
    for tab in (False, True):
        context = f"{label}, wght={weight}, tnum={tab}"
        for sign in SIGNS:
            (pos,), width = positioned(indic, sign, "Deva", tab)
            require(width > 0, f"Zero advance for {sign} in {context}")
            if tab and sign == "꠸":
                require(width == 676, f"Wrong tabular width for {sign} in {context}")
            ink = outline(indic, pos)
            for prefix in PREFIXES:
                run, advance = positioned(my, prefix, "Mymr", tab)
                left = [outline(my, g, -advance) for g in run]
                check(left, ink, f"split {prefix + sign} in {context}")
                counts["split_web" if my is not indic else "split"] += 1
                if my is not indic:
                    continue
                for space in (("", *SEPARATORS) if prefix == "န့်" else ("",)):
                    text = prefix + space + sign
                    joined, _ = positioned(my, text, "Mymr", tab)
                    require(joined[-1][0] == pos[0], f"Sign changed in {text} in {context}")
                    check([outline(my, g) for g in joined[:-1]], outline(my, joined[-1]), f"{text} in {context}")
                    counts["spaced" if space else "adjacent"] += 1
            # The signs also precede figures. Check the right edge separately.
            for digit in DIGITS:
                script = "Mymr" if digit >= "၀" else "Deva" if digit >= "०" else "Latn"
                if script == "Latn" and my is not indic:
                    continue
                font = my if script == "Mymr" else indic
                (figure,), _ = positioned(font, digit, script, tab)
                check([ink], outline(font, figure, width), f"{sign + digit} in {context}")
                counts["following_digit"] += 1


def run(kit, web, core_text, variable_only):
    desktop = [(kit / "fonts" / file, weight) for file, _, weight in files(variable_only)]
    pairs = [(p, p, w) for p, w in desktop]
    if web:
        for slant in ("normal", "italic"):
            pair = [kit / "Web/fonts" / f"Sora-{script}-{slant}.woff2" for script in ("myanmar", "indic")]
            pairs.append((*pair, None))
    counts, extra, breaks, hashes, screens = Counter(), Counter(), Counter(), {}, {}
    for first, second, weight in pairs:
        for path in {first, second}:
            hashes[path.relative_to(kit).as_posix()] = sha256(path.read_bytes()).hexdigest()
        my = load_font(first)
        indic = my if first == second else load_font(second)
        require(my.face.upem == indic.face.upem == 1000, f"Unexpected em size in {first} or {second}")
        following = dict.fromkeys(OVERHANGS, my)
        if first != second:
            for name in OVERHANGS:
                path = first.with_name(first.name.replace("myanmar", name))
                hashes[path.relative_to(kit).as_posix()] = sha256(path.read_bytes()).hexdigest()
                following[name] = load_font(path)
        for w in [weight] if weight else range(100, 801):
            run_edges(my, following, first.name, w, extra, breaks)
        if not weight:
            sweep(my, indic, first.name, counts)
            if first.suffix == ".ttf":
                screens[first.name] = {w: screen(my, first.name, w) for w in (100, 400, 800)}
        for w in [weight] if weight else WEIGHTS:
            check_instance(my, indic, w, first.name, counts)
    cross_style = style_changes([p for p, w in desktop if not w and p.suffix == ".ttf"])
    if core_text:
        paths = [p for p, w in desktop if p.suffix != ".woff2"]
        instances = [(p, w) for p, wt in desktop if p in paths for w in ([wt] if wt else audit.WEIGHTS)]
        styled = [(p, w) for p, wt in desktop if p in paths for w in ([wt] if wt else NAMED_WEIGHTS)]
        breaks.update(coretext_breaks(styled))
        cases = [("my", "my", "", "", prefix + sign) for prefix in PREFIXES for sign in SIGNS]
        cases.extend(("my", "my", "", "", prefix + char)
                     for prefix in TERMINALS for _, chars in OVERHANGS.values() for char in chars)
        rows = audit.coretext(cases, paths, len(instances))
        for path, weight in instances:
            font = load_font(path)
            font.set_variations({"wght": weight})
            for *_, text in cases:
                fallback, (_, _, run) = next(rows)
                label = f"Core Text {text} in {path.name}, wght={weight}"
                require(fallback == "-" and (text[-1] not in SIGNS or
                        run[-1][0] == font.get_nominal_glyph(ord(text[-1]))),
                        f"Unexpected shaping in {label}")
                check([outline(font, g) for g in run[:-1]], outline(font, run[-1]), label)
                target = counts if text[-1] in SIGNS else extra
                target["core_text_adjacent"] += 1
    return dict(harfbuzz=hb.version_string(), variable_weights=list(WEIGHTS), tabular=[False, True],
                sweep="Additional split runs for every integer weight 100–800, using boxes and positioned ink.",
                variable_only=variable_only, web_subsets=web,
                core_text=dict(macOS=platform.mac_ver()[0], variable_weights=list(audit.WEIGHTS),
                               tabular=False) if core_text else None,
                prefixes=PREFIXES, signs=SIGNS, following_digits=DIGITS,
                spacing_controls=["န့်" + s for s in SEPARATORS], minimum_required_clearance=MARGIN,
                synthetic=dict(prefixes=TERMINALS, overhangs=OVERHANGS, native_controls=CONTROLS,
                               terminal_space=0, tabular=False,
                               variable_weights="All integers 100–800 in HarfBuzz", checks=extra),
                formatting=dict(prefixes=TERMINALS, following="က ", checks=breaks, extra_advance=0,
                                core_text_weights=list(NAMED_WEIGHTS) if core_text else None,
                                scope="Isolated advance equals nominal NA plus 104. Identical positions before "
                                      "an ordinary letter or space, including a span ending at the boundary.",
                                core_text_followers="Nine opposite-slant followers" if core_text else None),
                cross_style=cross_style,
                screen=dict(prefix="န့်", tolerance=1, contacts=0, checks=screens,
                            scope="Separate LTR letters, numbers, punctuation and symbols shaping to one "
                                  "positive-width glyph. Only the ink of the Burmese lower dot is tested."),
                units_per_em=1000, checks=counts, contacts=0, sha256=dict(sorted(hashes.items())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=KIT)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--variable-only", action="store_true", help="skip the static files")
    parser.add_argument("--skip-web", action="store_true", help="omit the on-demand web subsets")
    parser.add_argument("--skip-core-text", action="store_true", help="run only HarfBuzz checks")
    args = parser.parse_args()
    result = run(args.kit, not args.skip_web, not args.skip_core_text, args.variable_only)
    if not (args.report or args.skip_web or args.skip_core_text or args.variable_only or args.kit != KIT):
        args.report = ROOT / "output" / (KIT.name + "-QA") / "MixedSigns.json"
    if args.report:
        args.report.parent.mkdir(exist_ok=True, parents=True)
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Passed checks in {len(result['sha256'])} fonts covering {sum(result['checks'].values()):,} sign "
          f"boundaries, {sum(result['synthetic']['checks'].values()):,} additional probes, "
          f"{sum(result['formatting']['checks'].values()):,} formatting and base checks, "
          f"and {result['cross_style']['checks']:,} slant and weight combinations.")


if __name__ == "__main__":
    main()
