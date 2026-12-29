"""Compare normal text shaping in Sora 2.201 with its 2.200 reference."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from unicodedata import normalize

from build_coverage import KIT, ROOT
from check import files, glyph_positions, load_font, require
from check_na_dot import compare_na_dot
from metadata import WEIGHTS
from multilingual_web import WEB_GROUPS
from review_coverage import KIT as PREVIOUS, SAMPLES


def positions(font, language, text, tabular):
    # Glyph indices can change when the new Latin letters enter the masters.
    return [(i.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for i, p in glyph_positions(font, text, language=language, tnum=tabular)]


def samples():
    changed = set("ǏǐǑǒƟɵ꠸꠹")
    for tag, _, name, passage, forms, _ in SAMPLES:
        for text in [name, passage, *forms.splitlines()]:
            if changed.isdisjoint(normalize("NFC", text)):
                yield tag, text
    for _, rows in WEB_GROUPS.values():
        yield from rows


def compare(kit, rel, weight, cases):
    reference = load_font(PREVIOUS / "fonts" / rel)
    path = kit / "fonts" / rel
    candidate = load_font(path)
    count = shifted = 0
    for w in [weight] if weight else [*WEIGHTS, 150, 350, 575, 625]:
        reference.set_variations({"wght": w})
        candidate.set_variations({"wght": w})
        for lang, text in cases:
            for tabular in (False, True):
                before = positions(reference, lang, text, tabular)
                after = positions(candidate, lang, text, tabular)
                shifted += compare_na_dot(before, after, text, w, f"{rel} {w} {lang} {text!r} tnum={tabular}")
                count += 1
    require(shifted > 0, f"Missing NA dot coverage in {path}")
    return dict(sha256=sha256(path.read_bytes()).hexdigest(), checks=count, dot_repositioned=shifted)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=KIT)
    parser.add_argument("--report", type=Path, default=ROOT / "output" / (KIT.name + "-QA") / "Layout.json")
    args = parser.parse_args()
    cases = list(dict.fromkeys(samples()))
    results = {str(rel): compare(args.kit, rel, w, cases) for rel, _, w in files()}
    count = sum(x["checks"] for x in results.values())
    shifted = sum(x["dot_repositioned"] for x in results.values())
    report = dict(reference=PREVIOUS.name, test=args.kit.name, samples=len(cases), comparisons=count, files=results,
                  identical=count - shifted, dot_repositioned=shifted, advance_changes=0,
                  description="HarfBuzz clusters, advances and offsets with default and tabular figures. "
                              "Only the lower dot on Myanmar NA moves. No advance changes are allowed. "
                              "Includes web samples and previous reader texts outside the new mappings and signs.")
    args.report.parent.mkdir(exist_ok=True, parents=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Matched {count:,} layouts in {len(results)} fonts, including {shifted:,} NA dot corrections.")


if __name__ == "__main__":
    main()
