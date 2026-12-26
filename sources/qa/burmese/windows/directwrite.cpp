#include "../../windows/directwrite.h"

int wmain(int argc, WCHAR **argv) {
    ScriptSample sample(L"\u1000", L"my-MM", false);
    return runDirectWrite(argc, argv, sample);
}
