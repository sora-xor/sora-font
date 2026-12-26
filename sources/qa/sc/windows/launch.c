// Use Windows system DirectWrite. Build with build.py or a native Windows SDK.
// The default output folder is the launcher's own directory. For each run
// choose a fresh writable folder without RESULT.TXT, DONE.TXT or DONE.TMP.
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0a00
#ifndef UNICODE
#define UNICODE 1
#endif
#ifndef _UNICODE
#define _UNICODE 1
#endif
#include <windows.h>
#include <bcrypt.h>
#include <winver.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>
#include <stdarg.h>
#include <string.h>
#include "validate.h"

#if defined(__aarch64__) || defined(_M_ARM64)
#define ARCH_NAME "ARM64"
#define MACHINE IMAGE_FILE_MACHINE_ARM64
#define PROBE "sc-aarch64.exe"
#define PROBE_SHA256 "01aec0efc97586b2d015fd2fc7fb9e9bf23fba6e42ba6098a5b21e3b9a446ae4"
#elif defined(__x86_64__) || defined(_M_X64)
#define ARCH_NAME "x64"
#define MACHINE IMAGE_FILE_MACHINE_AMD64
#define PROBE "sc-x86_64.exe"
#define PROBE_SHA256 "289dbb46d917b7d69b02adf493ef87926d572d67d3022378103d352e3940379b"
#else
#error Supported Windows targets are x64 and ARM64
#endif
#define WIDE_LITERAL(s) L##s
#define WIDE(s) WIDE_LITERAL(s)

typedef BOOL (WINAPI *MachineInfo)(HANDLE, USHORT *, USHORT *);
typedef LONG (WINAPI *VersionInfo)(OSVERSIONINFOW *);

static HANDLE report;
static int io_failure;
static char output[65536];
static BYTE block[131072];
static const char *expected[] = {
    PROBE_SHA256,
    "0f64a40304d4cdbabd1e892d01a68372b2a63e86ea27ed2a74148bd22716ac27",
    "558713ed87cf4e450d444c0c977e42ec627cfb14dcb0fa889905c120dbb19a82"
};
static const char *names[] = {
    PROBE, "Desktop\\SoraSC[wght].ttf", "Desktop\\SoraSC-Italic[wght].ttf"
};

static void note(const char *fmt, ...) {
    char line[1024];
    va_list ap;
    va_start(ap, fmt);
    int length = vsnprintf(line, sizeof(line), fmt, ap);
    va_end(ap);
    DWORD count = 0;
    if (length < 0 || (size_t)length >= sizeof(line) ||
        !WriteFile(report, line, (DWORD)length, &count, NULL) || count != (DWORD)length)
        io_failure = 1;
}

static int join(WCHAR *out, const WCHAR *dir, const WCHAR *file) {
    size_t n = wcslen(dir);
    if (!n || n + wcslen(file) + 2 > MAX_PATH) return 0;
    wcscpy(out, dir);
    if (out[n-1] != L'\\') wcscat(out, L"\\");
    wcscat(out, file);
    return 1;
}

static int hash(HANDLE in, const char *name, const char *want) {
    BCRYPT_ALG_HANDLE provider = NULL;
    BCRYPT_HASH_HANDLE state = NULL;
    DWORD count;
    BYTE digest[32];
    char hex[65];
    int ok = 0;
    if (BCryptOpenAlgorithmProvider(&provider, BCRYPT_SHA256_ALGORITHM, NULL, 0) < 0) goto end;
    if (BCryptCreateHash(provider, &state, NULL, 0, NULL, 0, 0) < 0) goto end;
    for (;;) {
        if (!ReadFile(in, block, sizeof(block), &count, NULL)) goto end;
        if (!count) break;
        if (BCryptHashData(state, block, count, 0) < 0) goto end;
    }
    if (BCryptFinishHash(state, digest, sizeof(digest), 0) < 0) goto end;
    for (int i = 0; i < 32; ++i) sprintf(hex + 2*i, "%02x", digest[i]);
    ok = !want || !strcmp(hex, want);
    note("%s  %s%s\r\n", hex, name, ok ? "" : " HASH MISMATCH");
end:
    if (state) BCryptDestroyHash(state);
    if (provider) BCryptCloseAlgorithmProvider(provider, 0);
    return ok;
}

// Read the installed Windows file version directly from the resource.
static int version(const WCHAR *path, const char *name) {
    HMODULE mod = LoadLibraryExW(path, NULL, LOAD_LIBRARY_AS_DATAFILE | LOAD_LIBRARY_AS_IMAGE_RESOURCE);
    if (!mod) return 0;
    HRSRC resource = FindResourceW(mod, MAKEINTRESOURCEW(1), RT_VERSION);
    HGLOBAL handle = resource ? LoadResource(mod, resource) : NULL;
    BYTE *data = handle ? (BYTE *)LockResource(handle) : NULL;
    int ok = 0;
    if (data && SizeofResource(mod, resource) >= 40 + sizeof(VS_FIXEDFILEINFO)
       && !memcmp(data+6, L"VS_VERSION_INFO", sizeof(L"VS_VERSION_INFO"))) {
        const VS_FIXEDFILEINFO *v = (const VS_FIXEDFILEINFO *)(data+40);
        if (v->dwSignature == 0xFEEF04BD) {
            note("%s %u.%u.%u.%u\r\n", name, HIWORD(v->dwFileVersionMS), LOWORD(v->dwFileVersionMS),
                HIWORD(v->dwFileVersionLS), LOWORD(v->dwFileVersionLS));
            ok = 1;
        }
    }
    FreeLibrary(mod);
    return ok;
}

static DWORD run(const WCHAR *base) {
    HMODULE nt = GetModuleHandleW(L"ntdll.dll");
    HMODULE kernel32 = GetModuleHandleW(L"kernel32.dll");
    MachineInfo machine = (MachineInfo)(void *)GetProcAddress(kernel32, "IsWow64Process2");
    USHORT process = 0, native = 0;
    if (!nt || GetProcAddress(nt, "wine_get_version") || !machine ||
        !machine(GetCurrentProcess(), &process, &native) ||
        process != IMAGE_FILE_MACHINE_UNKNOWN || native != MACHINE) {
        note("Required environment is native Windows " ARCH_NAME ".\r\n");
        return 10;
    }
    VersionInfo getver = (VersionInfo)(void *)GetProcAddress(nt, "RtlGetVersion");
    OSVERSIONINFOW os = {0};
    os.dwOSVersionInfoSize = sizeof(os);
    if (!getver || getver(&os) != 0) return 11;
    HKEY minint;
    LONG status = RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"SYSTEM\\CurrentControlSet\\Control\\MiniNT", 0, KEY_READ, &minint);
    if (status == ERROR_SUCCESS) RegCloseKey(minint);
    note("Native Windows " ARCH_NAME " NT %lu.%lu.%lu | MiniNT key %s\r\n",
        os.dwMajorVersion, os.dwMinorVersion, os.dwBuildNumber,
        status == ERROR_SUCCESS ? "present (Windows PE)" : status == ERROR_FILE_NOT_FOUND ? "absent" : "unknown");
    if (status != ERROR_FILE_NOT_FOUND || os.dwMajorVersion < 10 || os.dwBuildNumber < 17763) {
        note("Requires a full Windows installation, build 17763 or later.\r\n");
        return 12;
    }
    char value[128];
    DWORD size;
    const char *fields[] = {"EditionID", "DisplayVersion", "InstallationType"};
    for (int i = 0; i < 3; ++i) {
        size = sizeof(value);
        if (RegGetValueA(HKEY_LOCAL_MACHINE, "SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion",
                         fields[i], RRF_RT_REG_SZ, NULL, value, &size) == ERROR_SUCCESS)
            note("%s %s\r\n", fields[i], value);
    }
    WCHAR sys[MAX_PATH], dw[MAX_PATH], kernel[MAX_PATH];
    UINT chars = GetSystemDirectoryW(sys, MAX_PATH);
    if (!chars || chars >= MAX_PATH || !join(dw, sys, L"dwrite.dll") ||
        !join(kernel, sys, L"kernel32.dll")) return 13;
    version(kernel, "System32\\kernel32.dll");
    if (!version(dw, "System32\\dwrite.dll")) {
        note("System DirectWrite missing or version unreadable. Win32 code %lu\r\n", GetLastError());
        return 14;
    }
    note("\r\nSHA-256\r\n");
    HANDLE file = CreateFileW(dw, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_DELETE,
                              NULL, OPEN_EXISTING, 0, NULL);
    if (file == INVALID_HANDLE_VALUE || !hash(file, "System32\\dwrite.dll", NULL)) return 15;
    CloseHandle(file);
    WCHAR exe[MAX_PATH];
    if (!join(exe, base, WIDE(PROBE))) return 16;
    // Keep all three input handles open, denying write access throughout the run.
    HANDLE files[3];
    for (int i = 0; i < 3; ++i) {
        WCHAR filename[80], path[MAX_PATH];
        if (!MultiByteToWideChar(CP_UTF8, 0, names[i], -1, filename, 80) || !join(path, base, filename)) return 16;
        files[i] = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
        if (files[i] == INVALID_HANDLE_VALUE) {
            note("Cannot open %s. Win32 code %lu\r\n", names[i], GetLastError());
            return 17;
        }
        if (!hash(files[i], names[i], expected[i])) return 18;
    }
    SECURITY_ATTRIBUTES inherit = {sizeof(SECURITY_ATTRIBUTES), NULL, TRUE};
    HANDLE input = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ|FILE_SHARE_WRITE, &inherit, OPEN_EXISTING, 0, NULL);
    if (input == INVALID_HANDLE_VALUE) return 19;
    STARTUPINFOW start = {0};
    PROCESS_INFORMATION pi = {0};
    start.cb = sizeof(start);
    start.dwFlags = STARTF_USESTDHANDLES;
    start.hStdInput = input;
    start.hStdOutput = start.hStdError = report;
    WCHAR cmd[] = WIDE(PROBE) L" Desktop";
    note("\r\n> " PROBE " Desktop\r\n");
    LARGE_INTEGER zero = {0}, before;
    if (io_failure || !FlushFileBuffers(report) ||
        !SetFilePointerEx(report, zero, &before, FILE_CURRENT)) return 20;
    if (!CreateProcessW(exe, cmd, NULL, NULL, TRUE, 0, NULL, base, &start, &pi)) {
        note("CreateProcess failed. Win32 code %lu\r\n", GetLastError());
        return 21;
    }
    CloseHandle(input);
    CloseHandle(pi.hThread);
    DWORD rc;
    if (WaitForSingleObject(pi.hProcess, INFINITE) != WAIT_OBJECT_0 || !GetExitCodeProcess(pi.hProcess, &rc))
        return 22;
    CloseHandle(pi.hProcess);
    for (int i = 0; i < 3; ++i) CloseHandle(files[i]);
    DWORD n = 0;
    int read_ok = SetFilePointerEx(report, before, NULL, FILE_BEGIN) &&
                  ReadFile(report, output, sizeof(output)-1, &n, NULL);
    if (!SetFilePointerEx(report, zero, NULL, FILE_END)) return 23;
    note("\r\nDirectWrite test exit code %lu (0x%08lx)\r\n", rc, rc);
    if (rc) return rc;
    output[n] = 0;
    if (!read_ok || !valid_output(output)) {
        note("Missing or inconsistent Windows DirectWrite output.\r\n");
        return 24;
    }
    return 0;
}

int wmain(int argc, WCHAR **argv) {
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX);
    WCHAR base[MAX_PATH], result[MAX_PATH], done[MAX_PATH], temp[MAX_PATH];
    DWORD n = GetModuleFileNameW(NULL, base, MAX_PATH);
    if (!n || n >= MAX_PATH || argc > 2 || !wcsrchr(base, L'\\')) return 30;
    wcsrchr(base, L'\\')[1] = L'\0';
    const WCHAR *out = argc == 2 ? argv[1] : base;
    if (!join(result, out, L"RESULT.TXT") || !join(done, out, L"DONE.TXT") || !join(temp, out, L"DONE.TMP")) return 31;
    // Never replace a previous log or a coincidentally named user file.
    if (GetFileAttributesW(done) != INVALID_FILE_ATTRIBUTES ||
        GetFileAttributesW(temp) != INVALID_FILE_ATTRIBUTES) return 32;
    SECURITY_ATTRIBUTES inherit = {sizeof(SECURITY_ATTRIBUTES), NULL, TRUE};
    report = CreateFileW(result, GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ, &inherit, CREATE_NEW, 0, NULL);
    if (report == INVALID_HANDLE_VALUE) return 33;
    SYSTEMTIME t;
    GetSystemTime(&t);
    note("Sora SC 2.100 | Windows DirectWrite | %04u-%02u-%02uT%02u:%02u:%02uZ\r\n",
         t.wYear, t.wMonth, t.wDay, t.wHour, t.wMinute, t.wSecond);
    DWORD rc = run(base);
    note("Launcher %s %lu\r\n", rc ? "FAIL" : "PASS", rc);
    if (io_failure || !FlushFileBuffers(report)) rc = 34;
    CloseHandle(report);
    report = CreateFileW(temp, GENERIC_WRITE, 0, NULL, CREATE_NEW, 0, NULL);
    if (report == INVALID_HANDLE_VALUE) return 35;
    io_failure = 0;
    note("%s %lu\r\n", rc ? "FAIL" : "PASS", rc);
    if (io_failure || !FlushFileBuffers(report)) return 36;
    CloseHandle(report);
    if (!MoveFileExW(temp, done, MOVEFILE_WRITE_THROUGH)) return 37;
    return (int)rc;
}
