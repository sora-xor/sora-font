// Exercise an explicit font face. No font installation or fallback is allowed.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <dwrite_3.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <wchar.h>

static void verify(HRESULT result, const char *method) {
    if (FAILED(result)) {
        fprintf(stderr, "ERROR 0x%08lx calling %s\n", static_cast<unsigned long>(result), method);
        exit(2);
    }
}
#define CALL(method) verify((method), #method)

// Ask DirectWrite for the script number instead of assuming that
// its internal identifier is constant across versions of Windows.
struct ScriptSample : IDWriteTextAnalysisSource, IDWriteTextAnalysisSink {
    const WCHAR *sample;
    const WCHAR *locale;
    const bool rtl;
    ScriptSample(const WCHAR *letter, const WCHAR *language, bool rightToLeft)
        : sample(letter), locale(language), rtl(rightToLeft) {}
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
        *s = *n ? sample : nullptr;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetTextBeforePosition(UINT32 p, const WCHAR **s, UINT32 *n) override {
        return GetTextAtPosition(p == 1 ? 0 : 1, s, n);
    }
    DWRITE_READING_DIRECTION STDMETHODCALLTYPE GetParagraphReadingDirection() override {
        return rtl ? DWRITE_READING_DIRECTION_RIGHT_TO_LEFT : DWRITE_READING_DIRECTION_LEFT_TO_RIGHT;
    }
    HRESULT STDMETHODCALLTYPE GetLocaleName(UINT32 p, UINT32 *n, const WCHAR **name) override {
        *n = p ? 0 : 1;
        *name = locale;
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

static IDWriteFontFace *openFace(IDWriteFactory *factory, const WCHAR *filename, int weight, bool variable) {
    IDWriteFontFile *file = nullptr;
    CALL(factory->CreateFontFileReference(filename, nullptr, &file));
    IDWriteFontFace *face = nullptr;
    if (variable) {
        IDWriteFactory6 *factory6 = nullptr;
        CALL(factory->QueryInterface(__uuidof(IDWriteFactory6), reinterpret_cast<void **>(&factory6)));
        DWRITE_FONT_AXIS_VALUE axis{DWRITE_FONT_AXIS_TAG_WEIGHT, static_cast<FLOAT>(weight)};
        IDWriteFontFaceReference1 *reference = nullptr;
        CALL(factory6->CreateFontFaceReference(file, 0, DWRITE_FONT_SIMULATIONS_NONE, &axis, 1, &reference));
        IDWriteFontFace5 *instance = nullptr;
        CALL(reference->CreateFontFace(&instance));
        if (!instance->HasVariations()) { fprintf(stderr, "No weight axis\n"); exit(2); }
        face = instance;
        reference->Release();
        factory6->Release();
    } else {
        BOOL supported;
        DWRITE_FONT_FILE_TYPE type;
        DWRITE_FONT_FACE_TYPE faceType;
        UINT32 count;
        CALL(file->Analyze(&supported, &type, &faceType, &count));
        if (!supported || count != 1) {
            printf("ERROR unsupported static font\n");
            exit(2);
        }
        CALL(factory->CreateFontFace(faceType, 1, &file, 0, DWRITE_FONT_SIMULATIONS_NONE, &face));
    }
    file->Release();
    return face;
}

// Load the system DLL unless the caller explicitly chose the packaged
// DWriteCore.dll next to this executable. Use an absolute path in both cases.
static IDWriteFactory *createFactory(bool core) {
    WCHAR dll[1024];
    DWORD size = core ? GetModuleFileNameW(nullptr, dll, 1024) : GetSystemDirectoryW(dll, 1024);
    if (!size || size > 1000) exit(2);
    if (core) {
        while (size && dll[size - 1] != L'\\') --size;
        if (!size) exit(2);
        --size;
    }
    swprintf(dll + size, 1024 - size, L"\\%ls", core ? L"DWriteCore.dll" : L"dwrite.dll");
    const char *entry = core ? "DWriteCoreCreateFactory" : "DWriteCreateFactory";
    HMODULE module = LoadLibraryExW(dll, nullptr, LOAD_WITH_ALTERED_SEARCH_PATH);
    auto create = module ? reinterpret_cast<decltype(&DWriteCreateFactory)>(GetProcAddress(module, entry)) : nullptr;
    if (!create) {
        printf("ERROR cannot load %s (Windows error %lu)\n", entry, GetLastError());
        exit(2);
    }
    fprintf(stderr, "Using %s\n", entry);
    IDWriteFactory *factory = nullptr;
    CALL(create(DWRITE_FACTORY_TYPE_ISOLATED, __uuidof(IDWriteFactory), reinterpret_cast<IUnknown **>(&factory)));
    return factory;
}

// Exercise the Windows rasterizer as well as the text analyzer. Inspect
// the nonzero alpha samples, since texture bounds can include empty pixels.
static unsigned currentRow = 0;
static bool writeImage = false;
static void rasterize(IDWriteFactory *factory, const DWRITE_GLYPH_RUN &run,
                      const DWRITE_FONT_METRICS &metrics) {
    IDWriteGlyphRunAnalysis *analysis = nullptr;
    CALL(factory->CreateGlyphRunAnalysis(&run, 1, nullptr, DWRITE_RENDERING_MODE_NATURAL_SYMMETRIC,
                                        DWRITE_MEASURING_MODE_NATURAL, 0, 0, &analysis));
    constexpr auto mode = DWRITE_TEXTURE_CLEARTYPE_3x1;
    RECT rect{};
    CALL(analysis->GetAlphaTextureBounds(mode, &rect));
    LONG width = rect.right - rect.left, height = rect.bottom - rect.top;
    if (width <= 0 || width > 32768 || height <= 0 || height > 512) {
        fprintf(stderr, "Invalid raster extent %ld x %ld\n", width, height);
        exit(1);
    }
    UINT32 bytes = 3 * width * height;
    BYTE *alpha = static_cast<BYTE *>(malloc(bytes));
    if (!alpha) exit(2);
    CALL(analysis->CreateAlphaTexture(mode, &rect, alpha, bytes));
    analysis->Release();
    bool visible = false;
    int maxY=-1000,minY=1000;
    unsigned long long hash=14695981039346656037ULL;

    for (UINT32 i = 0; i < bytes; ++i) {
        hash ^= alpha[i]; hash *= 1099511628211ULL;
        if (!alpha[i]) continue;
        visible = true;
        int y = rect.top + int(i) / (3 * width);
        if(y>maxY)maxY=y;
        if(y<minY)minY=y;
    }
    printf("\t%d,%ld,%ld,%d,%d,%llx",int(run.fontEmSize),width,height,minY,maxY,hash);
    if(writeImage && run.fontEmSize==64){
        char output[128];
        snprintf(output,sizeof(output),"images/%06u.pgm",currentRow);
        FILE *fp=fopen(output,"wb");if(!fp)exit(2);
        fprintf(fp,"P5\n%ld %ld\n255\n",width,height);
        for(UINT32 i=0;i<bytes;i+=3) fputc(255-(alpha[i]+alpha[i+1]+alpha[i+2]+1)/3,fp);
        fclose(fp);
    }
    free(alpha);
    if (!visible) { fprintf(stderr, "Blank DirectWrite raster\n"); exit(1); }
}

// Each input line consists of one run in the requested script. Print the physical glyph
// positions at a 1000-unit em so the results can be compared across engines.
static void shape(IDWriteFactory *factory, IDWriteTextAnalyzer *analyzer, const ScriptSample &language,
                  IDWriteFontFace *face, const WCHAR *text) {
    constexpr UINT32 limit = 128;
    UINT32 length = static_cast<UINT32>(wcslen(text));
    if (length == 0 || length >= limit) exit(2);
    UINT32 count = 0;
    UINT16 clusters[limit], ids[limit];
    DWRITE_SHAPING_TEXT_PROPERTIES characters[limit]{};
    DWRITE_SHAPING_GLYPH_PROPERTIES glyphs[limit]{};
    FLOAT advances[limit];
    DWRITE_GLYPH_OFFSET offsets[limit];
    CALL(analyzer->GetGlyphs(text, length, face, FALSE, language.rtl, &language.script, language.locale, nullptr,
                             nullptr, nullptr, 0, limit, clusters, characters, ids, glyphs, &count));
    CALL(analyzer->GetGlyphPlacements(text, clusters, characters, length, ids, glyphs, count,
                                      face, 1000, FALSE, language.rtl, &language.script, language.locale, nullptr,
                                      nullptr, 0, advances, offsets));
    DWRITE_FONT_METRICS metrics{};
    face->GetMetrics(&metrics);
    if (metrics.designUnitsPerEm != 1000 || count == 0) exit(1);
    printf("%d", metrics.ascent + metrics.descent + metrics.lineGap);
    FLOAT width = 0;
    for (UINT32 i = 0; i < count; ++i) width += advances[i];
    printf(" %.3f", width);
    FLOAT x = 0;
    for (UINT32 i = 0; i < count; ++i) {
        if (!ids[i]) { fprintf(stderr, "Missing character\n"); exit(1); }
        // RTL runs advance from the right edge and positive offsets point left.
        // Return glyph origins measured from the left edge in either direction.
        FLOAT origin = x + offsets[i].advanceOffset;
        if (language.rtl) origin = width - origin - advances[i];
        printf(" %u,%.3f,%.3f", ids[i], origin, offsets[i].ascenderOffset);
        printf(",%.3f", advances[i]);
        x += advances[i];
    }
    for (int px = 16; px <= 64; px *= 2) {
        FLOAT scaled[limit];
        DWRITE_GLYPH_OFFSET delta[limit];
        for (UINT32 i = 0; i < count; ++i) {
            scaled[i] = advances[i] * px / 1000;
            delta[i].advanceOffset = offsets[i].advanceOffset * px / 1000;
            delta[i].ascenderOffset = offsets[i].ascenderOffset * px / 1000;
        }
        DWRITE_GLYPH_RUN run{face, FLOAT(px), count, ids, scaled, delta, FALSE, UINT32(language.rtl)};
        rasterize(factory, run, metrics);
    }
}

int wmain(int argc, WCHAR **argv) {
    bool core = argc == 3 && wcscmp(argv[1], L"--dwritecore") == 0;
    if (!core && argc != 2) {
        fprintf(stderr, "Usage: %ls [--dwritecore] INPUT.tsv\n", argv[0]);
        return 2;
    }
    FILE *input = _wfopen(argv[argc-1], L"rb");
    if (!input) return 2;
    IDWriteFactory *factory = createFactory(core);
    IDWriteTextAnalyzer *analyzer = nullptr;
    CALL(factory->CreateTextAnalyzer(&analyzer));
    ScriptSample ar(L"ب", L"ar-SA", true);
    ScriptSample dv(L"ހ", L"dv-MV", true);
    ScriptSample en(L"A", L"en-US", false);
    ScriptSample num(L"ب", L"ar-SA", false);
    ScriptSample* samples[]={&ar,&dv,&en,&num};
    for(auto* lang:samples) CALL(analyzer->AnalyzeScript(lang,0,1,lang));
    IDWriteFontFace *face = nullptr;
    WCHAR previous[1024]{};
    char line[4096];
    int previousWeight = -1;
    unsigned runs = 0;
    while (fgets(line, sizeof(line), input)) {
        line[strcspn(line, "\r\n")] = 0;
        WCHAR row[2048];
        if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, line, -1, row, 2048)) return 2;
        WCHAR *axis = wcschr(row, L'\t');
        if (!axis) return 2;
        *axis++ = 0;
        WCHAR *text = wcschr(axis, L'\t');
        if (!text) return 2;
        *text++ = 0;
        int weight = _wtoi(axis);
        if (weight != previousWeight || wcscmp(previous, row)) {
            WCHAR path[1024];
            DWORD len = GetFullPathNameW(row, 1024, path, nullptr);
            if (!len || len >= 1024) return 2;
            if (face) face->Release();
            face = openFace(factory, path, weight, weight != 0);
            wcscpy(previous, row);
            previousWeight = weight;
        }
        unsigned index=text[0]-'0';
        if(index>3||text[2]!='\t') return 2;
        writeImage = text[1]=='P';
        currentRow=runs;
        shape(factory, analyzer,*samples[index],face,text+3);
        printf("\n");
        ++runs;
    }
    if (face) face->Release();
    analyzer->Release();
    factory->Release();
    fclose(input);
    fprintf(stderr, "Shaped %u runs, rasterized %u samples\n", runs, 3 * runs);
    return runs ? 0 : 1;
}
