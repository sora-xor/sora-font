// Extended diagnostics for nonzero pixels outside nominal typographic bounds.
// Keep the original on-disk DirectWrite inputs, shaping and capture code.
#include "../windows/directwrite.h"

static bool inspect(IDWriteFactory *factory, const DWRITE_GLYPH_RUN &run,
                    const DWRITE_FONT_METRICS &metrics, unsigned row, int glyph) {
    IDWriteGlyphRunAnalysis *analysis = nullptr;
    CALL(factory->CreateGlyphRunAnalysis(&run, 1, nullptr, DWRITE_RENDERING_MODE_NATURAL_SYMMETRIC,
                                        DWRITE_MEASURING_MODE_NATURAL, 0, 0, &analysis));
    constexpr auto mode = DWRITE_TEXTURE_CLEARTYPE_3x1;
    RECT rect{};
    CALL(analysis->GetAlphaTextureBounds(mode, &rect));
    LONG width = rect.right - rect.left, height = rect.bottom - rect.top;
    if (width <= 0 || height <= 0) {
        analysis->Release();
        if (glyph < 0) exit(1);
        return false;
    }
    if (width > 32768 || height > 512) exit(1);
    UINT32 bytes = 3 * width * height;
    BYTE *alpha = static_cast<BYTE *>(malloc(bytes));
    if (!alpha) exit(2);
    CALL(analysis->CreateAlphaTexture(mode, &rect, alpha, bytes));
    analysis->Release();
    const int px = int(run.fontEmSize);
    const int above = (metrics.ascent * px + 999) / 1000;
    const int below = (metrics.descent * px + 999) / 1000;
    const int winAbove = (1760 * px + 999) / 1000;
    const int winBelow = (960 * px + 999) / 1000;
    int minY = 999, maxY = -999, peak = 0, winPeak = 0;
    for (UINT32 i = 0; i < bytes; ++i) {
        if (!alpha[i]) continue;
        int y = rect.top + int(i) / (3 * width);
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
        if ((y < -above || y >= below) && alpha[i] > peak) peak = alpha[i];
        if ((y < -winAbove || y >= winBelow) && alpha[i] > winPeak) winPeak = alpha[i];
    }
    free(alpha);
    if (minY > maxY && glyph < 0) exit(1);
    if (peak) {
        fprintf(stderr, "spill\t%u\t%d\t%d\t%d\t%d\t%d\t%d\n",
                row, px, glyph, minY, maxY, peak, winPeak);
        fflush(stderr);
    }
    return peak != 0;
}

static void diagnose(IDWriteFactory *factory, const DWRITE_GLYPH_RUN &run, const DWRITE_FONT_METRICS &metrics) {
    static unsigned row = 0;
    if (run.fontEmSize == 16) ++row;
    if (!inspect(factory, run, metrics, row, -1)) return;
    for (UINT32 i = 0; i < run.glyphCount; ++i) {
        DWRITE_GLYPH_RUN g{run.fontFace, run.fontEmSize, 1, run.glyphIndices + i,
                           run.glyphAdvances + i, run.glyphOffsets + i, FALSE, run.bidiLevel};
        inspect(factory, g, metrics, row, run.glyphIndices[i]);
    }
}

#define rasterize diagnose
#include "../windows/spacing_directwrite.cpp"
