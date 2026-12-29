// Compare the original glyph prefix of two Sora variable fonts in DirectWrite.
// Usage: advances.exe old.ttf expanded.ttf
#include "../windows/directwrite.h"

int wmain(int argc, WCHAR **argv) {
    if (argc != 3) return 2;
    IDWriteFactory *factory = createFactory(false);
    WCHAR paths[2][1024];
    for (int i = 0; i < 2; ++i) {
        DWORD n = GetFullPathNameW(argv[i + 1], 1024, paths[i], nullptr);
        if (!n || n >= 1024) return 2;
    }
    UINT64 differences = 0;
    for (int weight = 100; weight <= 800; weight += 25) {
        IDWriteFontFace *before = openFace(factory, paths[0], weight, true);
        IDWriteFontFace *after = openFace(factory, paths[1], weight, true);
        UINT32 size = before->GetGlyphCount();
        if (!size || size >= after->GetGlyphCount()) return 2;
        UINT32 changed = 0;
        for (UINT32 start = 0; start < size; start += 512) {
            UINT16 ids[512];
            DWRITE_GLYPH_METRICS a[512], b[512];
            UINT32 count = (size - start < 512) ? size - start : 512;
            for (UINT32 i = 0; i < count; ++i) ids[i] = UINT16(start + i);
            CALL(before->GetDesignGlyphMetrics(ids, count, a, FALSE));
            CALL(after->GetDesignGlyphMetrics(ids, count, b, FALSE));
            for (UINT32 i = 0; i < count; ++i) {
                if (a[i].advanceWidth != b[i].advanceWidth) {
                    if (changed < 8) fprintf(stderr, "%d gid %u: %u -> %u\n", weight, start+i,
                                             a[i].advanceWidth, b[i].advanceWidth);
                    ++changed;
                }
            }
        }
        before->Release();
        after->Release();
        printf("%d\t%u\t%u\n", weight, size, changed);
        fflush(stdout);
        differences += changed;
    }
    factory->Release();
    return differences ? 1 : 0;
}
