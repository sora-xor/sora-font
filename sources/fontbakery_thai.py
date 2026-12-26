"""FontBakery profile for the compact Sora Thai desktop build."""

from pathlib import Path

import uharfbuzz as hb
from fontbakery.fonts_profile import get_module_from_file
from fontbakery.prelude import FAIL, PASS, Message, check
from fontbakery.profiles.universal import PROFILE as UNIVERSAL


RELEASE = get_module_from_file(str(Path(__file__).with_name("fontbakery_sora_release.py")))
PROFILE = {
    **RELEASE.PROFILE,
    "name": "Sora compact Thai release",
    "configuration_defaults": UNIVERSAL["configuration_defaults"],
    "check_definitions": [__file__, RELEASE.__file__],
    "sections": {"Sora Thai": ["sora/contour_count", "sora/thai_ink"]},
}


@check(id="sora/thai_ink")
def check_thai_ink(font, ttFont):
    """Verify all Thai characters and the ink of ฐ ๏ ๕ at every integer weight."""
    face = hb.Font(hb.Face(Path(font.file).read_bytes()))
    thai = [cp for cp in range(0x0E01, 0x0E5C) if not 0x0E3B <= cp <= 0x0E3E]
    glyphs = {face.get_nominal_glyph(cp) for cp in thai}
    if None in glyphs or 0 in glyphs or len(glyphs) != len(thai):
        yield FAIL, Message("thai-coverage", "Expected 87 distinct Thai characters.")
        return
    weights = range(100, 801) if "fvar" in ttFont else [ttFont["OS/2"].usWeightClass]
    for weight in weights:
        if "fvar" in ttFont:
            face.set_variations({"wght": weight})
        for cp in map(ord, "ฐ๏๕"):
            expected = RELEASE.DESKTOP.TOPOLOGY[cp]
            actual = RELEASE.DESKTOP.ink_topology(face, cp)
            if actual != expected:
                yield FAIL, Message("thai-ink", f"U+{cp:04X} at {weight} expected {expected}, got {actual}.")
                return
    yield PASS, f"Verified Thai coverage and {3 * len(weights):,} outlines."
