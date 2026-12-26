#requires -Version 5.1
# Compile with the Windows SDK in Visual Studio, then test private collections.
# Run any combination of the three directories. No fonts are installed.
[CmdletBinding()]
param([string]$StaticDir, [string]$VariableDir, [string]$CompactDir)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'This check requires Windows.' }
if (!$StaticDir -and !$VariableDir -and !$CompactDir) { throw 'Supply -StaticDir, -VariableDir or -CompactDir.' }
if ($StaticDir) { $StaticDir = (Resolve-Path -LiteralPath $StaticDir).ProviderPath }
if ($VariableDir) { $VariableDir = (Resolve-Path -LiteralPath $VariableDir).ProviderPath }
if ($CompactDir) { $CompactDir = (Resolve-Path -LiteralPath $CompactDir).ProviderPath }

# Use the native text layout engine, including family selection, with an
# isolated DirectWrite factory as in the Sora Urdu Windows check.
$source = @'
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
#define CALL(expr) do { HRESULT result = (expr); if (FAILED(result)) { \
    fprintf(stderr, "FAIL 0x%08lx %s\n", (unsigned long)result, #expr); exit(2); } } while (0)

struct Result {
    UINT16 glyphs[32]{};
    UINT32 count = 0, pixels = 0;
};

// Record actual layout runs. A successful font lookup cannot rule out fallback.
struct Probe : IDWriteTextRenderer {
    IDWriteFactory *factory;
    IDWriteFontFile *file;
    DWRITE_FONT_WEIGHT weight;
    DWRITE_FONT_STYLE style;
    bool variable;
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
        require(!!face->HasVariations() == variable, "wrong font format");
        IDWriteFontFile *actual = nullptr;
        UINT32 files = 1, n, m;
        const void *a, *b;
        CALL(face->GetFiles(&files, &actual));
        CALL(actual->GetReferenceKey(&a, &n));
        CALL(file->GetReferenceKey(&b, &m));
        require(n == m && !memcmp(a, b, n), "unexpected font file or fallback");
        actual->Release();
        for (UINT32 i = 0; i < run->glyphCount; ++i) {
            UINT16 gid = run->glyphIndices[i];
            require(gid && out.count < 32, "missing glyph or invalid run length");
            out.glyphs[out.count++] = gid;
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
            out.pixels += ink;
            analysis->Release();
        }
        face->Release();
        return S_OK;
    }

    Result draw(IDWriteFontCollection *collection, const WCHAR *family, const WCHAR *locale,
                const WCHAR *text, UINT32 expected) {
        IDWriteTextFormat *format = nullptr;
        CALL(factory->CreateTextFormat(family, collection, weight, style, DWRITE_FONT_STRETCH_NORMAL,
                                       64, locale, &format));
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
    bool core = argc == 4 && !wcscmp(argv[3], L"--core");
    bool compact = argc >= 2 && !wcscmp(argv[1], L"compact");
    require((argc == 3 || core) && (compact || !wcscmp(argv[1], L"static") || !wcscmp(argv[1], L"variable")),
            "usage: tc-check.exe static|variable|compact DIRECTORY [--core]");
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
    probe.variable = !wcscmp(argv[1], L"variable");
    printf("Testing %ls fonts with %s\n", argv[1], core ? "DWriteCore" : "system DirectWrite");
    for (int ext = 0; ext < (compact ? 1 : 2); ++ext) {
        const WCHAR *family = compact ? L"Sora TC Compact" : ext ? L"Sora TC Ext" : L"Sora TC";
        const WCHAR *stem = compact ? L"SoraTCCompact" : ext ? L"SoraTCExt" : L"SoraTC";
        const WCHAR *styles[] = {L"-Regular.ttf", L"-Italic.ttf", L"-Bold.ttf", L"-BoldItalic.ttf"};
        IDWriteFontSetBuilder1 *builder = nullptr;
        CALL(factory->CreateFontSetBuilder(&builder));
        IDWriteFontFile *files[4]{};
        for (int i = 0; i < (probe.variable ? 2 : 4); ++i) {
            const WCHAR *suffix = probe.variable ? (i ? L"-Italic[wght].ttf" : L"[wght].ttf") : styles[i];
            WCHAR relative[2048], absolute[2048];
            int size = swprintf(relative, 2048, L"%ls\\%ls%ls", argv[2], stem, suffix);
            require(size > 0 && size < 2048, "invalid path");
            DWORD len = GetFullPathNameW(relative, 2048, absolute, nullptr);
            require(len > 0 && len < 2048, "invalid font path");
            CALL(factory->CreateFontFileReference(absolute, nullptr, &files[i]));
            CALL(builder->AddFontFile(files[i]));
        }
        IDWriteFontSet *set = nullptr;
        IDWriteFontCollection1 *collection = nullptr;
        CALL(builder->CreateFontSet(&set));
        CALL(factory->CreateFontCollectionFromFontSet(set, &collection));
        for (int italic = 0; italic <= 1; ++italic) {
            UINT32 regular = 0;
            for (int w = 100; w <= 800; w += 100) {
                if (!probe.variable && w != 400 && w != 700) continue;
                probe.weight = (DWRITE_FONT_WEIGHT)w;
                probe.style = italic ? DWRITE_FONT_STYLE_ITALIC : DWRITE_FONT_STYLE_NORMAL;
                probe.file = files[italic + (!probe.variable && w == 700 ? 2 : 0)];
                printf("%ls %d %s ", family, w, italic ? "Italic" : "Upright");
                probe.draw(collection, family, L"en-US", L"Sora123", 7);
                if (!ext) {
                    const WCHAR *regional = L"\u9999\u9aa8\u76f4\u8fd4\u908a\u8336";
                    auto tw = probe.draw(collection, family, L"zh-TW", regional, 6);
                    auto hk = probe.draw(collection, family, L"zh-HK", regional, 6);
                    for (UINT32 i = 0; i < 6; ++i) {
                        printf("%u/%u ", tw.glyphs[i], hk.glyphs[i]);
                        require(tw.glyphs[i] != hk.glyphs[i], "Taiwan and Hong Kong forms identical");
                    }
                }
                if (compact) {
                    // HK_EXTRA from check_traditional_chinese.py, 14 code points per run.
                    const WCHAR *extras[] = {
                        L"\u34e6\u35e9\u3875\u3af5\u3eec\u40b4\u4131\u4181\u430a\u44e1\u46ae\u492f\u4930\u5151",
                        L"\u524f\u543f\u544c\u57b3\u5818\u5896\u5aaa\u5c83\u60a6\u6120\u62c1\u635d\u655a\u6660",
                        L"\u6782\u68c1\u6a29\u6c32\u6d9a\u706e\u7174\u73c4\u744c\u74c6\u79d0\u7a0e\u7a2c\u7a32",
                        L"\u7a72\u7afc\u7bae\u7bc5\u7dfc\u8131\u817d\u8484\u8504\u85f4\u8613\u8715\u889d\u8aac",
                        L"\u8b8f\u8f3c\u9046\u9196\u9218\u92ed\u942f\u95b2\u974a\u9c47\u9f96\u9f97\u9fc7\u9fc8",
                        L"\u9fc9\u9fca\u9fcb\u9fd0\U00020a8a\U00021d53\U000224bc\U000224c1\U000224c9\U000224cc\U000231ea\U0002325e\U000235bb\U0002368e",
                        L"\U0002369e\U00024161\U000258de\U00025d99\U00025db9\U00026021\U00026e88\U000270f0\U00027b65\U0002890d\U0002a3ed\U0002adff\U0002bb37\U0002d25d",
                    };
                    for (auto text : extras) probe.draw(collection, family, L"zh-HK", text, 14);
                }
                auto ink = probe.draw(collection, family, L"zh-TW",
                    ext ? L"\U00020000\U0002a6a5\U00025c8f\U00027191"
                        : L"\u81fa\u7063\u3002\u310a\u311e\u02ca\U0002bb37\U0002d25d", ext ? 4 : 8);
                if (w == 400) regular = ink.pixels;
                if (w == 700) require(ink.pixels > regular, "Bold did not gain ink");
                printf("PASS %u ink pixels\n", ink.pixels);
            }
        }
        collection->Release();
        set->Release();
        builder->Release();
        for (auto file : files) if (file) file->Release();
    }
    factory->Release();
    return 0;
}
'@

$work = Join-Path ([IO.Path]::GetTempPath()) ('SoraTC-' + [Guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $work)
Push-Location -LiteralPath $work
try {
    Set-Content -LiteralPath 'probe.cpp' -Value $source -Encoding ASCII
    $compile = 'cl.exe /nologo /std:c++17 /O2 /MT /Fe:tc-check.exe probe.cpp'
    if (!(Get-Command cl.exe -ErrorAction SilentlyContinue)) {
        $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
        $root = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
        if (!$root) { throw 'Visual Studio C++ build tools and a Windows SDK are required.' }
        $compile = 'call "' + $root + '\Common7\Tools\VsDevCmd.bat" -arch=x64 -host_arch=x64 && ' + $compile
    }
    Set-Content -LiteralPath 'compile.cmd' -Value $compile -Encoding ASCII
    & .\compile.cmd
    if ($LASTEXITCODE -ne 0) { throw "Compilation failed ($LASTEXITCODE)" }
    if ($StaticDir) {
        & .\tc-check.exe static $StaticDir
        if ($LASTEXITCODE -ne 0) { throw "Static font check failed ($LASTEXITCODE)" }
    }
    if ($VariableDir) {
        & .\tc-check.exe variable $VariableDir
        if ($LASTEXITCODE -ne 0) { throw "Variable font check failed ($LASTEXITCODE)" }
    }
    if ($CompactDir) {
        & .\tc-check.exe compact $CompactDir
        if ($LASTEXITCODE -ne 0) { throw "Compact font check failed ($LASTEXITCODE)" }
    }
} finally {
    Pop-Location
    Remove-Item -LiteralPath $work -Recurse -Force
}
