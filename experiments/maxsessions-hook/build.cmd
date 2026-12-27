@echo off
setlocal
rem Run from an "x64 Native Tools Command Prompt for VS". No external deps.
cl /nologo /LD /O2 /MT slmaxhook.cpp /Fe:slmaxhook.dll || exit /b 1
cl /nologo /O2 /MT sltest.cpp /Fe:sltest.exe          || exit /b 1
cl /nologo /O2 /MT inject.cpp /Fe:inject.exe /link advapi32.lib || exit /b 1
echo Done.
