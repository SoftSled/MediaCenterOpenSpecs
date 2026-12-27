@echo off
set DIR=%~dp0
set LOG=%DIR%inject_out.txt
set STAGE=C:\Windows\Temp\slmaxhook.dll

echo ==== inject run %DATE% %TIME% ====> "%LOG%"
copy /y "%DIR%slmaxhook.dll" "%STAGE%" >> "%LOG%" 2>&1
icacls "%STAGE%" /grant *S-1-5-20:(RX) >> "%LOG%" 2>&1
echo ---- running injector ---->> "%LOG%"
"%DIR%inject.exe" "%STAGE%" >> "%LOG%" 2>&1
echo ---- exit %ERRORLEVEL% ---->> "%LOG%"
