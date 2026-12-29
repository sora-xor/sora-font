"""Verify the expanded Sora release against the coverage audit and fitted sources."""

import argparse
from functools import lru_cache
from importlib.util import find_spec
import json
from pathlib import Path
from unicodedata import normalize

import gflanguages
import uharfbuzz as hb
from fontTools.ttLib import TTFont

import check_arabic_more
import check_everyday
import check_latin_more
from build_coverage import KIT, WORK
from check import check_font, files, load_font, require
from check_na_dot import compare_na_dot
from check_webfonts import verify_pair
from extensions.script_sources import SCRIPTS
from metadata import EXPANDED_VERSION, variable_name
from multilingual_web import GROUPS

LANGUAGES = (
    "az_Latn vi_Latn ha_Latn yo_Latn ig_Latn ff_Latn pcm_Latn bm_Latn tw_akuapem_Latn "
    "fa_Arab ps_Arab ckb_Arab ug_Arab sd_Arab el_Grek ta_Taml te_Telu kn_Knda ml_Mlym "
    "gu_Gujr or_Orya pa_Guru si_Sinh lo_Laoo"
).split()
SETS = ("Latin_Core", "Cyrillic_Plus", "Latin_Vietnamese", "Latin_PriAfrican", "Greek_Core", "Greek_Plus")
SAMPLES = {
    "Grek": ("el", "Ελληνικά αὐτός Ίδιος άϊΐΰ Ήλιος Ωμέγα π Π"),
    "Gujr": ("gu", "ગુજરાતી શિક્ષણ ક્ષેત્ર કર્મ શ્રી ક્રાંતિ ૧૨૩"),
    "Guru": ("pa", "ਪੰਜਾਬੀ ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ ਪ੍ਰੇਮ ਵਿੱਚ ੧੨੩"),
    "Orya": ("or", "ଓଡ଼ିଆ ଭାଷା ଶିକ୍ଷା କ୍ଷ ଜ୍ଞ ନମସ୍କାର ୧୨୩"),
    "Knda": ("kn", "ಕನ್ನಡ ಸಂಸ್ಕೃತಿ ಕ್ಷೇತ್ರ ಶಿಕ್ಷಣ ಬೆಂಗಳೂರು ೧೨೩"),
    "Taml": ("ta", "தமிழ் வணக்கம் ஸ்ரீ க்ஷேத்திரம் இன்று ௧௨௩"),
    "Telu": ("te", "తెలుగు శ్రీ విద్య క్షేత్రం వార్తలు ౧౨౩"),
    "Mlym": ("ml", "മലയാളം കേരളം നമസ്കാരം ക്ഷി ശ്രീ ൧൨൩"),
    "Sinh": ("si", "සිංහල ආයුබෝවන් ශ්‍රී ලංකාව ක්ෂ ඥ"),
    "Laoo": ("lo", "ພາສາລາວ ສະບາຍດີ ເມືອງ ນ້ຳ ກຸ່ມ ໑໒໓"),
}


def repertoire(fonts):
    with TTFont(fonts / "variable" / (variable_name(False) + ".ttf"), lazy=True) as font:
        cmap = set(font.getBestCmap())
        scripts = font["meta"].data["slng"].split(", ")
    require(len(cmap) == 5756 and set(SCRIPTS) <= set(scripts), f"Unexpected {EXPANDED_VERSION} repertoire")
    require(set(map(ord, "ǐǏǒǑƟɵƏə‐‑₦₨₫₱₵₼₭←↑→↓↔↗○●✓✗∞≈≠π√∑∫")) <= cmap, "Missing common characters")
    sets = {}
    directory = Path(find_spec("glyphsets").origin).parent / "results" / "nam"
    for name in SETS:
        lines = (directory / f"GF_{name}.nam").read_text(encoding="utf-8").splitlines()
        points = {int(line.split()[0], 16) for line in lines if line.startswith("0x")}
        require(points and points <= cmap, f"GF_{name} missing {sorted(points - cmap)}")
        sets[name] = len(points)
    collection = gflanguages.LoadLanguages()
    languages, auxiliary = {}, {}
    for key in LANGUAGES:
        example = collection[key].exemplar_chars
        elements = gflanguages.parse(example.base) | gflanguages.parse(example.marks)
        points = set(map(ord, "".join(elements)))
        require(points and points <= cmap, f"{key} missing {sorted(points - cmap)}")
        languages[key] = len(points)
        extra = set(map(ord, "".join(gflanguages.parse(example.auxiliary))))
        require(extra <= cmap, f"{key} auxiliary missing {sorted(extra - cmap)}")
        auxiliary[key] = len(extra)
    return cmap, dict(version=EXPANDED_VERSION, characters=len(cmap), scripts=scripts,
                      google_fonts_sets=sets, language_base_and_marks=languages, language_auxiliary=auxiliary)


def shape(font, word, lang):
    buf = hb.Buffer()
    buf.add_str(word)
    buf.guess_segment_properties()
    buf.language = lang
    hb.shape(font, buf)
    return [(g.cluster, g.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)]


@lru_cache(maxsize=20)
def reference(path):
    return hb.Font(hb.Face(path.read_bytes()))


def compare_script(font, ref, tag, weight):
    lang, text = SAMPLES[tag]
    ref.set_variations({"wght": weight})
    matches = 0
    for raw in text.split():
        for word in dict.fromkeys(normalize(form, raw) for form in ("NFC", "NFD")):
            result, expected = shape(font, word, lang), shape(ref, word, lang)
            label = f"{tag} {word!r} at {weight}"
            require(result and all(g[1] for g in result), f"Missing glyph for {label}")
            require([g[0] for g in result] == [g[0] for g in expected], f"Cluster change for {label}")
            for glyph, target in zip(result, expected, strict=True):
                # HarfBuzz rounds static GPOS and variable deltas separately.
                require(max(abs(x - y) for x, y in zip(glyph[2:], target[2:], strict=True)) <= 2,
                        f"Position change for {label} {glyph} vs {target}")
                name = font.get_glyph_name(glyph[1])
                if name and name.startswith(tag + "."):
                    require(name == f"{tag}.{target[1]}", f"Substitution change for {label}")
            matches += 1
    return matches


def check_existing(font, base, weight):
    base.set_variations({"wght": weight})
    for _, samples in GROUPS.values():
        for lang, sample in samples:
            compare_na_dot(shape(base, sample, lang), shape(font, sample, lang), sample, weight,
                           f"{lang} at {weight} for {sample!r}")


def check_advances(font, base, weight):
    """Require exact advances at every integer weight, including unencoded forms."""
    weights = [weight] if weight else range(100, 801)
    count = base.face.glyph_count
    for w in weights:
        font.set_variations({"wght": w})
        base.set_variations({"wght": w})
        for gid in range(count):
            actual = font.get_glyph_h_advance(gid)
            expected = base.get_glyph_h_advance(gid)
            if actual != expected:
                raise ValueError(f"Advance changed at {w}, glyph {gid}: {actual} instead of {expected}")
    return len(weights) * count


def check_file(fonts, work, rel, italic, weight, cmap):
    path = fonts / rel
    check_font(path, italic, weight, cmap, expected_revision=EXPANDED_VERSION)
    check_latin_more.check(path)
    check_arabic_more.check(path)
    sfnt = rel
    if rel.suffix == ".woff2":
        sfnt = Path("ttf" if weight else "variable") / rel.with_suffix(".ttf").name
        verify_pair(fonts / sfnt, path)
    font = load_font(path)
    base = hb.Font(hb.Face((work / "stage" / sfnt).read_bytes()))
    require(set(base.face.unicodes) <= cmap, f"Lost mappings in {path}")
    for cp in base.face.unicodes:
        require(font.get_nominal_glyph(cp) == base.get_nominal_glyph(cp), f"GID changed at U+{cp:04X}")
    # verify_pair checks the complete web tables, including HVAR. Exercise
    # variable webfonts after OTS as well, to catch dropped variation data.
    comparisons = check_advances(font, base, weight)
    count = 0
    for w in ([weight] if weight else range(100, 801, 50)):
        font.set_variations({"wght": w})
        check_everyday.check_instance(font)
        check_existing(font, base, w)
        for tag in SCRIPTS:
            ref = reference(work / "fit" / (tag + ("-Italic" if italic else "") + ".ttf"))
            count += compare_script(font, ref, tag, w)
        for vowel in "aăâeêioôơuưyAĂÂEÊIOÔƠUƯY":
            for tone in ("", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323"):
                forms = [shape(font, normalize(form, vowel + tone), "vi") for form in ("NFC", "NFD")]
                require(forms[0] == forms[1] and len(forms[0]) == 1 and forms[0][0][1],
                        f"Vietnamese vowel {vowel + tone} at {w}")
    print(f"Passed {path.name}, {count} fitted script comparisons", flush=True)
    return {"path": rel.as_posix(), "bytes": path.stat().st_size, "comparisons": count,
            "exact_advance_checks": comparisons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=KIT / "fonts")
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--variable-only", action="store_true")
    args = parser.parse_args()
    cmap, report = repertoire(args.fonts)
    report["files"] = [check_file(args.fonts, args.work, *item, cmap) for item in files(args.variable_only)]
    report["files"].sort(key=lambda row: row["path"])
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Passed {len(report['files'])} files, {len(cmap)} characters, {len(LANGUAGES)} exemplar sets.")


if __name__ == "__main__":
    main()
