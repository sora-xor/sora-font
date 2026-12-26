"""Render a Sora Egyptian sign to transparent PNG, including on older FreeType."""

import argparse
from ctypes import POINTER, byref, c_long, c_ubyte, cast, string_at
from pathlib import Path
from typing import NamedTuple

import freetype as ft

RASTER_OVERFLOW = 0x62


class Mask(NamedTuple):
    """Eight-bit coverage in top-down rows, with pixel bearings from the origin."""

    left: int
    top: int
    width: int
    height: int
    pixels: bytes


def _strips(outline):
    """Clip the same 26.6 outline to adjacent vertical strips, without rescaling."""
    box = outline.get_cbox()
    left, bottom = box.xMin // 64, box.yMin // 64
    right, top = -(-box.xMax // 64), -(-box.yMax // 64)
    width, height = right - left, top - bottom
    if width <= 0 or height <= 0 or width * height > 64 * 1024 * 1024:
        raise ValueError("Expected a nonempty glyph of at most 64 megapixels")
    # FreeType splits tall bitmaps into horizontal bands internally. A single
    # scanline can still exceed the old raster pool, so limit its width too.
    image = (c_ubyte * (width * height))()
    raw = byref(outline._FT_Outline)
    for x in range(0, width, 128):
        buffer = cast(byref(image, x), POINTER(c_ubyte))
        target = ft.FT_Bitmap(height, min(128, width - x), width, buffer,
                              256, ft.FT_PIXEL_MODE_GRAY)
        dx, dy = -64 * (left + x), -64 * bottom
        ft.FT_Outline_Translate(raw, c_long(dx), c_long(dy))
        try:
            error = ft.FT_Outline_Get_Bitmap(ft.get_handle(), raw, byref(target))
            if error:
                raise ft.FT_Exception(error)
        finally:
            ft.FT_Outline_Translate(raw, c_long(-dx), c_long(-dy))
    return Mask(left, top, width, height, bytes(image))


def rasterize(face, glyph_id):
    """Render a shaped glyph ID at the face's current size and weight."""
    if not 0 < glyph_id < face.num_glyphs:
        raise ValueError("Missing or invalid glyph")
    face.load_glyph(glyph_id, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    try:
        face.glyph.render(ft.FT_RENDER_MODE_NORMAL)
    except ft.FT_Exception as error:
        # Some builds include a module identifier in the upper bits.
        if (error.errcode & 0xFF) != RASTER_OVERFLOW:
            raise
        # A failed render may have changed the glyph slot's origin.
        face.load_glyph(glyph_id, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
        return _strips(face.glyph.outline)
    bitmap = face.glyph.bitmap
    if bitmap.width != bitmap.pitch or bitmap.pixel_mode != ft.FT_PIXEL_MODE_GRAY:
        raise ValueError("Expected a packed grayscale bitmap")
    pixels = string_at(bitmap._FT_Bitmap.buffer, bitmap.width * bitmap.rows)
    return Mask(face.glyph.bitmap_left, face.glyph.bitmap_top, bitmap.width, bitmap.rows, pixels)


def main():
    from egyptian_typeset import default_font
    from PIL import Image

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sign", help="One Egyptian sign, for example 𓄶")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output PNG file")
    parser.add_argument("--italic", action="store_true")
    parser.add_argument("--weight", type=int, default=400)
    parser.add_argument("--size", type=int, default=1024, help="Pixels per em")
    args = parser.parse_args()
    if len(args.sign) != 1 or not (0x13000 <= ord(args.sign) <= 0x1342F
                                   or 0x13460 <= ord(args.sign) <= 0x143FA):
        parser.error("Expected one basic or Extended-A sign. Use egyptian_typeset.py for groups.")
    if not (1 <= args.size <= 4096 and 100 <= args.weight <= 800):
        parser.error("Size must be 1–4096 and weight must be 100–800")
    if args.output.suffix.lower() != ".png":
        parser.error("Choose a .png destination")
    try:
        path = default_font(args.italic)
        if args.output.exists() and args.output.samefile(path):
            parser.error("The output cannot be the input font")
        face = ft.Face(str(path))
        face.set_pixel_sizes(0, args.size)
        face.set_var_design_coords((args.weight,))
        mask = rasterize(face, face.get_char_index(ord(args.sign)))
        if not any(mask.pixels):
            parser.error("The sign has no visible pixels. Increase --size.")
        image = Image.new("LA", (mask.width, mask.height))
        image.putalpha(Image.frombytes("L", image.size, mask.pixels))
        image.save(args.output)
    except (ValueError, OSError, ft.FT_Exception) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
