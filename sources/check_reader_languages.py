"""Run the automated part of Sora's language review on the exact variable pair."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from unicodedata import normalize

from shaperglot import Checker, Languages

from build_coverage import KIT, ROOT
from check import load_font, require, shape
from check_coverage import LANGUAGES
from metadata import variable_name

# Include the separate Burmese mark-placement review in the same audit.
KEYS = [*LANGUAGES, "my_Mymr"]
AUXILIARY = {"yo_Latn": ("ǐ", "Ǐ", "ǒ", "Ǒ", "ǒ̩", "Ǒ̩"), "ig_Latn": ("ɵ", "Ɵ")}


def inspect(path, languages):
    checker = Checker(str(path))
    font = load_font(path)
    results = {}
    for key in KEYS:
        result = checker.check(languages[key])
        checks = []
        for item in result:
            name = item.message.partition("\n")[0]
            record = {"test": name.rstrip(":"), "status": item.status_code}
            require(item.status_code == "PASS", f"{key} in {path.name}: {item.message}")
            checks.append(record)
        require(any(c["test"].startswith("Mandatory orthography") and c["status"] == "PASS"
                    for c in checks), f"Missing mandatory orthography for {key}")
        results[key] = {"checks": checks}
        if key in AUXILIARY:
            notes = {}
            for sample in AUXILIARY[key]:
                rows = []
                for weight in (100, 150, 350, 400, 575, 800):
                    font.set_variations({"wght": weight})
                    rendered = shape(font, sample)
                    rows.append(bool(rendered and all(gid for gid, _ in rendered)
                                     and rendered == shape(font, normalize("NFD", sample))))
                require(all(rows) and all(font.get_nominal_glyph(ord(c)) for c in sample),
                        f"Missing auxiliary mapping or canonical shaping for {key} {sample!r}")
                notes[sample] = {"all_codepoints_mapped": all(font.get_nominal_glyph(ord(c)) for c in sample),
                                 "shapes_including_nfd": all(rows)}
            results[key]["auxiliary_samples"] = notes
    return {"sha256": sha256(path.read_bytes()).hexdigest(), "languages": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=KIT / "fonts")
    parser.add_argument("--report", type=Path, default=ROOT / "output" / (KIT.name + "-QA") / "LanguageChecks.json")
    args = parser.parse_args()
    languages = Languages()
    files = {}
    for italic in (False, True):
        path = args.fonts / "variable" / f"{variable_name(italic)}.ttf"
        files[path.name] = inspect(path, languages)
    report = {"test": "Automated orthography and feature checks", "shaperglot": version("shaperglot"), "files": files}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Mandatory and auxiliary orthography and Latin small caps passed for {len(KEYS)} languages in {len(files)} styles.")


if __name__ == "__main__":
    main()
