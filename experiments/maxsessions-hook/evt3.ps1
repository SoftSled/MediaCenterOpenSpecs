$ErrorActionPreference='SilentlyContinue'
$out="C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook\evt3_out.txt"
"=== activation-side investigation ===" | Out-File $out
function Section($t){ "" | Out-File $out -Append; "#### $t" | Out-File $out -Append }

# windows of the two hooked attempts
$w = @(
  @{ s=[datetime]"2026-12-27 20:17:25"; e=[datetime]"2026-12-27 20:17:50"; tag="20:17 run" },
  @{ s=[datetime]"2026-12-27 20:05:30"; e=[datetime]"2026-12-27 20:06:05"; tag="20:05 run" }
)

Section "Extender / Media Center services"
'Mcx2Svc','ehRecvr','ehSched','TermService' | %{
  $svc = Get-CimInstance Win32_Service -Filter "Name='$_'"
  if($svc){ ("{0,-12} state={1} start={2} pid={3} path={4}" -f $svc.Name,$svc.State,$svc.StartMode,$svc.ProcessId,$svc.PathName) | Out-File $out -Append }
  else { "$_  (not installed)" | Out-File $out -Append }
}

Section "ehome host binaries present"
$ehome = Join-Path $env:WINDIR 'ehome'
'Mcx2Host.exe','ehshell.exe','mcrmgr.exe','Mcx2Prov.exe','ehexthost.exe','RegisterMCEApp.exe' | %{
  $p = Join-Path $ehome $_
  if(Test-Path $p){ $fi=Get-Item $p; ("{0,-20} {1,10:N0}  {2}" -f $_,$fi.Length,$fi.VersionInfo.FileVersion) | Out-File $out -Append }
  else { "$_  MISSING" | Out-File $out -Append }
}

Section "Process-creation auditing (4688)"
(auditpol /get /subcategory:"Process Creation") 2>&1 | Out-File $out -Append

foreach($win in $w){
  Section "[$($win.tag)] RdpCoreTS Operational"
  Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-RemoteDesktopServices-RdpCoreTS/Operational';StartTime=$win.s;EndTime=$win.e} |
    Sort-Object TimeCreated | %{ ("{0:HH:mm:ss.fff} {1,-5} {2}" -f $_.TimeCreated,$_.Id,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }

  Section "[$($win.tag)] RdpCoreTS Admin"
  Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-RemoteDesktopServices-RdpCoreTS/Admin';StartTime=$win.s;EndTime=$win.e} |
    Sort-Object TimeCreated | %{ ("{0:HH:mm:ss.fff} {1,-5} {2}" -f $_.TimeCreated,$_.Id,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }

  Section "[$($win.tag)] Application log (all providers)"
  Get-WinEvent -FilterHashtable @{LogName='Application';StartTime=$win.s;EndTime=$win.e} |
    Sort-Object TimeCreated | %{ ("{0:HH:mm:ss.fff} {1,-5} {2} | {3}" -f $_.TimeCreated,$_.Id,$_.ProviderName,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }
}

Section "Event logs whose name mentions Media Center / Mcx / ehome (with recent events)"
Get-WinEvent -ListLog * | Where-Object { $_.LogName -match 'MediaCenter|Mcx|ehome|Extender' -and $_.RecordCount -gt 0 } |
  Select-Object LogName,RecordCount,LastWriteTime | Format-Table -Auto | Out-File $out -Append
