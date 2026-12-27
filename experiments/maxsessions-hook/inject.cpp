// inject.cpp
//
// Finds the svchost that hosts TermService and LoadLibrary's slmaxhook.dll into
// it via CreateRemoteThread. Run elevated (it enables SeDebugPrivilege).
// Build x64 so the injector matches the target.
//
//   inject.exe C:\path\to\slmaxhook.dll
//
// LAB / TEST USE ONLY.

#include <windows.h>
#include <stdio.h>

static bool EnablePriv(LPCWSTR name)
{
    HANDLE tok;
    if (!OpenProcessToken(GetCurrentProcess(), TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, &tok))
        return false;

    LUID luid;
    if (!LookupPrivilegeValueW(nullptr, name, &luid)) { CloseHandle(tok); return false; }

    TOKEN_PRIVILEGES tp{};
    tp.PrivilegeCount = 1;
    tp.Privileges[0].Luid = luid;
    tp.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED;

    BOOL ok = AdjustTokenPrivileges(tok, FALSE, &tp, sizeof(tp), nullptr, nullptr);
    CloseHandle(tok);
    return ok && GetLastError() == ERROR_SUCCESS;
}

static DWORD ServicePid(LPCWSTR svc)
{
    SC_HANDLE scm = OpenSCManagerW(nullptr, nullptr, SC_MANAGER_CONNECT);
    if (!scm) return 0;

    SC_HANDLE h = OpenServiceW(scm, svc, SERVICE_QUERY_STATUS);
    DWORD pid = 0;
    if (h)
    {
        SERVICE_STATUS_PROCESS ssp{};
        DWORD need = 0;
        if (QueryServiceStatusEx(h, SC_STATUS_PROCESS_INFO, (LPBYTE)&ssp, sizeof(ssp), &need))
            pid = ssp.dwProcessId;
        CloseServiceHandle(h);
    }
    CloseServiceHandle(scm);
    return pid;
}

int wmain(int argc, wchar_t** argv)
{
    if (argc < 2)
    {
        wprintf(L"usage: inject <full path to slmaxhook.dll>\n");
        return 1;
    }

    wchar_t full[MAX_PATH];
    if (!GetFullPathNameW(argv[1], MAX_PATH, full, nullptr))
    {
        wprintf(L"cannot resolve path\n");
        return 1;
    }
    if (GetFileAttributesW(full) == INVALID_FILE_ATTRIBUTES)
    {
        wprintf(L"dll not found: %s\n", full);
        return 1;
    }

    EnablePriv(L"SeDebugPrivilege");   // SE_DEBUG_NAME is an ANSI macro; pass wide explicitly

    DWORD pid = ServicePid(L"TermService");
    if (!pid)
    {
        wprintf(L"TermService has no running process id (is it started?)\n");
        return 1;
    }
    wprintf(L"TermService pid = %u\n", pid);

    HANDLE p = OpenProcess(PROCESS_CREATE_THREAD | PROCESS_VM_OPERATION |
                           PROCESS_VM_WRITE | PROCESS_QUERY_INFORMATION,
                           FALSE, pid);
    if (!p)
    {
        DWORD e = GetLastError();
        wprintf(L"OpenProcess failed: %lu%s\n", e,
                e == ERROR_ACCESS_DENIED
                    ? L"  (access denied - run elevated; if it persists the svchost may be protected)"
                    : L"");
        return 1;
    }

    SIZE_T bytes = (wcslen(full) + 1) * sizeof(wchar_t);
    void* rem = VirtualAllocEx(p, nullptr, bytes, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!rem) { wprintf(L"VirtualAllocEx failed: %lu\n", GetLastError()); CloseHandle(p); return 1; }

    if (!WriteProcessMemory(p, rem, full, bytes, nullptr))
    {
        wprintf(L"WriteProcessMemory failed: %lu\n", GetLastError());
        VirtualFreeEx(p, rem, 0, MEM_RELEASE); CloseHandle(p); return 1;
    }

    auto ll = (LPTHREAD_START_ROUTINE)GetProcAddress(GetModuleHandleW(L"kernel32.dll"), "LoadLibraryW");
    HANDLE t = CreateRemoteThread(p, nullptr, 0, ll, rem, 0, nullptr);
    if (!t)
    {
        wprintf(L"CreateRemoteThread failed: %lu\n", GetLastError());
        VirtualFreeEx(p, rem, 0, MEM_RELEASE); CloseHandle(p); return 1;
    }

    WaitForSingleObject(t, INFINITE);
    DWORD code = 0;
    GetExitCodeThread(t, &code);   // low 32 bits of the loaded HMODULE, 0 = failed
    if (code)
        wprintf(L"LoadLibraryW ok (module low32 = 0x%08lX). Hook is live.\n", code);
    else
        wprintf(L"LoadLibraryW returned 0 in target - DLL failed to load (arch/deps?).\n");

    VirtualFreeEx(p, rem, 0, MEM_RELEASE);
    CloseHandle(t);
    CloseHandle(p);
    return code ? 0 : 1;
}
