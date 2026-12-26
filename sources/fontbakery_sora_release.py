"""FontBakery release profile for the full Sora desktop family.

Keep the stock Universal reports as an independent audit. This profile
uses the same checks with a desktop size budget and a Sora-specific
contour reference. It never changes the installed FontBakery data.
"""

from pathlib import Path
from unicodedata import category

from fontbakery.fonts_profile import get_module_from_file
from fontbakery.glyphdata import desired_glyph_data
from fontbakery.prelude import FAIL, PASS, WARN, Message, check
from fontbakery.utils import glyph_contour_count


DESKTOP = get_module_from_file(str(Path(__file__).with_name("fontbakery_sora.py")))
PROFILE = {
    "name": "Sora multilingual release",
    "include_profiles": ["universal"],
    "exclude_checks": ["contour_count"],  # replaced by sora/contour_count below
    "check_definitions": [__file__, DESKTOP.__file__],
    "sections": {
        **DESKTOP.PROFILE["sections"],
        "Sora static TrueType": ["sora/contour_count"],
    },
    # The separate desktop_growth check keeps the tighter 1% budget for
    # each exact file. Retain Universal's hard limit even for the largest VF.
    "configuration_defaults": {
        "file_size": {"WARN_SIZE": 6 * 1024**2, "FAIL_SIZE": 9 * 1024**2},
    },
}


# Match Universal by both character and glyph name. Keep a private copy so
# loading this profile cannot change the results of a stock run.
BY_UNICODE = {g["unicode"]: g["contours"] for g in desired_glyph_data
              if category(chr(g["unicode"])) != "Co"}
BY_NAME = {g["name"]: g["contours"] for g in desired_glyph_data}


@check(id="sora/contour_count", conditions=["is_ttf", "not is_variable_font"])
def check_sora_contours(ttFont):
    """Check encoded contours against Universal and the reviewed Sora drawings."""
    cmap = ttFont.getBestCmap()
    if not cmap:
        yield FAIL, Message("lacks-cmap", "No Unicode character map.")
        return

    # Use the full Unicode cmap, including supplementary characters and
    # every code point in a many-to-one mapping. Count composite leaves too.
    checked = 0
    problems = []
    for cp, name in sorted(cmap.items()):
        if cp in DESKTOP.TOPOLOGY:
            # In these nine static drawings each filled region and each
            # counter has exactly one path. Check their ink independently
            # in the companion topology check, including CFF and VF.
            expected = sum(DESKTOP.TOPOLOGY[cp])
            actual = glyph_contour_count(ttFont, name)
            if actual != expected:
                yield FAIL, Message("sora-contours", f"U+{cp:04X} {name} has {actual} contours, expected {expected}.")
                return
        else:
            by_cp, by_name = BY_UNICODE.get(cp), BY_NAME.get(name)
            if by_cp is None and by_name is None:
                continue
            actual = glyph_contour_count(ttFont, name)
            for reference in (by_cp, by_name):
                if reference is not None and actual not in reference:
                    problems.append(f"U+{cp:04X} {name} has {actual} contours, expected {reference}.")
                    break
        checked += 1
    if problems:
        yield WARN, Message("contour-count", "\n".join(problems))
    elif checked:
        yield PASS, f"Verified contour counts for {checked:,} encoded characters."
    else:
        yield FAIL, Message("no-reference", "No encoded characters matched the contour reference.")
