#include <string.h>
#include <stdio.h>

static int valid_output(const char *out) {
    if (strncmp(out, "Checking Sora SC with system DirectWrite", strlen("Checking Sora SC with system DirectWrite"))
            || strstr(out, "FAIL") || strstr(out, "DWriteCore")) return 0;
    for (int i=0; i<16; ++i) {
        char line[100];
        snprintf(line, sizeof(line), "\n%d %s %sPASS Pinyin NFC/NFD, ", (1+i%8)*100,
                 i<8 ? "Upright" : "Italic", i%8==3 ? "34184 Han rasterized " : "");
        out = strstr(out, line);
        if (!out) return 0;
    }
    return strstr(out, "\nPASS 16 faces, 736 sample rasters, 11 Pinyin normalization pairs and 5 nasal marks per face") != NULL;
}
