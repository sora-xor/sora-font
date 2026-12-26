// Run against a private Sora Urdu edition. No registration or fallback.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <dwrite_3.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>

static unsigned failures = 0, faces = 0;

static void check(bool condition, const char *message) {
    if (!condition) {
        printf("FAIL %s\n", message);
        ++failures;
    }
}

static void verify(HRESULT result, const char *method) {
    if (FAILED(result)) {
        printf("ERROR 0x%08lx calling %s\n", static_cast<unsigned long>(result), method);
        exit(2);
    }
}
#define CALL(method) verify((method), #method)

// All probes consist of a single Arabic-script run. Ask the analyzer for
// its script identifier, which can vary between DirectWrite versions.
struct ArabicScript : IDWriteTextAnalysisSource, IDWriteTextAnalysisSink {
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
        *s = *n ? L"م" : nullptr;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetTextBeforePosition(UINT32 p, const WCHAR **s, UINT32 *n) override {
        return GetTextAtPosition(p == 1 ? 0 : 1, s, n);
    }
    DWRITE_READING_DIRECTION STDMETHODCALLTYPE GetParagraphReadingDirection() override {
        return DWRITE_READING_DIRECTION_RIGHT_TO_LEFT;
    }
    HRESULT STDMETHODCALLTYPE GetLocaleName(UINT32 p, UINT32 *n, const WCHAR **name) override {
        *n = p ? 0 : 1;
        *name = L"ur-PK";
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

struct Run {
    static constexpr UINT32 capacity = 64;
    UINT32 count = 0;
    UINT16 cluster[capacity], id[capacity];
    FLOAT advance[capacity], top[capacity], bottom[capacity];
    DWRITE_GLYPH_OFFSET offset[capacity];
    FLOAT high = -10000, low = 10000;
};

// Capture DirectWrite's own antialias coverage without depending on a
// monitor or graphics context. Average the subpixels for a portable proof.
struct Proof {
    static constexpr int width = 1200, height = 768;
    BYTE pixels[height][width][3];
    IDWriteFactory *factory;

    void begin(IDWriteFactory *source) {
        factory = source;
        memset(pixels, 255, sizeof(pixels));
        for (int y = 65; y <= 406; y += 341)
            memset(&pixels[y][32], 218, (width - 64) * 3);
    }

    void draw(IDWriteFontFace *face, Run run, int center, int baseline, FLOAT size, bool rtl) {
        FLOAT advance = 0;
        for (UINT32 i = 0; i < run.count; ++i) {
            run.advance[i] *= size / 1000;
            run.offset[i].advanceOffset *= size / 1000;
            run.offset[i].ascenderOffset *= size / 1000;
            advance += run.advance[i];
        }
        DWRITE_GLYPH_RUN glyphs{face, size, run.count, run.id, run.advance, run.offset,
                                FALSE, static_cast<UINT32>(rtl)};
        IDWriteGlyphRunAnalysis *analysis = nullptr;
        CALL(factory->CreateGlyphRunAnalysis(&glyphs, 1, nullptr, DWRITE_RENDERING_MODE_NATURAL_SYMMETRIC,
            DWRITE_MEASURING_MODE_NATURAL, center + (rtl ? advance : -advance) / 2, baseline, &analysis));
        RECT bounds{};
        const auto mode = DWRITE_TEXTURE_CLEARTYPE_3x1;
        CALL(analysis->GetAlphaTextureBounds(mode, &bounds));
        int w = bounds.right - bounds.left, h = bounds.bottom - bounds.top;
        if (w <= 0 || h <= 0 || bounds.left < 0 || bounds.right > width || bounds.top < 0 || bounds.bottom > height) {
            check(false, "empty or clipped raster");
            analysis->Release();
            return;
        }
        BYTE *alpha = static_cast<BYTE *>(malloc(3 * w * h));
        if (!alpha) exit(2);
        CALL(analysis->CreateAlphaTexture(mode, &bounds, alpha, 3 * w * h));
        analysis->Release();
        bool visible = false;
        for (int i = 0; i < w * h; ++i) {
            const BYTE *a = alpha + 3 * i;
            int coverage = (a[0] + a[1] + a[2]) / 3;
            visible |= coverage > 0;
            BYTE *pixel = pixels[bounds.top + i / w][bounds.left + i % w];
            for (int c = 0; c < 3; ++c) pixel[c] = pixel[c] * (255 - coverage) / 255;
        }
        check(visible, "blank DirectWrite texture");
        free(alpha);
    }

    void label(IDWriteFontFace *face, const char *text, int x, int y) {
        Run run{};
        UINT32 codes[Run::capacity]{};
        for (; run.count < Run::capacity && text[run.count]; ++run.count)
            codes[run.count] = text[run.count];
        CALL(face->GetGlyphIndices(codes, run.count, run.id));
        DWRITE_GLYPH_METRICS metrics[Run::capacity]{};
        CALL(face->GetDesignGlyphMetrics(run.id, run.count, metrics, FALSE));
        for (UINT32 i = 0; i < run.count; ++i) run.advance[i] = metrics[i].advanceWidth;
        draw(face, run, x, y, 16, false);
    }

    void row(IDWriteFontFace *face, int weight, bool italic, const Run *runs) {
        if (weight != 300 && weight != 400 && weight != 600 && weight != 800) return;
        const int centers[] = {293, 490, 690, 865, 1000, 1125};
        if (weight == 400 && !italic) {
            label(face, "Weight / size", 104, 44);
            const char *titles[] = {"Urdu", "Arabic", "Vowels", "Above", "Below", "Kasra"};
            for (int i = 0; i < 6; ++i) label(face, titles[i], centers[i], 44);
        }
        int y = (weight == 300 ? 110 : weight == 400 ? 175 : weight == 600 ? 255 : 360) + (italic ? 341 : 0);
        int size = weight == 300 ? 18 : weight == 400 ? 24 : weight == 600 ? 36 : 48;
        char title[64];
        snprintf(title, sizeof(title), "%d%s / %d px", weight, italic ? " Italic" : "", size);
        label(face, title, 104, y);
        for (int i = 0; i < 6; ++i) draw(face, runs[i], centers[i], y, static_cast<FLOAT>(size), true);
    }

    void save(const WCHAR *format) {
        WCHAR filename[64];
        swprintf(filename, 64, L"SoraUrdu-%ls.bmp", format);
        FILE *stream = _wfopen(filename, L"wb");
        if (!stream) exit(2);
        BITMAPFILEHEADER file{};
        BITMAPINFOHEADER info{};
        file.bfType = 0x4d42;
        file.bfOffBits = sizeof(file) + sizeof(info);
        file.bfSize = file.bfOffBits + sizeof(pixels);
        info.biSize = sizeof(info);
        info.biWidth = width;
        info.biHeight = -height;
        info.biPlanes = 1;
        info.biBitCount = 24;
        if (!fwrite(&file, sizeof(file), 1, stream) || !fwrite(&info, sizeof(info), 1, stream) ||
            !fwrite(pixels, sizeof(pixels), 1, stream) || fclose(stream)) exit(2);
    }
};

struct Probe {
    Proof *proof;
    IDWriteTextAnalyzer *analyzer;
    DWRITE_SCRIPT_ANALYSIS script;

    Run shape(IDWriteFontFace *face, const WCHAR *text, const WCHAR *locale = L"ur-PK") {
        Run run{};
        DWRITE_SHAPING_TEXT_PROPERTIES characters[Run::capacity]{};
        DWRITE_SHAPING_GLYPH_PROPERTIES properties[Run::capacity]{};
        UINT32 length = static_cast<UINT32>(wcslen(text));
        if (length > Run::capacity) exit(2);
        CALL(analyzer->GetGlyphs(text, length, face, FALSE, TRUE, &script, locale, nullptr,
            nullptr, nullptr, 0, Run::capacity, run.cluster, characters, run.id, properties, &run.count));
        // Natural placements at one design unit per DIP for Sora's 1000 UPM.
        CALL(analyzer->GetGlyphPlacements(text, run.cluster, characters, length,
            run.id, properties, run.count, face, 1000, FALSE, TRUE, &script, locale,
            nullptr, nullptr, 0, run.advance, run.offset));
        DWRITE_GLYPH_METRICS metrics[Run::capacity]{};
        CALL(face->GetDesignGlyphMetrics(run.id, run.count, metrics, FALSE));
        char utf8[4 * Run::capacity]{};
        WideCharToMultiByte(CP_UTF8, 0, text, -1, utf8, sizeof(utf8), nullptr, nullptr);
        printf("  %s %s", locale[0] == L'u' ? "ur" : "ar", utf8);
        bool missing = !run.count;
        for (UINT32 i = 0; i < run.count; ++i) {
            const auto &m = metrics[i];
            FLOAT origin = m.verticalOriginY + run.offset[i].ascenderOffset;
            run.top[i] = origin - m.topSideBearing;
            run.bottom[i] = origin - m.advanceHeight + m.bottomSideBearing;
            if (run.top[i] > run.high) run.high = run.top[i];
            if (run.bottom[i] < run.low) run.low = run.bottom[i];
            missing |= !run.id[i] || run.top[i] <= run.bottom[i];
            printf(" %u:%.1f@%.1f,%.1f", run.id[i], run.advance[i],
                   run.offset[i].advanceOffset, run.offset[i].ascenderOffset);
        }
        printf("  ink [%.1f,%.1f]\n", run.low, run.high);
        check(!missing, "missing or blank glyph");
        check(run.low >= -680 && run.high <= 1820, "ink outside the Windows clipping bounds");
        return run;
    }

    void inspect(IDWriteFontFace *face, int weight, bool italic) {
        ++faces;
        DWRITE_FONT_METRICS m{};
        face->GetMetrics(&m);
        check(m.designUnitsPerEm == 1000, "unexpected units per em");
        check(face->GetSimulations() == DWRITE_FONT_SIMULATIONS_NONE, "synthetic face");
        IDWriteFontFace3 *details = nullptr;
        CALL(face->QueryInterface(__uuidof(IDWriteFontFace3), reinterpret_cast<void **>(&details)));
        check(details->GetWeight() == weight, "unexpected weight");
        check(details->GetStyle() == (italic ? DWRITE_FONT_STYLE_ITALIC : DWRITE_FONT_STYLE_NORMAL),
              "unexpected italic style");
        details->Release();

        auto ur = shape(face, L"مسلسل");
        auto ar = shape(face, L"مسلسل", L"ar-SA");
        auto vowelled = shape(face, L"مُسَلْسَل");
        check(ur.count == 5 && ar.count == 5 && vowelled.count == 9, "unexpected cluster size");
        // The two medial seen forms span the descending part of this word.
        if (ur.count == 5 && ar.count == 5) {
            UINT16 right = ur.cluster[1], left = ur.cluster[3];
            check(ur.top[right] - ur.top[left] >= 50, "Urdu joins are level or reversed");
            check(ar.top[ar.cluster[1]] == ar.top[ar.cluster[3]], "Arabic joins should be level");
            check(ur.id[right] != ar.id[ar.cluster[1]], "Urdu and Arabic outlines are identical");
            UINT32 bases = 0;
            for (UINT32 i = 0; i < vowelled.count; ++i) {
                if (vowelled.advance[i] == 0) continue;
                check(bases < ur.count && vowelled.id[i] == ur.id[bases] &&
                      vowelled.advance[i] == ur.advance[bases] &&
                      vowelled.offset[i].ascenderOffset == ur.offset[bases].ascenderOffset,
                      "vowels changed a base or interrupted the cascade");
                ++bases;
            }
            check(bases == 5, "expected four zero-advance vowels");
        }

        // These particular clusters have disjoint vertical ink bands.
        auto below = shape(face, L"پِ");
        if (below.count == 2) {
            int mark = below.advance[0] == 0 ? 0 : 1;
            check(below.advance[mark] == 0 && below.top[mark] < below.bottom[1 - mark],
                  "kasra overlaps peh or adds width");
        } else check(false, "missing kasra");
        auto stack = shape(face, L"پَّ");
        int marks[2]{}, count = 0;
        for (UINT32 i = 0; i < stack.count && count < 2; ++i)
            if (stack.advance[i] == 0) marks[count++] = i;
        check(stack.count == 3 && count == 2 &&
              (stack.top[marks[0]] < stack.bottom[marks[1]] || stack.top[marks[1]] < stack.bottom[marks[0]]),
              "shadda and fatha are missing or collide");

        auto first = shape(face, L"رِشتہ");
        auto next = shape(face, L"خُشکی");
        check(next.high - first.low < 2000, "vocalized lines can touch at 2 em");
        auto plain = shape(face, L"وجہ");
        auto price = shape(face, L"قیمت");
        check(price.high - plain.low < 1650, "plain lines can touch at 1.65 em");
        if (proof) {
            const Run runs[] = {ur, ar, vowelled, next, first, below};
            proof->row(face, weight, italic, runs);
        }
        shape(face, L"ٹھیلے");
        shape(face, L"پھول");
        shape(face, L"گھڑی");
        shape(face, L"مُحَمَّد");
        check(shape(face, L"لا").count == 1, "lam-alef did not form");
    }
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
        check(instance->HasVariations(), "variable font loaded as a static face");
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
    printf("Using %s\n", entry);
    IDWriteFactory *factory = nullptr;
    CALL(create(DWRITE_FACTORY_TYPE_ISOLATED, __uuidof(IDWriteFactory), reinterpret_cast<IUnknown **>(&factory)));
    return factory;
}

int wmain(int argc, WCHAR **argv) {
    bool core = argc > 1 && !wcscmp(argv[1], L"--dwritecore");
    if (core) { --argc; ++argv; }
    bool render = argc > 1 && !wcscmp(argv[1], L"--proof");
    if (render) { --argc; ++argv; }
    if (argc < 2 || argc > 3) {
        printf("Usage: SoraUrduCheck.exe [--dwritecore] [--proof] EDITION_ROOT [all|ttf|otf|variable]\n");
        return 2;
    }
    static UINT originalCP;
    originalCP = GetConsoleOutputCP();
    if (originalCP && SetConsoleOutputCP(CP_UTF8))
        atexit([] { SetConsoleOutputCP(originalCP); });
    setvbuf(stdout, nullptr, _IONBF, 0);
    IDWriteFactory *factory = createFactory(core);
    Probe probe{};
    static Proof proof;
    if (render) probe.proof = &proof;
    CALL(factory->CreateTextAnalyzer(&probe.analyzer));
    ArabicScript script;
    CALL(probe.analyzer->AnalyzeScript(&script, 0, 1, &script));
    probe.script = script.script;
    const WCHAR *styles[] = {L"Thin", L"ExtraLight", L"Light", L"Regular", L"Medium", L"SemiBold", L"Bold", L"ExtraBold"};
    const WCHAR *formats[] = {L"ttf", L"otf", L"variable"};
    printf("DirectWrite RTL probes. Glyphs shown as id:advance@dx,dy in font units.\n");
    for (const WCHAR *format : formats) {
        if (argc == 3 && wcscmp(argv[2], L"all") && wcscmp(argv[2], format)) continue;
        if (render) proof.begin(factory);
        bool variable = !wcscmp(format, L"variable");
        for (int italic = 0; italic <= 1; ++italic) {
            for (int weight = 100; weight <= 800; weight += 100) {
                WCHAR relative[1024], absolute[1024];
                const WCHAR *style = italic && weight == 400 ? L"" : styles[weight / 100 - 1];
                int size = variable
                    ? swprintf(relative, 1024, L"%ls\\variable\\Sora%ls[wght].ttf", argv[1], italic ? L"-Italic" : L"")
                    : swprintf(relative, 1024, L"%ls\\%ls\\Sora-%ls%ls.%ls", argv[1], format, style,
                               italic ? L"Italic" : L"", format);
                if (size < 0 || size >= 1024) return 2;
                DWORD len = GetFullPathNameW(relative, 1024, absolute, nullptr);
                if (!len || len >= 1024) return 2;
                char filename[4096]{};
                WideCharToMultiByte(CP_UTF8, 0, absolute, -1, filename, sizeof(filename), nullptr, nullptr);
                printf("Checking %s wght=%d\n", filename, weight);
                auto *face = openFace(factory, absolute, weight, variable);
                probe.inspect(face, weight, italic != 0);
                face->Release();
            }
        }
        if (render) proof.save(format);
    }
    probe.analyzer->Release();
    factory->Release();
    if (!faces) { printf("Unknown format. Choose all, ttf, otf or variable.\n"); return 2; }
    printf("%s %u face instances, %u failures\n", failures ? "FAIL" : "PASS", faces, failures);
    return failures ? 1 : 0;
}
