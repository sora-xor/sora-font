// Run each sample on one explicit Sora face with Windows' system DWrite.dll.
// Build instructions and the UTF-8 TSV generator are in spacing_directwrite.md.
#include "directwrite.h"
#include <string.h>

// ScriptSample normally exposes one UTF-16 unit. Analyze both units of a
// supplementary script representative, e.g. U+1202D CUNEIFORM SIGN AN.
struct ScriptProbe : ScriptSample {
    const UINT32 length;
    ScriptProbe(const WCHAR *letter, const WCHAR *language, bool rtl)
        : ScriptSample(letter, language, rtl), length(UINT32(wcslen(letter))) {}
    HRESULT STDMETHODCALLTYPE GetTextAtPosition(UINT32 p, const WCHAR **s, UINT32 *n) override {
        *n = p < length ? length - p : 0;
        *s = *n ? sample + p : nullptr;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetTextBeforePosition(UINT32 p, const WCHAR **s, UINT32 *n) override {
        *n = p <= length ? p : 0;
        *s = *n ? sample : nullptr;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetLocaleName(UINT32 p, UINT32 *n, const WCHAR **name) override {
        *n = p < length ? length - p : 0;
        *name = locale;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetNumberSubstitution(UINT32 p, UINT32 *n, IDWriteNumberSubstitution **sub) override {
        *n = p < length ? length - p : 0;
        *sub = nullptr;
        return S_OK;
    }
};

// Save 48 px grayscale coverage from the same glyph IDs and offsets used
// for the 16, 32 and 64 px ClearType checks. No GDI or host text rendering.
static void capture(IDWriteFactory *factory, DWRITE_GLYPH_RUN &run, FILE *out, unsigned row) {
    IDWriteGlyphRunAnalysis *analysis = nullptr;
    CALL(factory->CreateGlyphRunAnalysis(&run, 1, nullptr, DWRITE_RENDERING_MODE_NATURAL_SYMMETRIC,
                                        DWRITE_MEASURING_MODE_NATURAL, 0, 0, &analysis));
    constexpr auto mode = DWRITE_TEXTURE_CLEARTYPE_3x1;
    RECT rect{};
    CALL(analysis->GetAlphaTextureBounds(mode, &rect));
    LONG width = rect.right - rect.left, height = rect.bottom - rect.top;
    if (width <= 0 || width > 4096 || height <= 0 || height > 512) exit(1);
    UINT32 size = 3 * width * height;
    BYTE *alpha = static_cast<BYTE *>(malloc(size));
    if (!alpha) exit(2);
    CALL(analysis->CreateAlphaTexture(mode, &rect, alpha, size));
    analysis->Release();
    fprintf(out, "%u %ld %ld %ld %ld\n", row, rect.left, rect.top, width, height);
    for (UINT32 i = 0; i < size; i += 3)
        alpha[i / 3] = BYTE((alpha[i] + alpha[i + 1] + alpha[i + 2] + 1) / 3);
    if (fwrite(alpha, 1, size / 3, out) != size / 3) exit(2);
    free(alpha);
}

static void render(IDWriteFactory *factory, IDWriteTextAnalyzer *analyzer, const ScriptProbe &script,
                   IDWriteFontFace *face, const WCHAR *text, unsigned row, FILE *proof, const WCHAR *feature) {
    const UINT32 limit = 256, length = UINT32(wcslen(text));
    if (!length || length >= limit) exit(2);
    UINT32 count = 0;
    UINT16 clusters[limit], ids[limit];
    DWRITE_SHAPING_TEXT_PROPERTIES characters[limit]{};
    DWRITE_SHAPING_GLYPH_PROPERTIES glyphs[limit]{};
    FLOAT advances[limit];
    DWRITE_GLYPH_OFFSET offsets[limit];
    // A trailing eighth field enables one feature for the entire run.
    // Seven-column tables keep the original null feature arguments.
    DWRITE_FONT_FEATURE option{};
    if (feature) {
        if (!wcscmp(feature, L"smcp")) option.nameTag = DWRITE_FONT_FEATURE_TAG_SMALL_CAPITALS;
        else if (!wcscmp(feature, L"c2sc")) option.nameTag = DWRITE_FONT_FEATURE_TAG_SMALL_CAPITALS_FROM_CAPITALS;
        else if (!wcscmp(feature, L"tnum")) option.nameTag = DWRITE_FONT_FEATURE_TAG_TABULAR_FIGURES;
        else { fprintf(stderr, "Unknown feature on row %u\n", row); exit(2); }
        option.parameter = 1;
    }
    const DWRITE_TYPOGRAPHIC_FEATURES options{&option, 1};
    const DWRITE_TYPOGRAPHIC_FEATURES *range = &options;
    auto features = feature ? &range : nullptr;
    const UINT32 *lengths = feature ? &length : nullptr;
    const UINT32 ranges = feature ? 1 : 0;
    CALL(analyzer->GetGlyphs(text, length, face, FALSE, script.rtl, &script.script, script.locale,
                             nullptr, features, lengths, ranges, limit, clusters, characters, ids, glyphs, &count));
    CALL(analyzer->GetGlyphPlacements(text, clusters, characters, length, ids, glyphs, count,
                                      face, 1000, FALSE, script.rtl, &script.script, script.locale,
                                      features, lengths, ranges, advances, offsets));
    DWRITE_FONT_METRICS metrics{};
    face->GetMetrics(&metrics);
    if (!count || metrics.designUnitsPerEm != 1000 || face->GetSimulations() != DWRITE_FONT_SIMULATIONS_NONE)
        exit(1);
    printf("%u\t%u\t%u\t%u", row, unsigned(script.script.script), metrics.ascent, metrics.descent);
    for (UINT32 i = 0; i < count; ++i) {
        if (!ids[i]) { fprintf(stderr, "Missing glyph on row %u\n", row); exit(1); }
        printf("\t%u,%.3f,%.3f,%.3f", ids[i], advances[i], offsets[i].advanceOffset, offsets[i].ascenderOffset);
    }
    for (int px = 16; px <= 64; px += 16) {
        if (px == 48 && !proof) continue;
        FLOAT scaled[limit];
        DWRITE_GLYPH_OFFSET delta[limit];
        for (UINT32 i = 0; i < count; ++i) {
            scaled[i] = advances[i] * px / 1000;
            delta[i].advanceOffset = offsets[i].advanceOffset * px / 1000;
            delta[i].ascenderOffset = offsets[i].ascenderOffset * px / 1000;
        }
        DWRITE_GLYPH_RUN run{face, FLOAT(px), count, ids, scaled, delta, FALSE, UINT32(script.rtl)};
        if (px == 48) capture(factory, run, proof, row);
        else rasterize(factory, run, metrics);
    }
    printf("\n");
}

int wmain(int argc, WCHAR **argv) {
    if (argc != 3) { fprintf(stderr, "Usage: spacing.exe samples.tsv proof.bin\n"); return 2; }
    FILE *input = _wfopen(argv[1], L"rb"), *proof = _wfopen(argv[2], L"wb");
    if (!input || !proof) return 2;
    IDWriteFactory *factory = createFactory(false);
    WCHAR dll[1024];
    if (!GetModuleFileNameW(GetModuleHandleW(L"dwrite.dll"), dll, 1024)) return 2;
    fprintf(stderr, "Loaded %ls\n", dll);
    IDWriteTextAnalyzer *analyzer = nullptr;
    CALL(factory->CreateTextAnalyzer(&analyzer));
    IDWriteFontFace *face = nullptr;
    WCHAR previous[1024]{};
    char line[4096];
    int previousWeight = -1;
    unsigned runs = 0, captures = 0, faces = 0;
    while (fgets(line, sizeof(line), input)) {
        line[strcspn(line, "\r\n")] = 0;
        WCHAR row[2048], *field[7]{row};
        if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, line, -1, row, 2048)) return 2;
        for (int i = 1; i < 7; ++i) {
            WCHAR *tab = wcschr(field[i - 1], L'\t');
            if (!tab) return 2;
            *tab = 0;
            field[i] = tab + 1;
        }
        int weight = _wtoi(field[1]);
        if (weight != previousWeight || wcscmp(previous, field[0])) {
            WCHAR path[1024];
            DWORD len = GetFullPathNameW(field[0], 1024, path, nullptr);
            if (!len || len >= 1024) return 2;
            if (face) face->Release();
            face = openFace(factory, path, weight, weight != 0);
            wcscpy(previous, field[0]);
            previousWeight = weight;
            ++faces;
        }
        ScriptProbe script(field[2], *field[3] ? field[3] : nullptr, _wtoi(field[4]) != 0);
        CALL(analyzer->AnalyzeScript(&script, 0, script.length, &script));
        bool save = _wtoi(field[5]) != 0;
        WCHAR *feature = wcschr(field[6], L'\t');
        if (feature) *feature++ = 0;
        render(factory, analyzer, script, face, field[6], ++runs, save ? proof : nullptr, feature);
        captures += save;
    }
    if (face) face->Release();
    analyzer->Release();
    factory->Release();
    if (ferror(input) || fclose(input) || fclose(proof) || fflush(stdout)) return 2;
    fprintf(stderr, "%u faces, %u shaped runs, %u checked textures, %u captured proofs\n",
            faces, runs, 3 * runs, captures);
    return runs ? 0 : 1;
}
