$ErrorActionPreference='SilentlyContinue'
$out="C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook\evt2_out.txt"
$start=[datetime]"2026-12-27 20:17:25"; $end=[datetime]"2026-12-27 20:17:50"
"=== elevated event sweep 20:17:25-20:17:50 ===" | Out-File $out
function Section($t){ "" | Out-File $out -Append; "#### $t" | Out-File $out -Append }

Section "RCM Operational"
Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-TerminalServices-RemoteConnectionManager/Operational';StartTime=$start;EndTime=$end} |
 Sort-Object TimeCreated | %{ ("{0:HH:mm:ss.fff} {1,-5} {2}" -f $_.TimeCreated,$_.Id,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }

Section "RCM Admin"
Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-TerminalServices-RemoteConnectionManager/Admin';StartTime=$start;EndTime=$end} |
 Sort-Object TimeCreated | %{ ("{0:HH:mm:ss.fff} {1,-5} {2}" -f $_.TimeCreated,$_.Id,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }

Section "LocalSessionManager Operational"
Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-TerminalServices-LocalSessionManager/Operational';StartTime=$start;EndTime=$end} |
 Sort-Object TimeCreated | %{ ("{0:HH:mm:ss.fff} {1,-5} {2}" -f $_.TimeCreated,$_.Id,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }

Section "Security 4624/4625/4634 (Mcx logon/logoff)"
Get-WinEvent -FilterHashtable @{LogName='Security';Id=4624,4625,4634;StartTime=$start;EndTime=$end} |
 Sort-Object TimeCreated | %{
   $x=[xml]$_.ToXml(); $d=@{}; $x.Event.EventData.Data|%{$d[$_.Name]=$_.'#text'}
   ("{0:HH:mm:ss.fff} {1} user={2}\{3} type={4} status={5} sub={6}" -f $_.TimeCreated,$_.Id,$d['TargetDomainName'],$d['TargetUserName'],$d['LogonType'],$d['Status'],$d['SubStatus']) | Out-File $out -Append }

Section "System in window (termsrv/licensing/etc)"
Get-WinEvent -FilterHashtable @{LogName='System';StartTime=$start;EndTime=$end} |
 Sort-Object TimeCreated | %{ ("{0:HH:mm:ss.fff} {1,-5} {2} | {3}" -f $_.TimeCreated,$_.Id,$_.ProviderName,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }
