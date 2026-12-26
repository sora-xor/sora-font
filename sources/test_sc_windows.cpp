// Test the two Sora SC variable TTFs through a private DirectWrite collection.
// Run in a VS 2022 Developer Command Prompt with a Windows SDK at the repo root.
//   cl /nologo /std:c++17 /O2 /MT /Fe:sc-check.exe sources\test_sc_windows.cpp
//   sc-check.exe fonts\variable
// Optionally place the matching Windows App SDK DWriteCore.dll alongside the
// test executable and append --core to use that engine. No fonts are installed.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <dwrite_3.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>

static void require(bool ok, const char *message) {
    if (!ok) { fprintf(stderr, "FAIL %s\n", message); exit(1); }
}
#define CALL(expr) do { HRESULT checked = (expr); if (FAILED(checked)) { \
    fprintf(stderr, "FAIL 0x%08lx %s\n", (unsigned long)checked, #expr); exit(2); } } while (0)

static UINT32 raster(IDWriteFactory *factory, IDWriteFontFace *face, UINT16 gid) {
    // Rasterize each glyph separately so ink from a neighbor cannot hide a blank.
    DWRITE_GLYPH_RUN one{face, 64, 1, &gid, nullptr, nullptr, FALSE, 0};
    IDWriteGlyphRunAnalysis *analysis = nullptr;
    CALL(factory->CreateGlyphRunAnalysis(&one, 1, nullptr, DWRITE_RENDERING_MODE_ALIASED,
        DWRITE_MEASURING_MODE_NATURAL, 0, 0, &analysis));
    RECT bounds{};
    CALL(analysis->GetAlphaTextureBounds(DWRITE_TEXTURE_ALIASED_1x1, &bounds));
    LONG w = bounds.right - bounds.left, h = bounds.bottom - bounds.top;
    require(w > 0 && h > 0 && w <= 128 && h <= 128, "invalid ink bounds");
    BYTE alpha[128 * 128]{};
    CALL(analysis->CreateAlphaTexture(DWRITE_TEXTURE_ALIASED_1x1, &bounds, alpha, w * h));
    UINT32 ink = 0;
    for (LONG j = 0; j < w * h; ++j) ink += alpha[j] != 0;
    require(ink > 0, "blank raster");
    analysis->Release();
    return ink;
}

// Require the base CJK and Extension A blocks, and count all mapped Han.
static void coverage(IDWriteFactory *factory, IDWriteFontFace *face) {
    UINT32 total = 0;
    for (UINT32 start = 0x3400; start < 0x34000; start += 256) {
        if (start >= 0xa000 && start < 0xf900) continue;
        if (start >= 0xfb00 && start < 0x20000) continue;
        UINT32 codes[256];
        UINT16 ids[256];
        for (UINT32 i = 0; i < 256; ++i) codes[i] = start + i;
        CALL(face->GetGlyphIndices(codes, 256, ids));
        for (UINT32 i = 0; i < 256; ++i) {
            if (codes[i] >= 0x4dc0 && codes[i] < 0x4e00) continue;
            if (codes[i] < 0xa000) require(ids[i] != 0, "missing base Han or extension A");
            if (ids[i]) {
                raster(factory, face, ids[i]);
                ++total;
            }
        }
    }
    printf("%u Han rasterized ", total);
    require(total >= 34184, "incomplete Chinese coverage");
}

// Obtain the current engine's Latin script ID for explicit Pinyin analysis.
struct LatinScript : IDWriteTextAnalysisSource, IDWriteTextAnalysisSink {
    DWRITE_SCRIPT_ANALYSIS script{};
    ULONG refs = 1;
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid, void **out) override {
        if (iid == __uuidof(IUnknown) || iid == __uuidof(IDWriteTextAnalysisSource))
            *out = static_cast<IDWriteTextAnalysisSource *>(this);
        else if (iid == __uuidof(IDWriteTextAnalysisSink))
            *out = static_cast<IDWriteTextAnalysisSink *>(this);
        else { *out = nullptr; return E_NOINTERFACE; }
        AddRef();
        return S_OK;
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return ++refs; }
    ULONG STDMETHODCALLTYPE Release() override { return --refs; }
    HRESULT STDMETHODCALLTYPE GetTextAtPosition(UINT32 p, const WCHAR **s, UINT32 *n) override {
        *n = p ? 0 : 1;
        *s = *n ? L"a" : nullptr;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetTextBeforePosition(UINT32 p, const WCHAR **s, UINT32 *n) override {
        return GetTextAtPosition(p == 1 ? 0 : 1, s, n);
    }
    DWRITE_READING_DIRECTION STDMETHODCALLTYPE GetParagraphReadingDirection() override {
        return DWRITE_READING_DIRECTION_LEFT_TO_RIGHT;
    }
    HRESULT STDMETHODCALLTYPE GetLocaleName(UINT32 p, UINT32 *n, const WCHAR **name) override {
        *n = p ? 0 : 1;
        *name = L"zh-CN";
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetNumberSubstitution(UINT32 p, UINT32 *n, IDWriteNumberSubstitution **s) override {
        *n = p ? 0 : 1;
        *s = nullptr;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE SetScriptAnalysis(UINT32, UINT32, const DWRITE_SCRIPT_ANALYSIS *value) override {
        script = *value;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE SetLineBreakpoints(UINT32, UINT32, const DWRITE_LINE_BREAKPOINT *) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE SetBidiLevel(UINT32, UINT32, UINT8, UINT8) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE SetNumberSubstitution(UINT32, UINT32, IDWriteNumberSubstitution *) override { return E_NOTIMPL; }
};

struct Placement {
    UINT16 ids[32]{};
    FLOAT advances[32]{};
    DWRITE_GLYPH_OFFSET offsets[32]{};
    UINT32 count = 0;
};

static Placement shape(IDWriteTextAnalyzer *analyzer, IDWriteFontFace *face,
                       DWRITE_SCRIPT_ANALYSIS script, const WCHAR *text) {
    Placement result;
    UINT32 length = static_cast<UINT32>(wcslen(text));
    require(length && length < 32, "invalid Pinyin text");
    UINT16 clusters[32];
    DWRITE_SHAPING_TEXT_PROPERTIES chars[32]{};
    DWRITE_SHAPING_GLYPH_PROPERTIES glyphs[32]{};
    CALL(analyzer->GetGlyphs(text, length, face, FALSE, FALSE, &script, L"zh-CN", nullptr,
                              nullptr, nullptr, 0, 32, clusters, chars, result.ids, glyphs, &result.count));
    require(result.count > 0, "empty Pinyin shaping");
    CALL(analyzer->GetGlyphPlacements(text, clusters, chars, length, result.ids, glyphs, result.count,
                                       face, 1000, FALSE, FALSE, &script, L"zh-CN", nullptr,
                                       nullptr, 0, result.advances, result.offsets));
    for (UINT32 i = 0; i < result.count; ++i)
        require(result.ids[i] != 0, "missing Pinyin glyph");
    return result;
}

// DirectWrite may compose a sequence or position separate glyphs. Check
// the resulting advance and ink position without requiring the same IDs.
static FLOAT accentSize(const Placement &run, IDWriteFontFace *face) {
    DWRITE_GLYPH_METRICS m[32]{};
    CALL(face->GetDesignGlyphMetrics(run.ids, run.count, m, FALSE));
    FLOAT width = run.advances[0];
    require(width > 0, "missing Pinyin base advance");
    for (UINT32 i = 1; i < run.count; ++i) {
        FLOAT ink = static_cast<FLOAT>(m[i].advanceWidth) - m[i].leftSideBearing - m[i].rightSideBearing;
        FLOAT center = width + run.offsets[i].advanceOffset + m[i].leftSideBearing + ink / 2;
        if (run.advances[i] != 0 || center < .10f * width || center > .90f * width) {
            fprintf(stderr, "Pinyin glyph %u, base width %.2f, mark center %.2f, advance %.2f\n",
                    run.ids[i], width, center, run.advances[i]);
            require(false, "misplaced Pinyin mark");
        }
    }
    return width;
}

static void accents(IDWriteTextAnalyzer *analyzer, IDWriteFontFace *face, DWRITE_SCRIPT_ANALYSIS script) {
    const WCHAR *forms[][2] = {
        {L"\u01d0", L"i\u030c"}, {L"\u01ce", L"a\u030c"}, {L"\u00e8", L"e\u0300"},
        {L"\u01d5", L"U\u0308\u0304"}, {L"\u01d7", L"U\u0308\u0301"},
        {L"\u01da", L"u\u0308\u030c"}, {L"\u01dc", L"u\u0308\u0300"},
        {L"\u1e3f", L"m\u0301"}, {L"\u0144", L"n\u0301"},
        {L"\u0148", L"n\u030c"}, {L"\u01f9", L"n\u0300"},
    };
    for (auto &pair : forms) {
        auto a = shape(analyzer, face, script, pair[0]);
        auto b = shape(analyzer, face, script, pair[1]);
        FLOAT delta = accentSize(a, face) - accentSize(b, face);
        require(delta >= -1 && delta <= 1, "Pinyin advance differs between NFC and NFD");
    }
    // These syllabic nasals have no precomposed Unicode character.
    const WCHAR *nasals[] = {L"m\u0304", L"M\u0304", L"m\u030c", L"n\u0304", L"N\u0304"};
    for (auto text : nasals) {
        auto run = shape(analyzer, face, script, text);
        accentSize(run, face);
        if (run.count == 2) {
            DWRITE_GLYPH_METRICS m[2]{};
            CALL(face->GetDesignGlyphMetrics(run.ids, 2, m, FALSE));
            FLOAT top = run.offsets[0].ascenderOffset + m[0].verticalOriginY - m[0].topSideBearing;
            FLOAT bottom = run.offsets[1].ascenderOffset + m[1].verticalOriginY
                           - m[1].advanceHeight + m[1].bottomSideBearing;
            require(bottom > top, "Pinyin tone overlaps base");
        }
    }
}

struct Result {
    UINT32 count = 0, pixels = 0;
};

// Record actual layout runs. A successful font lookup cannot rule out fallback.
struct Probe : IDWriteTextRenderer {
    IDWriteFactory *factory;
    IDWriteFontFile *file;
    IDWriteTextAnalyzer *analyzer;
    DWRITE_SCRIPT_ANALYSIS script;
    bool checkAccents = false;
    DWRITE_FONT_WEIGHT weight;
    DWRITE_FONT_STYLE style;
    bool fullWidth = false;
    bool checkCoverage = false;
    ULONG refs = 1;
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid, void **out) override {
        *out = nullptr;
        if (iid != __uuidof(IUnknown) && iid != __uuidof(IDWritePixelSnapping)
                && iid != __uuidof(IDWriteTextRenderer)) return E_NOINTERFACE;
        *out = static_cast<IDWriteTextRenderer *>(this);
        AddRef();
        return S_OK;
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return ++refs; }
    ULONG STDMETHODCALLTYPE Release() override { return --refs; }
    HRESULT STDMETHODCALLTYPE IsPixelSnappingDisabled(void *, BOOL *v) override { *v = TRUE; return S_OK; }
    HRESULT STDMETHODCALLTYPE GetPixelsPerDip(void *, FLOAT *v) override { *v = 1; return S_OK; }
    HRESULT STDMETHODCALLTYPE GetCurrentTransform(void *, DWRITE_MATRIX *v) override {
        *v = {1, 0, 0, 1, 0, 0}; return S_OK;
    }
    HRESULT STDMETHODCALLTYPE DrawUnderline(void *, FLOAT, FLOAT, const DWRITE_UNDERLINE *, IUnknown *) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE DrawStrikethrough(void *, FLOAT, FLOAT, const DWRITE_STRIKETHROUGH *, IUnknown *) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE DrawInlineObject(void *, FLOAT, FLOAT, IDWriteInlineObject *, BOOL, BOOL, IUnknown *) override { return E_NOTIMPL; }

    HRESULT STDMETHODCALLTYPE DrawGlyphRun(void *context, FLOAT, FLOAT, DWRITE_MEASURING_MODE,
            const DWRITE_GLYPH_RUN *run, const DWRITE_GLYPH_RUN_DESCRIPTION *, IUnknown *) override {
        auto &out = *static_cast<Result *>(context);
        IDWriteFontFace5 *face = nullptr;
        CALL(run->fontFace->QueryInterface(IID_PPV_ARGS(&face)));
        require(face->GetSimulations() == DWRITE_FONT_SIMULATIONS_NONE, "synthetic face");
        require(face->GetWeight() == weight && face->GetStyle() == style, "wrong weight or style");
        require(face->HasVariations(), "expected a variable font");
        IDWriteFontFile *actual = nullptr;
        UINT32 files = 1, n, m;
        const void *a, *b;
        CALL(face->GetFiles(&files, &actual));
        CALL(actual->GetReferenceKey(&a, &n));
        CALL(file->GetReferenceKey(&b, &m));
        require(n == m && !memcmp(a, b, n), "unexpected font file or fallback");
        actual->Release();
        if (checkAccents) {
            accents(analyzer, face, script);
            checkAccents = false;
        }
        if (checkCoverage) {
            coverage(factory, face);
            checkCoverage = false;
        }
        for (UINT32 i = 0; i < run->glyphCount; ++i) {
            UINT16 gid = run->glyphIndices[i];
            require(gid && out.count < 32, "missing glyph or invalid run length");
            if (fullWidth) require(run->glyphAdvances[i] == 64, "incorrect fullwidth advance");
            ++out.count;
            out.pixels += raster(factory, face, gid);
        }
        face->Release();
        return S_OK;
    }

    Result draw(IDWriteFontCollection *collection, const WCHAR *text, UINT32 expected, bool full = true) {
        fullWidth = full;
        IDWriteTextFormat *format = nullptr;
        CALL(factory->CreateTextFormat(L"Sora SC", collection, weight, style, DWRITE_FONT_STRETCH_NORMAL,
                                       64, L"zh-CN", &format));
        IDWriteTextLayout *layout = nullptr;
        CALL(factory->CreateTextLayout(text, (UINT32)wcslen(text), format, 2048, 256, &layout));
        Result output;
        CALL(layout->Draw(&output, this, 0, 0));
        require(output.count == expected, "unexpected glyph count");
        layout->Release();
        format->Release();
        return output;
    }
};

int wmain(int argc, WCHAR **argv) {
    bool core = argc == 3 && !wcscmp(argv[2], L"--core");
    require(argc == 2 || core, "usage: sc-check.exe DIRECTORY [--core]");
    setvbuf(stdout, nullptr, _IONBF, 0);
    HMODULE dll = LoadLibraryExW(core ? L"DWriteCore.dll" : L"dwrite.dll", nullptr,
        LOAD_LIBRARY_SEARCH_SYSTEM32 | (core ? LOAD_LIBRARY_SEARCH_APPLICATION_DIR : 0));
    auto create = dll ? reinterpret_cast<decltype(&DWriteCreateFactory)>(
        GetProcAddress(dll, core ? "DWriteCoreCreateFactory" : "DWriteCreateFactory")) : nullptr;
    require(create != nullptr, "DirectWrite runtime not found");
    IDWriteFactory5 *factory = nullptr;
    CALL(create(DWRITE_FACTORY_TYPE_ISOLATED, __uuidof(IDWriteFactory5), reinterpret_cast<IUnknown **>(&factory)));
    Probe probe;
    probe.factory = factory;
    CALL(factory->CreateTextAnalyzer(&probe.analyzer));
    LatinScript latinScript;
    CALL(probe.analyzer->AnalyzeScript(&latinScript, 0, 1, &latinScript));
    probe.script = latinScript.script;
    printf("Checking Sora SC with %s\n", core ? "DWriteCore" : "system DirectWrite");
    IDWriteFontSetBuilder1 *builder = nullptr;
    CALL(factory->CreateFontSetBuilder(&builder));
    IDWriteFontFile *files[2]{};
    for (int i = 0; i < 2; ++i) {
        WCHAR name[2048], absolute[2048];
        int size = swprintf(name, 2048, L"%ls\\SoraSC%ls[wght].ttf", argv[1], i ? L"-Italic" : L"");
        require(size > 0 && size < 2048, "invalid path");
        DWORD len = GetFullPathNameW(name, 2048, absolute, nullptr);
        require(len > 0 && len < 2048, "invalid font path");
        CALL(factory->CreateFontFileReference(absolute, nullptr, &files[i]));
        CALL(builder->AddFontFile(files[i]));
    }
    IDWriteFontSet *set = nullptr;
    IDWriteFontCollection1 *collection = nullptr;
    CALL(builder->CreateFontSet(&set));
    CALL(factory->CreateFontCollectionFromFontSet(set, &collection));
    for (int italic = 0; italic < 2; ++italic) {
        UINT32 previous = 0;
        probe.file = files[italic];
        probe.style = italic ? DWRITE_FONT_STYLE_ITALIC : DWRITE_FONT_STYLE_NORMAL;

        for (int weight = 100; weight <= 800; weight += 100) {
            printf("%d %s ", weight, italic ? "Italic" : "Upright");
            probe.weight = (DWRITE_FONT_WEIGHT)weight;
            probe.checkCoverage = weight == 400;
            probe.checkAccents = true;
            auto latin = probe.draw(collection, L"Sora2026", 8, false);
            auto pinyin = probe.draw(collection, L"n\u01d0h\u01ceol\u01dc\u00e8", 8, false);
            auto common = probe.draw(collection, L"\u5929\u7a7a\u8bbe\u8ba1\u7b80\u4f53\u4e2d\u6587\uff0c\u3002\uff01\uff1f", 12);
            auto geometric = probe.draw(collection, L"\u4e00\u4e2d\u65e5\u7530\u51fa\u56de\u53e4\u65e6\u4e32", 9);
            auto rare = probe.draw(collection, L"\U0002b359\U00029f81\U00030c96\U00030aa3\U0002c980"
                                              L"\U0002cb07\U0002c798\U0003130f\U0002c639", 9);
            UINT32 pixels = latin.pixels + pinyin.pixels + common.pixels + geometric.pixels + rare.pixels;
            require(pixels > previous, "weight did not gain ink");
            printf("PASS Pinyin NFC/NFD, %u ink pixels (%u rare)\n", pixels, rare.pixels);
            previous = pixels;
        }
    }
    collection->Release();
    set->Release();
    builder->Release();
    for (auto file : files) file->Release();
    probe.analyzer->Release();
    factory->Release();
    printf("PASS 16 faces, 736 sample rasters, 11 Pinyin normalization pairs and 5 nasal marks per face\n");
    return 0;
}
