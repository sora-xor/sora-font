"""Raster-test Sora Egyptian TTFs with the FreeType library loaded by freetype-py."""

import argparse
from ctypes import string_at
from pathlib import Path

import freetype as ft
from check_egyptian import SIGNS
from fontTools.ttLib import TTFont

# The union of signs that overflowed FreeType 2.12.0's raster pool at
# 256 ppem in either slant, across the three variable masters.
LEGACY = (
    0x13136, 0x13137, 0x13179, 0x13263, 0x1326A, 0x13273, 0x132B0, 0x1341D,
    0x134B4, 0x134B5, 0x134B6, 0x136A4, 0x136D0, 0x1394C, 0x13A93, 0x13ADD,
    0x13BF6, 0x13C89, 0x13CC5, 0x13CC7, 0x13CCD, 0x13D4C, 0x13D5F, 0x13D60,
    0x13E36, 0x13EC4, 0x13F67, 0x13F9A, 0x13FA4, 0x13FC0, 0x1400D, 0x14051,
    0x140AA, 0x14221, 0x1426A, 0x1427F, 0x14344, 0x143D4, 0x143F7,
)


# Additional poster regressions cover nearly horizontal bars, shallow
# curves, reflected forms, and cases triggered only between masters.
POSTER = (
    *LEGACY,
    0x130B0, 0x130B6, 0x131BE, 0x131BF, 0x131C0, 0x131C2, 0x133C3, 0x133C5,
    0x1340C, 0x13A2B, 0x13AFD, 0x13BE5, 0x13CEC, 0x13CEE, 0x13D43, 0x13D64,
    0x13FB0, 0x13FB3, 0x13FB6, 0x13FF7, 0x140D6, 0x142B9, 0x1431F, 0x14362,
)


def check_font(path, signs, sizes, *, default_hinting=False, mirrored=False, weights=(100, 400, 800)):
    """Require a real mapped glyph and nonempty grayscale image at every size."""
    face = ft.Face(str(path))
    flags = ft.FT_LOAD_RENDER if default_hinting else ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING
    for cp in signs:
        if not face.get_char_index(cp):
            raise ValueError(f"{path.name} is missing U+{cp:X}")
    if mirrored:
        with TTFont(path, lazy=True) as font:
            gids = {cp: font.getGlyphID(f"u{cp:05X}.m") for cp in signs}
            if any(not gid or gid == face.get_char_index(cp) for cp, gid in gids.items()):
                raise ValueError(f"{path.name} has missing or duplicate mirror mappings")
    if not face.has_multiple_masters:
        weights = (None,)
    failures = []
    for size in sizes:
        face.set_pixel_sizes(0, size)
        for weight in weights:
            if weight is not None:
                face.set_var_design_coords((weight,))
            for cp in signs:
                try:
                    if mirrored:
                        face.load_glyph(gids[cp], flags)
                    else:
                        face.load_char(cp, flags)
                except ft.FT_Exception as error:
                    failures.append((cp, size, weight, str(error)))
                    continue
                bitmap = face.glyph.bitmap
                # Read the rendered rows directly. freetype-py's buffer property
                # constructs a Python list of every pixel for every glyph.
                if (not bitmap.width or not bitmap.rows or bitmap.pitch < bitmap.width
                        or bitmap.pixel_mode != ft.FT_PIXEL_MODE_GRAY or not bitmap._FT_Bitmap.buffer
                        or not any(string_at(bitmap._FT_Bitmap.buffer, bitmap.pitch * bitmap.rows))):
                    failures.append((cp, size, weight, "empty or invalid bitmap"))
    if failures:
        total = len({cp for cp, _, _, _ in failures})
        first = ", ".join(f"U+{cp:X} at {size} ppem ({weight or 'static'}) {error}"
                          for cp, size, weight, error in failures[:3])
        raise ValueError(f"{path.name} failed {len(failures)} renders of {total} signs. {first}")
    instances = ", ".join(map(str, weights)) if face.has_multiple_masters else "static"
    renders = len(signs) * len(sizes) * len(weights)
    print(f"Passed {path.name} ({len(signs):,} signs, {instances}, {renders:,} renders)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, nargs="+")
    parser.add_argument("--mirrored", action="store_true", help="use the reflected glyph IDs")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--poster", action="store_true", help="poster regression signs at all named weights")
    selection.add_argument("--legacy", action="store_true", help="only the 39 FreeType 2.12 regression cases")
    parser.add_argument("--weights", type=int, nargs="+",
                        help="test these specific design weights in variable faces")
    parser.add_argument("--default-hinting", action="store_true", help="use FreeType's default hinting")
    parser.add_argument("--sizes", type=int, nargs="+", default=[256],
                        help="pixel sizes after the font paths (default 256)")
    args = parser.parse_args()
    if min(args.sizes) < 1:
        parser.error("--sizes must be positive")
    weights = args.weights or (tuple(range(100, 801, 100)) if args.poster else (100, 400, 800))
    if min(weights) < 100 or max(weights) > 800:
        parser.error("Weights must be between 100 and 800")
    mode = "default hinting" if args.default_hinting else "unhinted"
    if args.mirrored:
        mode += ", mirrored"
    print("FreeType", ".".join(map(str, ft.version())), "at", *args.sizes, "ppem", mode, flush=True)
    signs = POSTER if args.poster else LEGACY if args.legacy else SIGNS
    failures = []
    for path in args.fonts:
        try:
            check_font(path, signs, args.sizes, weights=weights,
                       default_hinting=args.default_hinting, mirrored=args.mirrored)
        except (ft.FT_Exception, ValueError) as error:
            failures.append(str(error))
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
