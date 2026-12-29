/* Check the ink bounds of every TrueType glyph with native bytecode on
 * and off. Build with the FreeType headers and library from pkg-config. */
#include <ft2build.h>
#include FT_FREETYPE_H
#include FT_OUTLINE_H
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void check(FT_Error error) {
    if (error) {
        fprintf(stderr, "FreeType error %d\n", error);
        exit(2);
    }
}

static FT_BBox bounds(FT_Face face, FT_UInt gid, FT_Int32 flags) {
    FT_BBox box;
    check(FT_Load_Glyph(face, gid, flags));
    FT_Outline_Get_CBox(&face->glyph->outline, &box);
    return box;
}

static int audit(FT_Library library, const char *path) {
    const int sizes[] = {12, 16, 24, 32, 48, 64};
    long comparisons = 0, failures = 0, largest = 0, worst_id = 0;
    int worst_size = 0;
    FT_Face face;
    check(FT_New_Face(library, path, 0, &face));
    for (size_t i = 0; i < sizeof(sizes) / sizeof(*sizes); i++) {
        check(FT_Set_Pixel_Sizes(face, 0, sizes[i]));
        for (FT_UInt gid = 0; gid < face->num_glyphs; gid++) {
            FT_BBox design = bounds(face, gid, FT_LOAD_NO_HINTING);
            FT_BBox native = bounds(face, gid, FT_LOAD_NO_AUTOHINT);
            const long differences[] = {
                labs(design.xMin - native.xMin), labs(design.xMax - native.xMax),
                labs(design.yMin - native.yMin), labs(design.yMax - native.yMax)
            };
            long shift = 0;
            for (int j = 0; j < 4; j++)
                if (differences[j] > shift) shift = differences[j];
            if (shift > largest) {
                largest = shift;
                worst_id = gid;
                worst_size = sizes[i];
            }
            // FreeType measures outlines in 1/64 pixels. Allow grid fitting
            // but fail on large jumps such as the wrapped CVT references.
            if (shift > 4 * 64) failures++;
            comparisons++;
        }
    }
    const char *slash = strrchr(path, '/');
    printf("%s %ld %ld %ld %d %.3f\n", slash ? slash + 1 : path, comparisons,
           failures, worst_id, worst_size, largest / 64.0);
    fflush(stdout);
    check(FT_Done_Face(face));
    return failures > 0;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Expected static TTF file paths\n");
        return 2;
    }
    FT_Library library;
    int failed = 0;
    check(FT_Init_FreeType(&library));
    for (int i = 1; i < argc; i++) failed |= audit(library, argv[i]);
    check(FT_Done_FreeType(library));
    return failed;
}
