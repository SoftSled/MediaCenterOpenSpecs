// slmaxhook.cpp
//
// Dependency-free inline hook of slc!SLGetWindowsInformationDWORD. Forces the
// Media Center Extender session cap (the "...RemoteConnectionManager...-
// MaxSessions" Software Licensing policy) to 1 inside the process it is loaded
// into. Catches every caller in the process, however the function was resolved
// (termsrv.dll resolves it dynamically, so an IAT hook would miss it).
//
// Technique: overwrite the first 12 bytes of the export with "mov rax,imm64;
// jmp rax". The hook temporarily restores the original bytes, calls the real
// function, then re-applies the patch ("unhook / call / rehook"). No trampoline
// or disassembler needed. Not fully thread-safe across the brief unhooked
// window -- fine for a feasibility test, where the relevant lookup happens once
// per connection attempt.
//
// LAB / TEST USE ONLY. Nothing on disk or in the SL store changes; the override
// lives only until the hosting process (e.g. TermService) restarts. Build x64.

#include <windows.h>
#include <stdio.h>
#include <stdarg.h>

typedef HRESULT (WINAPI *PFN_SL)(PCWSTR, DWORD*);

static PFN_SL              g_real = nullptr;   // real export address
static BYTE               g_orig[12];          // original prologue bytes
static BYTE               g_jmp[12];           // our jmp stub
static CRITICAL_SECTION   g_cs;
static bool               g_csInit = false;

static void Log(const wchar_t* fmt, ...)
{
    wchar_t buf[1024];
    va_list ap; va_start(ap, fmt);
    _vsnwprintf_s(buf, _countof(buf), _TRUNCATE, fmt, ap);
    va_end(ap);
    OutputDebugStringW(buf);   // watch with Sysinternals DebugView (global capture)
}

// Also append to a file so we can correlate queries with a connection without a
// live debugger. Low-frequency (licensing lookups), so open/write/close per line
// is fine. FILE_SHARE so this tool can read the live tail.
static void LogFile(const wchar_t* fmt, ...)
{
    wchar_t msg[1024];
    va_list ap; va_start(ap, fmt);
    _vsnwprintf_s(msg, _countof(msg), _TRUNCATE, fmt, ap);
    va_end(ap);

    SYSTEMTIME st; GetLocalTime(&st);
    wchar_t line[1200];
    _snwprintf_s(line, _countof(line), _TRUNCATE, L"%02d:%02d:%02d.%03d  %s\r\n",
                 st.wHour, st.wMinute, st.wSecond, st.wMilliseconds, msg);

    HANDLE h = CreateFileW(L"C:\\Windows\\Temp\\slmaxhook_hits.log", FILE_APPEND_DATA,
                           FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr,
                           OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (h != INVALID_HANDLE_VALUE) {
        char a[2400];
        int n = WideCharToMultiByte(CP_UTF8, 0, line, -1, a, sizeof(a), nullptr, nullptr);
        if (n > 0) { DWORD w; WriteFile(h, a, n - 1, &w, nullptr); }
        CloseHandle(h);
    }
}

static volatile LONG g_calls = 0;

static void WriteCode(void* dst, const void* src, SIZE_T n)
{
    DWORD old;
    VirtualProtect(dst, n, PAGE_EXECUTE_READWRITE, &old);
    memcpy(dst, src, n);
    VirtualProtect(dst, n, old, &old);
    FlushInstructionCache(GetCurrentProcess(), dst, n);
}

static HRESULT WINAPI Hook_SL(PCWSTR name, DWORD* val)
{
    EnterCriticalSection(&g_cs);
    WriteCode((void*)g_real, g_orig, sizeof(g_orig));   // unhook
    HRESULT hr = g_real(name, val);                     // call the genuine function
    WriteCode((void*)g_real, g_jmp, sizeof(g_jmp));     // rehook
    LeaveCriticalSection(&g_cs);

    LONG n = InterlockedIncrement(&g_calls);
    if (n == 1) LogFile(L"first slc query in this process: %s", name ? name : L"(null)");

    if (name && val &&
        wcsstr(name, L"RemoteConnectionManager") &&
        wcsstr(name, L"MaxSessions"))
    {
        DWORD before = SUCCEEDED(hr) ? *val : 0xFFFFFFFFu;  // FFFFFFFF = lookup failed
        *val = 1;        // claim one extender session is licensed
        hr   = S_OK;     // and that the lookup succeeded
        Log(L"slmaxhook: forced %s  (was %u) -> 1", name, before);
        LogFile(L"FORCED MaxSessions query #%ld: %s  (was %u) -> 1", n, name, before);
    }
    return hr;
}

static bool Install()
{
    HMODULE slc = GetModuleHandleW(L"slc.dll");
    if (!slc) slc = LoadLibraryW(L"slc.dll");
    if (!slc) { Log(L"slmaxhook: slc.dll not available"); return false; }

    g_real = (PFN_SL)GetProcAddress(slc, "SLGetWindowsInformationDWORD");
    if (!g_real) { Log(L"slmaxhook: export not found"); return false; }

    memcpy(g_orig, (void*)g_real, sizeof(g_orig));

    // mov rax, imm64 ; jmp rax   ->  48 B8 <8 bytes> FF E0   (12 bytes)
    void* tgt = (void*)&Hook_SL;
    g_jmp[0] = 0x48; g_jmp[1] = 0xB8;
    memcpy(&g_jmp[2], &tgt, sizeof(tgt));
    g_jmp[10] = 0xFF; g_jmp[11] = 0xE0;

    InitializeCriticalSection(&g_cs);
    g_csInit = true;

    WriteCode((void*)g_real, g_jmp, sizeof(g_jmp));
    return true;
}

static DWORD WINAPI InstallThread(LPVOID)
{
    // Run outside loader lock to keep LoadLibrary / InitializeCriticalSection safe.
    bool ok = Install();
    Log(L"slmaxhook: attach pid=%u installed=%d", GetCurrentProcessId(), ok ? 1 : 0);
    LogFile(L"attach pid=%u installed=%d", GetCurrentProcessId(), ok ? 1 : 0);
    return 0;
}

BOOL WINAPI DllMain(HINSTANCE hinst, DWORD reason, LPVOID)
{
    if (reason == DLL_PROCESS_ATTACH)
    {
        DisableThreadLibraryCalls(hinst);
        HANDLE t = CreateThread(nullptr, 0, InstallThread, nullptr, 0, nullptr);
        if (t) CloseHandle(t);
    }
    // No auto-unhook: the override stays for the life of the process.
    // Restart TermService to clear it.
    return TRUE;
}
