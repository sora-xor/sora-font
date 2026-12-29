"""Windows code pages and independent release identity for the TC families."""

from metadata import VENDOR_ID

VERSION = "2.102"
# Applicable Windows single-byte sets shared by the TC and TC Ext Latin cores.
CODE_PAGES = {0: "cp1252", 1: "cp1250", 2: "cp1251", 4: "cp1254", 7: "cp1257"}


def finish(font, extension):
    """Keep Windows from selecting a TC face for an unsupported legacy charset."""
    os2, names = font["OS/2"], font["name"]
    # The FontTools heuristic also detects Japanese and OEM sets from a
    # handful of shared symbols. Only the main family covers all of CP950.
    os2.setCodePageRanges(set(CODE_PAGES) | (set() if extension else {20}))
    os2.recalcAvgCharWidth(font)
    os2.recalcUnicodeRanges(font)
    os2.usLastCharIndex = 0xFFFF
    font["head"].fontRevision = float(VERSION)
    names.setName(f"{VERSION};{VENDOR_ID};{names.getDebugName(6)}", 3, 3, 1, 0x409)
    names.setName("Version " + VERSION, 5, 3, 1, 0x409)


def check(font, extension):
    """Validate both Windows Unicode subtables and their advertised code pages."""
    pages = font["OS/2"].getCodePageRanges()
    if pages != set(CODE_PAGES) | (set() if extension else {20}):
        raise ValueError(f"Unexpected Windows code page flags {pages}")
    bmp = font["cmap"].getcmap(3, 1)
    full = font["cmap"].getcmap(3, 10)
    if not bmp or not full or bmp.format != 4 or full.format != 12:
        raise ValueError("Both Windows BMP and supplementary Unicode cmaps are required")
    if bmp.cmap != {cp: name for cp, name in full.cmap.items() if cp < 0x10000}:
        raise ValueError("Windows BMP and supplementary Unicode cmaps disagree")
    for codec in CODE_PAGES.values():
        text = bytes(range(32, 127)) + bytes(range(128, 256))
        missing = set(map(ord, text.decode(codec, errors="ignore"))) - bmp.cmap.keys()
        if missing:
            raise ValueError(f"Incomplete {codec} character set, missing U+{min(missing):04X}")
