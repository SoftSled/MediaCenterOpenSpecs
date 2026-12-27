---
title: Pairing on Windows 11
nav: Pairing on Windows 11
desc: What stops an extender from pairing with Media Center on Windows 11, what fixes each step, and why the session itself is still refused.
section: Extender protocols
order: 10
---
{obs} SoftSled2 paired completely with Media Center on Windows 11 on 27 December 2026. **The session that should follow doesn’t work:** Windows refuses it with a licensing error, and its licence allows no extender sessions.

| Stage | Result |
|---|---|
| Find the extender | Works, after changes to the extender |
| Exchange certificates ([MS-DTAG](/protocols/ms-dtag.html)) | Works, with a patched pairing tool |
| Create the extender’s account | Works, with one registry value added |
| Send the connection details ([MS-RXAD](/protocols/ms-rxad.html)) | Works, with a small driver file |
| Remote Desktop session on port 3390 | [Refused by Windows](#the-session-is-refused) |

> [!note] This is one PC and one extender: Windows 11 Pro build 26300 (x64), Media Center 6.3.9600 from Windows 8.1, and SoftSled2 on the same PC. Hardware extenders such as the Xbox 360 haven’t been tried. Media Center on Windows 10 and 11 isn’t supported by Microsoft.

## How pairing runs

{obs} `Mcx2Prov.exe`, in `%WINDIR%\ehome`, does the work when you add an extender. Knowing the order helps to tell which step failed.

1. It turns on the extender service, `Mcx2Svc`, and the `EH-Tcp` listener on port 3390.
2. It finds the extender by its [setup key](/protocols/ms-dtag.html#the-setup-key) and has Windows pair with it as a network device.
3. It waits up to 120 seconds for a connected device with the [extender interface](#the-extender-interface).
4. It runs the certificate exchange through the services of that device.
5. It creates the account `Mcx1-` and the PC’s name, loads its profile and copies some of the user’s settings to it.
6. It stores the account with the device, reserves the address `http://+:10244/McxDMS/` and the account name, and gives the account access to the media libraries.
7. It waits for the extender to connect. Media Center kept the pairing even though that didn’t happen.

After that the service takes over. It looks for paired extenders and calls `AcquireNonce` and `Advertise` on them. **An extender isn’t paired until it has had that call:** when Media Center says it’s finished, only the host’s half is certain.

If a step fails, the tool undoes the earlier ones. It can leave the account’s profile folder behind in `C:\Users`.

## What had to change

Roughly in the order in which the tool reaches them. Each problem hides the next.

| What you see | Cause | Fix |
|---|---|---|
| `Mcx2Prov.exe` crashes in `FunDisc.dll` | The Windows 8.1 build calls a Windows function that has changed | [The Windows 10 build](#the-pairing-tool) |
| `0x80070490`, “Failed to switch public to home profile” | The extender was found on `127.0.0.1` | [Don’t announce on loopback](#no-loopback) |
| The device disappears 11–23 ms after it connects, then a timeout after 120 seconds | Root and embedded device have the same UUID | [Two different UUIDs](#two-different-uuids) |
| Timeout after 120 seconds with the device connected | Nothing gives the device the extender interface | [A driver file](#the-extender-interface) |
| `0x80040500`, invalid document | An empty `actionList` in a service description | [Leave it out](#no-empty-action-list) |
| `0x8000FFFF` in the trust step | The interface was on the root device, which has no trust service | [Only on the embedded device](#the-extender-interface) |
| The certificate isn’t accepted | It doesn’t chain to a Microsoft root | [The certificate check](#the-certificate-check) |
| `0x80070002` after the account is created | A registry value of the user is missing | [Add it](#the-missing-registry-value) |
| Paired in Media Center, but the extender hears nothing | The interface exists but isn’t enabled | [A driver file](#the-extender-interface) |

Start Media Center with *Run as administrator* while pairing. Without that, starting the tool ended in “permission was denied”. We don’t know why.

## Changes on the host

### The pairing tool

{obs} `Mcx2Prov.exe` 6.3.9600.16384, from Windows 8.1, passes three arguments to `DafCreateAssociationContext`. Windows 11 expects five, takes leftover data for the last one, and writes a zero to wherever that points. The tool crashes soon after, before it has contacted the extender.

Build 10.0.10537.0, a preview build of Windows 10, makes the call correctly. Only this file was replaced: the rest of Media Center stayed at 6.3.9600.

### The certificate check

{obs} The tool checks the extender’s certificate with `CertVerifyCertificateChainPolicy`. The unchanged tool asks for policy 7, `CERT_CHAIN_POLICY_MICROSOFT_ROOT`: only a certificate that chains to one of Microsoft’s own roots will do. A software extender with its own authority needs policy 1, `CERT_CHAIN_POLICY_BASE`, which accepts any root the PC trusts.

> [!note] This change is often described as skipping the revocation (CRL) check. It isn’t that. The tool already ignores an unknown revocation state, and policy 1 is the only thing that changes.

It is one byte, `07` to `01`. Search for the pattern, not for an address:

| Build | Pattern, with the byte in brackets |
|---|---|
| Windows 10, 10.0.10537 x64 | `BB 09 01 0B 80 48 89 45 F0 8D 48 [07] C7 45 E0 18 00 00 00` |
| Windows 7 and 8.1 x64 | `8D 48 [07] 48 8B D7 BB 09 01 0B 80` |
| Windows 7 x86 | `09 01 0B 80 6A [07]` |

The authority that signed the extender’s certificate also has to be in *Trusted Root Certification Authorities* of the local computer.

> [!warn] Both steps weaken the PC. With the byte changed, any extender whose certificate chains to any trusted root is accepted, and a root certificate is trusted for much more than extenders. Keep its private key safe, and remove both when you no longer need them.

### The missing registry value

{obs} When it sets up the account, the tool copies the user’s setting for error reporting, and gives up with `0x80070002` if it doesn’t exist. It isn’t there on every PC. 0 is what Windows assumes anyway, so adding it changes nothing else:

```powershell
reg add "HKCU\SOFTWARE\Microsoft\Windows\Windows Error Reporting" /v Disabled /t REG_DWORD /d 0
```

Do this as the user who runs Media Center.

### The extender interface

{obs} Media Center doesn’t look for extenders by name. Both the pairing tool and the service look for devices with this interface:

```text
{F55ECF9B-455E-48b8-B7D9-E6D810322582}
```

It used to come from Microsoft’s `mcx2.inf`, which Windows 11 doesn’t have. The file has no driver of its own: it uses `umpass`, which does nothing and is still part of Windows. A new file that does the same is enough:

```ini
[Version]
Signature="$WINDOWS NT$"
Class="Media Center Extender"
ClassGuid={43675D81-502A-4a82-9F84-B75F418C5DEA}
Provider=%Provider%
CatalogFile=softsled-mcx.cat
DriverVer=12/27/2026,1.0.0.0
PnpLockdown=1

[DestinationDirs]
DefaultDestDir=13

[Manufacturer]
%Provider%=Devices,NTamd64.10.0

[Devices.NTamd64.10.0]
%DeviceDesc%=Extender_Install,UMB\MICROSOFT_MCX_0001

[Extender_Install.NT]
Include=umpass.inf
Needs=UmPass

[Extender_Install.NT.HW]
Include=umpass.inf
Needs=UmPass.HW
AddReg=Extender_HW_AddReg

[Extender_HW_AddReg]
HKR,,InterfaceGUIDs,0x10000,"{F55ECF9B-455E-48b8-B7D9-E6D810322582}"

[Extender_Install.NT.CoInstallers]
Include=umpass.inf
Needs=UmPass.CoInstallers

[Extender_Install.NT.Interfaces]
Include=umpass.inf
Needs=UmPass.Interfaces

[Extender_Install.NT.Services]
Include=umpass.inf
Needs=UmPass.Services

[Strings]
Provider="SoftSled Project"
DeviceDesc="Media Center Extender (SoftSled)"
```

- It matches `MICROSOFT_MCX_0001` from the [device description](/protocols/ms-rxad.html#device-description), so only the embedded device gets it. That matters: the tool looks for the trust service on the device that has the interface.
- **The interface has to be enabled**, and only a driver can do that. Registering it from a program was enough for the pairing tool, but the service didn’t find the device. It sent `Advertise` as soon as the driver was installed, without pairing again.
- Windows only installs it with a signed catalog. We used a test certificate, trusted as a root and as a publisher. For anything you give to others, have it signed properly instead.
- Install it with `pnputil /add-driver softsled-mcx.inf /install`.

> [!note] In our run the interface was first registered by a small program, and the driver came after pairing. Pairing from the start with only the driver should work, but hasn’t been tried.

## Changes in the extender

These are in what the extender announces, so they apply to any software extender. They’re on a test branch of SoftSled2, not in a release.

### Two different UUIDs

{obs} The root device and the extender inside it each need a UUID of their own. SoftSled2 used the one from its certificate for both, in lower case for the root and in capitals for the embedded device.

Windows 11 makes a device for each, named after its UUID, and ignores case. With the same UUID the two collide, and Windows removes the device within milliseconds. In a test with six made-up devices, the two with a shared UUID were dropped and the four others stayed. {inf} Windows 7 lets it pass, probably because it handled network devices differently.

- The embedded device keeps the UUID from the certificate.
- The root gets another one, always the same for the same extender. SoftSled2 now calculates it from the first.
- The [setup key](/protocols/ms-dtag.html#the-setup-key) depends on the root’s UUID, so it changes too. Extenders that are already paired may have to be paired again.

### No empty action list

{obs} The root device has a placeholder service, `NULL`, without actions. Its description contained an empty `<actionList />`. Windows 11 rejects the document with `0x80040500`. Leave the element out if there are no actions.

### No loopback

{obs} Only matters with the extender on the same PC as Media Center. The tool looks up the network to which the adapter belongs where it found the extender, and the loopback adapter doesn’t belong to any. Announce on `127.0.0.1` only if there’s no other address.

## The session is refused

{obs} With pairing complete, SoftSled2 connected to port 3390. Windows accepted the connection and ended it after about 20 milliseconds, on both attempts:

| Where | Value | Meaning |
|---|---|---|
| Logon error | `0xD00A0013` | `0xC00A0013` is `STATUS_CTX_LICENSE_NOT_AVAILABLE` |
| Reason for disconnecting | `0x102` (258) | `ERRINFO_LICENSE_NO_LICENSE` |

Windows counts extender sessions apart from ordinary Remote Desktop. Its licence says how many are allowed, in a value that belongs to `%SystemRoot%\ehome\mcrmgr.exe`:

```text
TerminalServices-RemoteConnectionManager-8dc86f1d-9969-4379-91c1-06fe1dc60575-MaxSessions
```

On this PC it is **0**. Windows also has the licence files of other editions, and all of these say 0 as well: Pro, Pro Education, Pro for Workstations, Enterprise, Enterprise multi-session, Education, IoT Enterprise and SE. Home and LTSC weren’t among them.

{inf} The values and the error fit together, so the licence is the reason the session is refused. A hook we tried (below) couldn’t move it from outside the running service, and the way it failed shows why.

**What to do instead:** run Media Center on a Windows version licensed for it, and the software extender on Windows 11. SoftSled2 has mostly been used with Windows 7 hosts.

### Trying to lift the licence (test only)

{obs} The value is read by `termsrv.dll` itself: it carries the policy name and the `MaxSessions` string and resolves `slc!SLGetWindowsInformationDWORD` at run time (its import table doesn’t name it, and `mcrmgr.exe` and `Mcx2Svc.dll` don’t mention the value at all). So the way to override it in one process is to hook that `slc` export inline, inside `TermService`, and return 1 for the extender value.

> [!warn] This overrides Windows’ own licence enforcement in a running service. It touches nothing on disk or in the licence store and is gone when the service restarts, but while it is loaded it weakens Remote Desktop session gating in general. It is a lab probe, not a fix.

It doesn’t work, and the reason is the useful part. We restarted `TermService`, injected the hook from a clean start, had it log every `slc` query it saw, and connected:

- After it attached, the hook logged **nothing** — `termsrv` made no `slc` query at all during the connection.
- The host refused at once anyway: `RdpCoreTS` shows `SetErrorInfo(0x102)` (`ERRINFO_LICENSE_NO_LICENSE`) and `SendLogonErrorInfoToClient(0xD00A0013)` about 3 ms after the connection — exactly as with no hook.

{inf} `termsrv` reads the extender `MaxSessions` value **once, as the service starts**, and caches it. A hook injected after the service is already running never sees the query, so it can’t change the answer, and the cached 0 refuses every extender connection. To move this gate the value would have to be non-zero *before* `termsrv` initialises — by changing the signed licence store, getting the override in at the service’s image-load time, or patching `termsrv.dll` on disk. None of that is done here.

> [!note] With the hook loaded the *client* behaves differently even though the host does not, which is easy to misread. Instead of dropping in ~20 ms, SoftSled2’s FreeRDP build ignores the licence-error PDU and waits for the RDP activation sequence, giving up after about nine seconds with `0x0002001C`, `ERRCONNECT_ACTIVATION_TIMEOUT`. The `Mcx1-` account also shows a successful logon (4624, type 3) in that window — that is RDP credential validation, which happens before the licence verdict is sent, not a sign the session was allowed. The host’s verdict never changes.

### Where the gate lives in termsrv.dll

{obs} The gate was traced in `termsrv.dll` (10.0.26100.10248) but **not patched** — no system file was changed. The licensing policy is read once, at service start, by an init routine (`sub_1800C0AE8`) through an `slc!SLGetWindowsInformationDWORD` wrapper. It reads two extender session caps and caches each to a global:

| Policy value | Cached global | Read at run time? |
|---|---|---|
| `TerminalServices-RemoteConnectionManager-ce0ad219-4670-4988-98fb-89b14c2f072b-MaxSessions` | `0x180135378` | yes — a getter, `sub_1800B9FAC`, at `0x1800BA04E` |
| `…-cd051c59-3fe7-499c-9b66-02d99dbd8d3b-MaxSessions` | `0x180135364` | no — written, never read |

{inf} So `0x180135378` is the live cap. Note the component GUID isn’t the `8dc86f1d…` [recorded above](#the-session-is-refused): that GUID isn’t in this build, and the name-to-GUID mapping changes between builds — a reason a hook that matches on the value’s *name* travels better than one tied to a GUID or an address.

A one-instruction patch at either site forces the cap to 1 (offsets are for this build only):

| Site | File offset | From | To |
|---|---|---|---|
| Init cache (VA `0x1800C1C13`) | `0xC1C13` | `8B 44 24 44` | `33 C0 FF C0` |
| Getter return (VA `0x1800BA04E`) | `0xBA04E` | `8B 05 24 B3 07 00` | `B8 01 00 00 00 90` |

> [!warn] Located, not demonstrated. This is where the gate is, not a proven bypass. `termsrv.dll` is WRP-protected and core to Remote Desktop, and what happens past the licence is untested. Patch a copy on a throwaway machine with a backup, never the live file, if at all.

{inf} The session shell itself is present: `mcrmgr.exe` launches and watches `ehshell.exe` (it even carries the string `MCRIsShellHung: ehShell is hung`), with `ehexthost.exe` as the add-in host — both are on this machine. There is no separate `Mcx2Host.exe`; the extender session runs `ehshell.exe`. So there is no missing-binary wall behind the licence — whether `ehshell` actually comes up in an extender session on Windows 11 is simply unknown, because the licence is refused before anything gets that far.

## Finding out what went wrong

{obs} The tool only shows a general error page, but it reports each step to Event Tracing for Windows.

| Provider | Tells you |
|---|---|
| `{7B7838A3-6562-4269-BB7A-97B0D9593882}`, Media Center Extender | The steps of the tool |
| `{a3eb13c7-6de6-4c59-be79-140c640e0402}`, Media Center’s own trace | Messages in plain text |
| `Microsoft-Windows-DeviceAssociationService` | Whether Windows paired with the device |
| `Microsoft-Windows-CAPI2` | The certificate check, with the policy used |

| Event of the first provider | Meaning |
|---|---|
| 500 | Extender found |
| 506 | Certificates exchanged and account created |
| 543 | No device with the interface within 120 seconds |
| 544 | Certificate exchange failed |
| 545 | Setting up the account failed |
| 555 | Setting up a periodic permissions task failed. Seen with `0x80070002`, and pairing went on |
| 573 | Windows has an entry for the network device |

The last 4 bytes of the failure events are the error code, little-endian. The meanings come from the tool’s behaviour, not from a manifest.

> [!warn] A trace or crash dump can contain the setup key, certificates and the account’s password. Don’t share one without checking it.

The account is stored with the device, as properties of `{96A13EB0-3BA1-4537-B5D8-73575C92412E}`: 1 is set to 1 once it’s paired, 2 is the account name, 3 the encrypted password and 4 its length.

## Undoing it

1. Remove the extender in Media Center.
2. Put back the original `Mcx2Prov.exe`.
3. Find the driver file with `pnputil /enum-drivers`, and remove it with `pnputil /delete-driver oemNN.inf /uninstall`.
4. Remove the certificates you added, from *Trusted Root Certification Authorities* and *Trusted Publishers*.
5. Delete the registry value, if you want.
