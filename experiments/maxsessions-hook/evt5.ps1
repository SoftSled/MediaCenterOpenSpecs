$ErrorActionPreference='SilentlyContinue'
$out="C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook\evt5_out.txt"
$s=[datetime]"2026-12-27 20:31:25"; $e=[datetime]"2026-12-27 20:31:45"
"=== capture 20:31 attempt (fresh TermService 26040, logging hook) ===" | Out-File $out
function Section($t){ "" | Out-File $out -Append; "#### $t" | Out-File $out -Append }

Section "slmaxhook hit log (every slc MaxSessions query logged by the hook)"
if(Test-Path 'C:\Windows\Temp\slmaxhook_hits.log'){ Get-Content 'C:\Windows\Temp\slmaxhook_hits.log' | Out-File $out -Append }
else { "(no hit log)" | Out-File $out -Append }

Section "RdpCoreTS Operational 20:31:25-20:31:45"
Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-RemoteDesktopServices-RdpCoreTS/Operational';StartTime=$s;EndTime=$e} |
 Sort-Object TimeCreated | %{ ("{0:HH:mm:ss.fff} {1,-5} {2}" -f $_.TimeCreated,$_.Id,(($_.Message -split "`n")[0].Trim())) | Out-File $out -Append }

Section "Security 4624/4634 (Mcx logon/logoff)"
Get-WinEvent -FilterHashtable @{LogName='Security';Id=4624,4634;StartTime=$s;EndTime=$e} |
 Sort-Object TimeCreated | %{
   $x=[xml]$_.ToXml(); $d=@{}; $x.Event.EventData.Data|%{$d[$_.Name]=$_.'#text'}
   ("{0:HH:mm:ss.fff} {1} user={2}\{3} type={4}" -f $_.TimeCreated,$_.Id,$d['TargetDomainName'],$d['TargetUserName'],$d['LogonType']) | Out-File $out -Append }
