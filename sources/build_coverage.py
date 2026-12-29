"""Assemble Sora's expanded desktop, web, Cuneiform, Japanese and Korean fonts."""

import argparse
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ots
from fontTools.ttLib import TTFont

from extensions import arabic_composition, mixed_signs, sinhala_composition
from extensions.coverage_figures import apply as add_figures
from extensions.coverage_hints import widen_cvt_references
from extensions.expanded_layout import expand, revision
from extensions.script_sources import ROOT, SCRIPTS, make_script
from extensions.static_woff2 import encode_static
from metadata import EXPANDED_VERSION, WEIGHTS, static_name, variable_name

WORK = ROOT / ".build" / ("coverage-" + EXPANDED_VERSION)
KIT = ROOT / "dist" / ("Sora-" + EXPANDED_VERSION)


def export(path, fonts, fitted=None):
    target = fonts / path.parent.name / path.name
    target.parent.mkdir(parents=True, exist_ok=True)
    with TTFont(path, recalcTimestamp=False, lazy=True, recalcBBoxes=bool(fitted)) as font:
        if 0x12000 in font.getBestCmap():
            # Apply before merging the Greek source, which has its own
            # independent c2sc mappings and language system.
            from extensions import small_caps_spacing
            small_caps_spacing.apply(font)
        if fitted:
            if not set(map(ord, "₱Əڕ₀𒀉")) <= font.getBestCmap().keys():
                raise ValueError(f"Expected expanded Sora masters in {path}")
            expand(font, fitted)
        else:
            revision(font)
            if 0x12000 in font.getBestCmap():
                from extensions import latin_attachment, main_latin_anchors
                from extensions.main_layout import share_localized_forms
                # The compact edition uses the same Latin masters but skips
                # the multilingual positioning pass in build.output.
                share_localized_forms(font)
                main_latin_anchors.apply(font)
                latin_attachment.apply(font)
        font.save(target)
    finish_export(target, fonts, fitted)


def finish_export(target, fonts, fitted=None):
    if fitted:
        # Reopen before adding the new glyph order to keep the previously
        # merged layout stable, including the CFF character strings.
        tmp = target.with_suffix(".tmp")
        with TTFont(target, recalcTimestamp=False, recalcBBoxes=False, lazy=True) as font:
            add_figures(font, fitted)
            if target.suffix == ".ttf" and "fvar" not in font:
                widen_cvt_references(font)
            arabic_composition.compose(font)
            sinhala_composition.repair(font)
            mixed_signs.position_na_dot(font)
            font.save(tmp)
        tmp.replace(target)
    check(target)
    if target.suffix == ".ttf":
        web = fonts / "woff2" / target.with_suffix(".woff2").name
        web.parent.mkdir(parents=True, exist_ok=True)
        with TTFont(target, lazy=True, recalcTimestamp=False) as font:
            web.write_bytes(encode_static(font))
        check(web)
    print(f"Exported {target}", flush=True)


def check(path):
    result = ots.sanitize(str(path), capture_output=True)
    if result.returncode or b"Failed" in result.stderr:
        raise ValueError(f"{path}: {result.stderr.decode()}")


def desktop(folder, variable_only=False):
    for italic in (False, True):
        yield folder / "variable" / (variable_name(italic) + ".ttf")
    if not variable_only:
        for weight in WEIGHTS:
            for italic in (False, True):
                for fmt in ("ttf", "otf"):
                    yield folder / fmt / f"{static_name(weight, italic)}.{fmt}"


def companion_jobs(work, output, variable_only=False):
    for folder, name in (("jp", "SoraJP"), ("kr", "SoraKR")):
        for italic in (False, True):
            suffix = "-Italic" if italic else ""
            yield work / folder / "variable" / f"{name}{suffix}[wght].ttf", output / "fonts"
    for p in desktop(work / "cuneiform", variable_only):
        yield p, output / "Cuneiform" / "fonts"


def compile_sources(work, variable_only=False):
    for directory, flags in (("stage", []), ("cuneiform", ["--cuneiform"]),
                             ("jp", ["--japanese"]), ("kr", ["--korean"])):
        cmd = [sys.executable, str(ROOT / "sources" / "build.py"), "--expanded", *flags,
               "--output", str(work / directory)]
        if variable_only or directory in ("jp", "kr"):
            cmd.append("--variable-only")
        subprocess.run(cmd, check=True, env={**os.environ, "PYTHONHASHSEED": "0"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--output", type=Path, default=KIT)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--variable-only", action="store_true")
    parser.add_argument("--reuse-masters", action="store_true", help="use the existing stage, cuneiform, jp and kr folders")
    parser.add_argument("--reuse-fitted", action="store_true", help="skip fitting the ten script sources")
    args = parser.parse_args()
    if not args.reuse_masters:
        compile_sources(args.work, args.variable_only)
    fit = args.work / "fit"
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        if not args.reuse_fitted:
            jobs = [pool.submit(make_script, tag, italic, fit) for tag in SCRIPTS for italic in (False, True)]
            for job in jobs:
                job.result()
        jobs = [pool.submit(export, p, args.output / "fonts", fit)
                for p in desktop(args.work / "stage", args.variable_only)]
        jobs.extend(pool.submit(export, *pair) for pair in companion_jobs(args.work, args.output, args.variable_only))
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main()
