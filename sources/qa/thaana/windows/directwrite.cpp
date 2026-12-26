#include "../../windows/directwrite.h"

// The offline kit contains HarfBuzz positions for the exact files being
// checked. Emit the first discrepant manifest row for follow-up in Python.
static int compareResults(const WCHAR *baseline, const WCHAR *actual) {
    FILE *expected = _wfopen(baseline, L"rt");
    FILE *observed = _wfopen(actual, L"rt");
    if (!expected || !observed) {
        fprintf(stderr, "Cannot open the reference or the DirectWrite output.\n");
        return 2;
    }
    char a[8192], b[8192];
    unsigned row = 0;
    int status = 0;
    while (fgets(a, sizeof(a), expected)) {
        ++row;
        if (!fgets(b, sizeof(b), observed) || strcmp(a, b)) {
            fprintf(stderr, "Check line %u of samples.tsv and positions.txt.\n", row);
            status = 1;
            break;
        }
    }
    if (!row || ferror(expected) || ferror(observed)) status = 2;
    if (!status && (fgets(b, sizeof(b), observed) || ferror(observed))) status = 2;
    fclose(expected);
    fclose(observed);
    if (!status) fprintf(stderr, "Matched %u runs.\n", row);
    return status;
}

int wmain(int argc, WCHAR **argv) {
    if (argc == 4 && wcscmp(argv[1], L"--compare") == 0)
        return compareResults(argv[2], argv[3]);
    ScriptSample sample(L"\u078B", L"dv-MV", true);
    return runDirectWrite(argc, argv, sample);
}
