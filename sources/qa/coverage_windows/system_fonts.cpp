// Native shaping controls. Query existing Windows fonts without any fallback.
// Build and run from a writable test directory. The ASCII output goes to stdout.
#include "../windows/directwrite.h"

struct TextCase {
    const WCHAR *locale;
    const WCHAR *text;
    const bool rtl;
};

static const TextCase samples[] = {
    {L"si", L"\u0D86\u0DBA\u0DD4\u0DB6\u0DDD\u0DC0\u0DB1\u0DCA", false},
    {L"si", L"\u0D86\u0DBA\u0DD4\u0DB6\u0DD9\u0DCF\u0DCA\u0DC0\u0DB1\u0DCA", false},
    {L"ug", L"\u0626\u06C7\u064A\u063A\u06C7\u0631", true},
    {L"ug", L"\u064A\u0654\u06C7\u064A\u063A\u06C7\u0631", true},
    {L"fa", L"\u062E\u0627\u0646\u06C0", true},
    {L"fa", L"\u062E\u0627\u0646\u06D5\u0654", true}
};

static void measure(IDWriteTextAnalyzer *analyzer, IDWriteFontFace *face, const TextCase &entry) {
    ScriptSample script(entry.text, entry.locale, entry.rtl);
    CALL(analyzer->AnalyzeScript(&script, 0, 1, &script));
    const UINT32 size = 64, len = UINT32(wcslen(entry.text));
    UINT16 clusters[size], ids[size];
    DWRITE_SHAPING_TEXT_PROPERTIES chars[size]{};
    DWRITE_SHAPING_GLYPH_PROPERTIES glyphs[size]{};
    DWRITE_GLYPH_OFFSET offsets[size];
    FLOAT widths[size];
    UINT32 count = 0;
    CALL(analyzer->GetGlyphs(entry.text, len, face, FALSE, entry.rtl, &script.script,
                             entry.locale, nullptr, nullptr, nullptr, 0, size, clusters, chars,
                             ids, glyphs, &count));
    CALL(analyzer->GetGlyphPlacements(entry.text, clusters, chars, len, ids, glyphs, count,
                                     face, 1000, FALSE, entry.rtl, &script.script, entry.locale,
                                     nullptr, nullptr, 0, widths, offsets));
    printf("%ls", entry.locale);
    for (UINT32 i = 0; i < len; ++i) printf(" %04X", unsigned(entry.text[i]));
    printf("\tclusters");
    for (UINT32 i = 0; i < len; ++i) printf(" %u", clusters[i]);
    double width = 0;
    for (UINT32 i = 0; i < count; ++i) {
        printf("\t%u,%.3f,%.3f,%.3f", ids[i], widths[i], offsets[i].advanceOffset,
               offsets[i].ascenderOffset);
        width += widths[i];
    }
    printf("\twidth %.3f\n", width);
    fflush(stdout);
}

int wmain() {
    WCHAR windows[MAX_PATH];
    UINT n = GetWindowsDirectoryW(windows, MAX_PATH);
    if (!n || n >= MAX_PATH) return 2;
    IDWriteFactory *factory = createFactory(false);
    IDWriteTextAnalyzer *analyzer = nullptr;
    CALL(factory->CreateTextAnalyzer(&analyzer));
    const WCHAR *files[] = {L"nirmala.ttc", L"nirmala.ttf", L"segoeui.ttf", L"arial.ttf", L"iskpota.ttf"};
    for (const WCHAR *file : files) {
        WCHAR path[MAX_PATH + 64];
        swprintf(path, MAX_PATH + 64, L"%ls\\Fonts\\%ls", windows, file);
        if (GetFileAttributesW(path) == INVALID_FILE_ATTRIBUTES) {
            printf("Absent %ls\n", file);
            continue;
        }
        IDWriteFontFile *source = nullptr;
        CALL(factory->CreateFontFileReference(path, nullptr, &source));
        BOOL supported;
        DWRITE_FONT_FILE_TYPE type;
        DWRITE_FONT_FACE_TYPE faceType;
        UINT32 count;
        CALL(source->Analyze(&supported, &type, &faceType, &count));
        if (!supported || !count) return 2;
        for (UINT32 index = 0; index < count; ++index) {
            IDWriteFontFace *face = nullptr;
            CALL(factory->CreateFontFace(faceType, 1, &source, index, DWRITE_FONT_SIMULATIONS_NONE, &face));
            const UINT32 chars[] = {0x25CC, 0x0DB6, 0x0626};
            UINT16 ids[3];
            CALL(face->GetGlyphIndices(chars, 3, ids));
            printf("File %ls face %u U+25CC %u U+0DB6 %u U+0626 %u\n", file, index, ids[0], ids[1], ids[2]);
            for (const auto &entry : samples)
                if (ids[entry.rtl ? 2 : 1]) measure(analyzer, face, entry);
            face->Release();
        }
        source->Release();
    }
    analyzer->Release();
    factory->Release();
    return 0;
}
