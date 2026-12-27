$ErrorActionPreference='SilentlyContinue'
$out="C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook\evt_out.txt"
$start=[datetime]"2026-12-27 20:05:00"; $end=[datetime]"2026-12-27 20:06:30"
"=== elevated event sweep 20:05:00-20:06:30 ===" | Out-File $out

function Section($title){ "" | Out-File $out -Append; "#### $title" | Out-File $out -Append }

Section "RCM Operational (all in window)"
Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-TerminalServices-RemoteConnectionManager/Operational';StartTime=$start;EndTime=$end} |
 Sort-Object TimeCreated | ForEach-Object { ("{0:HH:mm:ss.fff} {1,-5} {2}" -f $_.TimeCreated,$_.Id,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }

Section "RCM Admin (all in window)"
Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-TerminalServices-RemoteConnectionManager/Admin';StartTime=$start;EndTime=$end} |
 Sort-Object TimeCreated | ForEach-Object { ("{0:HH:mm:ss.fff} {1,-5} {2}" -f $_.TimeCreated,$_.Id,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }

Section "LocalSessionManager Operational (all in window)"
Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-TerminalServices-LocalSessionManager/Operational';StartTime=$start;EndTime=$end} |
 Sort-Object TimeCreated | ForEach-Object { ("{0:HH:mm:ss.fff} {1,-5} {2}" -f $_.TimeCreated,$_.Id,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }

Section "Security 4624/4625/4634 in window"
Get-WinEvent -FilterHashtable @{LogName='Security';Id=4624,4625,4634;StartTime=$start;EndTime=$end} |
 Sort-Object TimeCreated | ForEach-Object {
   $x=[xml]$_.ToXml(); $d=@{}; $x.Event.EventData.Data|%{$d[$_.Name]=$_.'#text'}
   ("{0:HH:mm:ss.fff} {1} user={2}\{3} type={4} status={5} sub={6}" -f $_.TimeCreated,$_.Id,$d['TargetDomainName'],$d['TargetUserName'],$d['LogonType'],$d['Status'],$d['SubStatus']) | Out-File $out -Append }

Section "System (any provider) in window"
Get-WinEvent -FilterHashtable @{LogName='System';StartTime=$start;EndTime=$end} |
 Sort-Object TimeCreated | ForEach-Object { ("{0:HH:mm:ss.fff} {1,-5} {2} | {3}" -f $_.TimeCreated,$_.Id,$_.ProviderName,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }

Section "Is slmaxhook.dll loaded in TermService?"
$pid=(Get-CimInstance Win32_Service -Filter "Name='TermService'").ProcessId
"TermService pid=$pid" | Out-File $out -Append
(tasklist /m slmaxhook.dll /fo list) | Out-File $out -Append
