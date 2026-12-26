// Native Windows smoke test. Run beside fonts\ttf. Only the test process
// sees these faces. Print layout uses RichEdit on a bitmap, never a printer.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <richedit.h>
#include <stdio.h>
#include <wchar.h>
#include <string.h>

static const WCHAR text[] =
    L"ދިވެހި ބަސް · ދިވެހި ރާއްޖެ، މާލެ · Malé, Maldives · Sora 2026 · ދިވެހި ބަސް\r\n"
    L"ތަ ތާ ތި ތީ ތު ތޫ ތެ ތޭ ތޮ ތޯ ތް   ހި ހީ ކީ\r\n"
    L"ޤޫ ފޭ ޕޫ   ޣޮ ކީ ޘޯ ތީ ހި   މާލެ، ދިވެހި؟";
struct Face { const char *name; int weight; bool italic; };
static const Face faces[] = {{"Regular", 400, false}, {"Italic", 400, true},
                             {"Bold", 700, false}, {"BoldItalic", 700, true}};
constexpr int chars = sizeof(text) / sizeof(WCHAR) - 1;
constexpr int width = 768, height = 576, area = width * height;
static DWORD pages[8][area], preview[4][area];
static HWND parent;
static HDC dc;
static DWORD *pixels;

// Compare the selected GDI face to the entire font, including the outlines.
static bool exact(const WCHAR *path) {
    FILE *fp = _wfopen(path, L"rb");
    if (!fp) return false;
    DWORD length = GetFontData(dc, 0, 0, nullptr, 0);
    bool ok = length && length != GDI_ERROR;
    for (DWORD pos = 0; ok && pos < length;) {
        BYTE a[8192], b[8192];
        DWORD n = length - pos;
        if (n > sizeof(a)) n = sizeof(a);
        ok = fread(a, 1, n, fp) == n && GetFontData(dc, 0, pos, b, n) == n && !memcmp(a, b, n);
        pos += n;
    }
    ok = ok && fgetc(fp) == EOF && !ferror(fp);
    fclose(fp);
    return ok;
}

static bool bitmap(const char *file, const void *data, int rows) {
    BITMAPFILEHEADER fh{};
    BITMAPINFOHEADER h{};
    h.biSize = sizeof(h);
    h.biWidth = width;
    h.biHeight = -height * rows;
    h.biPlanes = 1;
    h.biBitCount = 32;
    h.biSizeImage = area * rows * sizeof(DWORD);
    fh.bfType = 0x4D42;
    fh.bfOffBits = sizeof(fh) + sizeof(h);
    fh.bfSize = fh.bfOffBits + h.biSizeImage;
    FILE *out = fopen(file, "wb");
    if (!out) return false;
    bool ok = fwrite(&fh, sizeof(fh), 1, out) && fwrite(&h, sizeof(h), 1, out)
           && fwrite(data, h.biSizeImage, 1, out);
    return fclose(out) == 0 && ok;
}

// A plain UTF-16LE file retains text, not font settings. Reapply the selected
// face in a newly created control before comparing line breaks and pixels.
static bool roundTrip(HWND edit, WCHAR *loaded) {
    WCHAR data[chars + 1] = {0xFEFF};
    WCHAR value[chars + 1];
    if (GetWindowTextW(edit, value, chars + 1) != chars || wcscmp(value, text)) return false;
    memcpy(data + 1, value, chars * sizeof(WCHAR));
    FILE *out = fopen("document.txt", "wb");
    if (!out) return false;
    bool ok = fwrite(data, sizeof(data), 1, out) == 1;
    if (fclose(out) || !ok) return false;
    FILE *in = fopen("document.txt", "rb");
    if (!in) return false;
    ok = fread(data, sizeof(data), 1, in) == 1 && fgetc(in) == EOF && !ferror(in);
    fclose(in);
    memcpy(loaded, data + 1, chars * sizeof(WCHAR));
    loaded[chars] = 0;
    return ok && data[0] == 0xFEFF && !wcscmp(loaded, text);
}

static HWND control(const WCHAR *cls, HFONT font, const WCHAR *value) {
    HWND e = CreateWindowExW(WS_EX_RTLREADING, cls, L"", WS_CHILD | WS_VISIBLE | ES_MULTILINE |
        ES_RIGHT, 0, 0, width, height, parent, nullptr, GetModuleHandleW(nullptr), nullptr);
    if (!e) return nullptr;
    SendMessageW(e, WM_SETFONT, (WPARAM)font, FALSE);
    SendMessageW(e, EM_SETMARGINS, EC_LEFTMARGIN | EC_RIGHTMARGIN, MAKELPARAM(16, 16));
    if (SetWindowTextW(e, value)) return e;
    DestroyWindow(e);
    return nullptr;
}

static int ink(int top, int bottom) {
    int count = 0;
    if (top < 0 || bottom > height || top >= bottom) return 0;
    for (int y = top; y < bottom; ++y) for (int x = 0; x < width; ++x) {
        if ((pixels[y * width + x] & 255) >= 240) continue;
        if (!x || x == width - 1 || y == top || y == bottom - 1) return -1;
        ++count;
    }
    return count;
}

static bool checkEdit(HFONT font, int size, DWORD *page) {
    WCHAR loaded[chars + 1];
    int lines = 0;
    for (int pass = 0; pass < 2; ++pass) {
        HWND e = control(L"EDIT", font, pass ? loaded : text);
        if (!e) return false;
        int rows = (int)SendMessageW(e, EM_GETLINECOUNT, 0, 0);
        bool ok = rows >= (size == 36 ? 4 : 3) && (!pass || rows == lines)
               && SendMessageW(e, WM_GETFONT, 0, 0) == (LRESULT)font;
        if (!pass) ok = ok && roundTrip(e, loaded);
        lines = rows;
        memset(pixels, 255, sizeof(pages[0]));
        int saved = SaveDC(dc);
        SendMessageW(e, WM_PRINTCLIENT, (WPARAM)dc, PRF_CLIENT | PRF_ERASEBKGND);
        RestoreDC(dc, saved);
        GdiFlush();
        printf("  %s %d lines, ink", pass ? "reopened" : "original", rows);
        TEXTMETRICW tm{};
        ok = ok && GetTextMetricsW(dc, &tm);
        for (int line = 0; line < rows; ++line) {
            LRESULT index = SendMessageW(e, EM_LINEINDEX, line, 0);
            LRESULT point = SendMessageW(e, EM_POSFROMCHAR, index, 0);
            int y = (short)HIWORD(point);
            int n = ink(y, y + tm.tmHeight);
            printf(" %d", n);
            ok = ok && index >= 0 && point != -1 && n > 20;
        }
        DestroyWindow(e);
        int differences = 0;
        if (!pass) memcpy(page, pixels, sizeof(pages[0]));
        else for (int i = 0; i < area; ++i) if ((page[i] ^ pixels[i]) & 0xFFFFFF) ++differences;
        printf(", changed pixels %d\n", differences);
        if (!ok || differences) return false;
    }
    return true;
}

// Exercise the Windows RichEdit pagination API using a screen-resolution
// output device. This verifies layout, not spooler or printer-driver output.
static bool printLayout(const WCHAR *cls, const Face &face, HFONT font, DWORD *page) {
    HWND e = control(cls, font, text);
    if (!e) return false;
    int dpi = GetDeviceCaps(dc, LOGPIXELSY);
    CHARFORMAT2W style{};
    style.cbSize = sizeof(style);
    style.dwMask = CFM_FACE | CFM_SIZE | CFM_BOLD | CFM_ITALIC;
    style.dwEffects = (face.italic ? CFE_ITALIC : 0) | (face.weight == 700 ? CFE_BOLD : 0);
    style.yHeight = MulDiv(36, 1440, dpi);
    wcscpy(style.szFaceName, L"Sora");
    bool ok = SendMessageW(e, EM_SETCHARFORMAT, SCF_ALL, (LPARAM)&style) != 0;
    GETTEXTLENGTHEX how = {GTL_NUMCHARS | GTL_PRECISE, 1200};
    LONG length = (LONG)SendMessageW(e, EM_GETTEXTLENGTHEX, (WPARAM)&how, 0);
    FORMATRANGE fr{};
    fr.hdc = fr.hdcTarget = dc;
    fr.rcPage = {0, 0, MulDiv(width, 1440, GetDeviceCaps(dc, LOGPIXELSX)), MulDiv(height, 1440, dpi)};
    fr.rc = fr.rcPage;
    InflateRect(&fr.rc, -180, -180);
    fr.chrg = {0, length};
    memset(pixels, 255, sizeof(pages[0]));
    int saved = SaveDC(dc);
    LONG printed = (LONG)SendMessageW(e, EM_FORMATRANGE, TRUE, (LPARAM)&fr);
    SendMessageW(e, EM_FORMATRANGE, FALSE, 0);
    RestoreDC(dc, saved);
    GdiFlush();
    DestroyWindow(e);
    memcpy(page, pixels, sizeof(pages[0]));
    int n = ink(0, height);
    printf("  RichEdit EM_FORMATRANGE %ld/%ld characters, ink %d\n", printed, length, n);
    return ok && length >= chars - 2 && printed >= length && n > 100;
}

int wmain() {
    setvbuf(stdout, nullptr, _IONBF, 0);
    memset(pages, 255, sizeof(pages));
    memset(preview, 255, sizeof(preview));
    dc = CreateCompatibleDC(nullptr);
    BITMAPINFO bi{};
    bi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    bi.bmiHeader.biWidth = width;
    bi.bmiHeader.biHeight = -height;
    bi.bmiHeader.biPlanes = 1;
    bi.bmiHeader.biBitCount = 32;
    HBITMAP dib = CreateDIBSection(dc, &bi, DIB_RGB_COLORS, (void **)&pixels, nullptr, 0);
    parent = CreateWindowExW(0, L"STATIC", L"", WS_POPUP, 0, 0, width, height,
                             nullptr, nullptr, GetModuleHandleW(nullptr), nullptr);
    if (!parent || !dc || !dib || !SelectObject(dc, dib)) return 1;
    const WCHAR *cls = L"RICHEDIT50W";
    HMODULE rich = LoadLibraryExW(L"msftedit.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
    if (!rich) {
        cls = L"RichEdit20W";
        rich = LoadLibraryExW(L"riched20.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
    }
    if (!rich) printf("SKIP RichEdit print layout, neither system RichEdit DLL is available\n");
    int checked = 0, printed = 0;
    for (int i = 0; i < 4; ++i) {
        auto face = faces[i];
        WCHAR path[MAX_PATH], full[MAX_PATH];
        swprintf(path, MAX_PATH, L"fonts\\ttf\\Sora-%hs.ttf", face.name);
        DWORD n = GetFullPathNameW(path, MAX_PATH, full, nullptr);
        if (!n || n >= MAX_PATH || !AddFontResourceExW(full, FR_PRIVATE, nullptr)) {
            printf("Cannot register %s\n", face.name);
            continue;
        }
        for (int j = 0; j < 2; ++j) {
            int size = j ? 36 : 18;
            HFONT font = CreateFontW(-size, 0, 0, 0, face.weight, face.italic, 0, 0, DEFAULT_CHARSET,
                                     OUT_TT_PRECIS, 0, ANTIALIASED_QUALITY, 0, L"Sora");
            HGDIOBJ old = font ? SelectObject(dc, font) : nullptr;
            bool match = old && exact(full);
            printf("Sora-%s %d px exact GDI face %s\n", face.name, size, match ? "yes" : "no");
            if (match && checkEdit(font, size, pages[i * 2 + j])) ++checked;
            if (match && rich && j && printLayout(cls, face, font, preview[i])) ++printed;
            if (old) SelectObject(dc, old);
            if (font) DeleteObject(font);
        }
        RemoveFontResourceExW(full, FR_PRIVATE, nullptr);
    }
    bool saved = bitmap("paragraph.bmp", pages, 8);
    if (rich) saved = bitmap("print.bmp", preview, 4) && saved;
    if (rich) FreeLibrary(rich);
    DestroyWindow(parent);
    DeleteDC(dc);
    DeleteObject(dib);
    int status = saved && checked == 8 && (!rich || printed == 4) ? 0 : 1;
    printf("EDIT save/reopen %d/8, RichEdit print layout %d/%d, proof saved %s, exit %d\n",
           checked, printed, rich ? 4 : 0, saved ? "yes" : "no", status);
    return status;
}
