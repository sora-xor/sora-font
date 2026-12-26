// Run from the directory containing fonts\ttf. Only the current process sees
// these fonts. Require actual EDIT output at both measured and reference heights.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>

template <class T, int N> constexpr int count(const T (&)[N]) { return N; }

static const WCHAR *samples[] = {
    L"ދިވެހި ބަސް   މާލެ · Malé   ދިވެހި ރާއްޖެ",
    L"ތަ ތާ ތި ތީ ތު ތޫ ތެ ތޭ ތޮ ތޯ ތް",
    L"ޤޫ ފޭ ޕޫ   ޣޮ ކީ ޘޯ ތީ ހި   މާލެ، ދިވެހި؟",
};
struct Face { const char *style; int weight; bool italic; };
static const Face faces[] = {{"Regular", 400, false}, {"Italic", 400, true},
                             {"Bold", 700, false}, {"BoldItalic", 700, true}};
static constexpr int width = 960, height = 160, size = 42;
static DWORD proof[count(faces) * count(samples)][height * width];

// Match the actual sfnt selected by GDI, even if another Sora is installed.
static bool exactFace(HDC dc, const WCHAR *path) {
    FILE *fp = _wfopen(path, L"rb");
    if (!fp) return false;
    DWORD bytes = GetFontData(dc, 0, 0, nullptr, 0);
    bool ok = bytes && bytes != GDI_ERROR;
    for (DWORD offset = 0; ok && offset < bytes;) {
        BYTE expected[16384], observed[16384];
        DWORD n = bytes - offset;
        if (n > sizeof(expected)) n = sizeof(expected);
        ok = fread(expected, 1, n, fp) == n &&
             GetFontData(dc, 0, offset, observed, n) == n && !memcmp(expected, observed, n);
        offset += n;
    }
    ok = ok && fgetc(fp) == EOF && !ferror(fp);
    fclose(fp);
    return ok;
}

// EDIT may clip at its formatting rectangle even if the bitmap has blank
// rows below the ink. Compare the control with a taller one pixel for pixel.
static bool paint(HWND parent, HDC dc, HFONT font, DWORD *pixels, const WCHAR *text,
                  int controlHeight, RECT &format) {
    memset(pixels, 255, sizeof(proof[0]));
    HWND edit = CreateWindowExW(WS_EX_RTLREADING, L"EDIT", L"",
        WS_CHILD | WS_VISIBLE | ES_MULTILINE | ES_RIGHT | ES_AUTOHSCROLL,
        0, 0, width, controlHeight, parent, nullptr, GetModuleHandleW(nullptr), nullptr);
    if (!edit) return false;
    SendMessageW(edit, WM_SETFONT, (WPARAM)font, FALSE);
    SendMessageW(edit, EM_SETMARGINS, EC_LEFTMARGIN | EC_RIGHTMARGIN, MAKELPARAM(14, 14));
    bool ok = SendMessageW(edit, WM_GETFONT, 0, 0) == (LRESULT)font && SetWindowTextW(edit, text)
           && SendMessageW(edit, EM_GETLINECOUNT, 0, 0) == 1;
    SendMessageW(edit, EM_GETRECT, 0, (LPARAM)&format);
    int saved = SaveDC(dc);
    SendMessageW(edit, WM_PRINTCLIENT, (WPARAM)dc, PRF_CLIENT | PRF_ERASEBKGND);
    RestoreDC(dc, saved);
    GdiFlush();
    DestroyWindow(edit);
    return ok;
}

static bool draw(HDC dc, HWND parent, HFONT font, DWORD *pixels, const WCHAR *text, int row) {
    TEXTMETRICW metrics{};
    RECT area{};
    if (!GetTextMetricsW(dc, &metrics) || metrics.tmHeight + 8 >= height) return false;
    if (!paint(parent, dc, font, pixels, text, height, area)) return false;
    memcpy(proof[row], pixels, sizeof(proof[row]));
    int ink = 0, left = width, right = -1, top = height, bottom = -1;
    for (int y = 0; y < height; ++y) for (int x = 0; x < width; ++x) {
        if ((pixels[y * width + x] & 255) >= 250) continue;
        ++ink;
        if (left > x) left = x;
        if (right < x) right = x;
        if (top > y) top = y;
        if (bottom < y) bottom = y;
    }
    printf("  row %d EDIT ink=%d bounds=%d,%d..%d,%d line=%ld ascent=%ld descent=%ld\n",
           row + 1, ink, left, top, right, bottom,
           metrics.tmHeight, metrics.tmAscent, metrics.tmDescent);
    if (ink < 100 || left <= 0 || right >= width - 1 || top <= 0 || bottom >= area.bottom - 1)
        return false;
    // The two fixed heights are diagnostics for the original smoke test
    // and the multilingual desktop harness. The measured height must pass.
    const int measured = int(metrics.tmHeight) + 8;
    int heights[] = {88, 100, measured};
    for (int h : heights) {
        if (!paint(parent, dc, font, pixels, text, h, area)) return false;
        int differences = 0;
        for (int i = 0; i < width * height; ++i)
            if ((pixels[i] ^ proof[row][i]) & 0xffffff) ++differences;
        printf("    height=%d format=%ld..%ld differentPixels=%d\n",
               h, area.top, area.bottom, differences);
        if (h == measured && differences) return false;
    }
    return true;
}

int wmain() {
    setvbuf(stdout, nullptr, _IONBF, 0);
    memset(proof, 255, sizeof(proof));
    HDC dc = CreateCompatibleDC(nullptr);
    BITMAPINFO info = {};
    BITMAPINFOHEADER &header = info.bmiHeader;
    header.biSize = sizeof(header);
    header.biWidth = width;
    header.biHeight = -height;  // Top-down DIB
    header.biPlanes = 1;
    header.biBitCount = 32;
    void *bits = nullptr;
    HBITMAP dib = CreateDIBSection(dc, &info, DIB_RGB_COLORS, &bits, nullptr, 0);
    if (!dc || !dib || !bits || !SelectObject(dc, dib)) {
        printf("DIB setup failed, error %lu\n", GetLastError());
        return 1;
    }
    HWND parent = CreateWindowExW(0, L"STATIC", L"", WS_POPUP, 0, 0, width, height,
                                  nullptr, nullptr, GetModuleHandleW(nullptr), nullptr);
    if (!parent) return 1;
    int passed = 0, exact = 0, row = 0;
    for (auto face : faces) {
        WCHAR path[MAX_PATH];
        swprintf(path, MAX_PATH, L"fonts\\ttf\\Sora-%hs.ttf", face.style);
        WCHAR absolute[MAX_PATH];
        DWORD n = GetFullPathNameW(path, MAX_PATH, absolute, nullptr);
        printf("Sora-%s.ttf at %d px\n", face.style, size);
        if (!n || n >= MAX_PATH || AddFontResourceExW(absolute, FR_PRIVATE, nullptr) < 1) {
            printf("  Private font registration failed, error %lu\n", GetLastError());
            row += count(samples);
            continue;
        }
        HFONT font = CreateFontW(-size, 0, 0, 0, face.weight, face.italic, 0, 0, DEFAULT_CHARSET,
                                 OUT_TT_PRECIS, 0, ANTIALIASED_QUALITY, 0, L"Sora");
        HGDIOBJ old = font ? SelectObject(dc, font) : nullptr;
        if (old && exactFace(dc, absolute)) {
            printf("  GetFontData matched the complete file\n");
            ++exact;
            for (auto text : samples) {
                if (draw(dc, parent, font, (DWORD *)bits, text, row)) ++passed;
                ++row;
            }
        } else {
            printf("  GDI selected a different file or could not load the face\n");
            row += count(samples);
        }
        if (old) SelectObject(dc, old);
        if (font) DeleteObject(font);
        RemoveFontResourceExW(absolute, FR_PRIVATE, nullptr);
    }
    DestroyWindow(parent);
    DeleteDC(dc);
    DeleteObject(dib);
    header.biHeight *= (int)count(proof);
    header.biSizeImage = sizeof(proof);
    BITMAPFILEHEADER file = {};
    file.bfType = 0x4D42;
    file.bfOffBits = sizeof(file) + sizeof(header);
    file.bfSize = file.bfOffBits + sizeof(proof);
    FILE *out = _wfopen(L"edit.bmp", L"wb");
    bool saved = out && fwrite(&file, sizeof(file), 1, out) && fwrite(&header, sizeof(header), 1, out)
                     && fwrite(proof, sizeof(proof), 1, out);
    if (out && fclose(out)) saved = false;
    int status = (!saved || exact != count(faces) || passed != row) ? 1 : 0;
    printf("Exact faces %d/4, EDIT rows %d/%d, edit.bmp %s, exit %d\n",
           exact, passed, row, saved ? "saved" : "failed", status);
    return status;
}
