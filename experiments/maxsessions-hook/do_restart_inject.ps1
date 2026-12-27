$ErrorActionPreference='SilentlyContinue'
$dir='C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook'
$stage='C:\Windows\Temp\slmaxhook.dll'
$hits='C:\Windows\Temp\slmaxhook_hits.log'
$out="$dir\inject_out.txt"

"==== restart+inject $(Get-Date -Format 'HH:mm:ss.fff') ====" | Out-File $out
Remove-Item $hits -Force -ErrorAction SilentlyContinue

"restarting TermService (clears old hook, fresh process)..." | Out-File $out -Append
Restart-Service -Name TermService -Force
Start-Sleep -Seconds 2
$svcpid=(Get-CimInstance Win32_Service -Filter "Name='TermService'").ProcessId
"TermService fresh pid = $svcpid" | Out-File $out -Append

Copy-Item "$dir\slmaxhook.dll" $stage -Force
(icacls $stage /grant *S-1-5-20:`(RX`)) | Out-File $out -Append
(& "$dir\inject.exe" $stage) | Out-File $out -Append
"---- hit log right after inject ----" | Out-File $out -Append
if(Test-Path $hits){ Get-Content $hits | Out-File $out -Append } else { "(no hit log yet)" | Out-File $out -Append }
