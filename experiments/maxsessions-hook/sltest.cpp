// sltest.cpp
//
// Proves the hook works without touching TermService or needing elevation.
// Reads the extender MaxSessions policy, loads slmaxhook.dll (which installs the
// hook in-process), then reads it again. Run from the folder holding the DLL.

#include <windows.h>
#include <stdio.h>

typedef HRESULT (WINAPI *PFN_SL)(PCWSTR, DWORD*);

static const wchar_t* kName =
    L"TerminalServices-RemoteConnectionManager-8dc86f1d-9969-4379-91c1-06fe1dc60575-MaxSessions";

static void Query(PFN_SL f, const wchar_t* tag)
{
    DWORD v = 0xDEADBEEF;
    HRESULT hr = f(kName, &v);
    if (SUCCEEDED(hr)) wprintf(L"%s hr=0x%08X  MaxSessions=%u\n", tag, (unsigned)hr, v);
    else               wprintf(L"%s hr=0x%08X  (lookup failed, value untouched)\n", tag, (unsigned)hr);
}

int wmain()
{
    HMODULE slc = LoadLibraryW(L"slc.dll");
    if (!slc) { wprintf(L"no slc.dll\n"); return 1; }
    PFN_SL f = (PFN_SL)GetProcAddress(slc, "SLGetWindowsInformationDWORD");
    if (!f) { wprintf(L"no export\n"); return 1; }

    Query(f, L"before hook:");

    HMODULE h = LoadLibraryW(L"slmaxhook.dll");
    if (!h) { wprintf(L"could not load slmaxhook.dll (%lu)\n", GetLastError()); return 1; }
    Sleep(400);   // let the install thread finish

    Query(f, L"after  hook:");
    return 0;
}
