# MaxSessions hook — extender RDP on Windows 11 (test only)

A feasibility probe for the licence refusal documented in
`src/pages/protocols/pairing-windows-11.md` → *The session is refused*.

With pairing complete, SoftSled2's connection to port 3390 is dropped after
~20 ms with `0xD00A0013` (`STATUS_CTX_LICENSE_NOT_AVAILABLE`) /
`ERRINFO_LICENSE_NO_LICENSE`. The extender-session allowance is a Software
Licensing policy value:

```
TerminalServices-RemoteConnectionManager-8dc86f1d-9969-4379-91c1-06fe1dc60575-MaxSessions
```

which is **0** on every modern SKU. It is read via
`slc!SLGetWindowsInformationDWORD`. `termsrv.dll` does not import that function
statically (checked with `dumpbin /imports` — it resolves it dynamically), so an
IAT hook is unreliable; this hooks the `slc.dll` export inline, which catches
every caller in the process.

The hook forces the extender `MaxSessions` value to `1`. Nothing on disk or in
the SL store changes; the override lives only until the hosting process restarts.

> Lab experiment on one PC (Win 11 Pro 26300). It overrides Windows licence-policy
> enforcement in a running service. Expect it may **not** be enough — the licence
> is probably one of several gates. See "If it doesn't work".

## Files

| File | |
|---|---|
| `slmaxhook.cpp` | The hook DLL. Self-contained inline hook (unhook / call / rehook), no external libs |
| `sltest.cpp` | Proves the hook works in-process, no elevation, no TermService |
| `inject.cpp` | Finds TermService's svchost and LoadLibrary's the DLL into it |
| `do_inject.cmd` | Stages the DLL where NetworkService can read it, grants access, injects. Run elevated |
| `build.cmd` | Builds all three, x64 |

## Build

Open an **x64 Native Tools Command Prompt for VS** and run `build.cmd`.
No Detours / MinHook needed.

## Verify the hook (no elevation)

```
sltest.exe
```

Expected on a box where extenders aren't licensed:

```
before hook: hr=0x00000000  MaxSessions=0
after  hook: hr=0x00000000  MaxSessions=1
```

## Inject into TermService

TermService runs as NetworkService in its own svchost, so injection needs
elevation and the DLL must be readable by NetworkService. `do_inject.cmd` handles
both. From an elevated prompt (or via a UAC elevation):

```
do_inject.cmd
```

It writes `inject_out.txt`; look for `LoadLibraryW ok ... Hook is live`.
The hook logs via `OutputDebugString` — to see `slmaxhook: forced ...MaxSessions
-> 1`, run **DebugView** (Sysinternals) elevated with *Capture > Capture Global
Win32*, since the service is in session 0.

Then make SoftSled2 connect to port 3390 and watch whether the session gets past
`0xD00A0013`.

## Revert

The hook is only in memory:

```
sc stop TermService && sc start TermService
```

(Ends any RDP sessions — fine on a test box.) Re-inject to test again.
Optionally delete `C:\Windows\Temp\slmaxhook.dll`.

## If it doesn't work

- **DebugView shows `forced ...MaxSessions -> 1` during the attempt, but the
  session is still refused** → MaxSessions wasn't the only gate. Next suspects: a
  WinStation/EH-Tcp policy check, or the `Mcx1-...` account's rights for the
  extender session type. Capture `RemoteConnectionManager` and `CAPI2` ETW during
  the attempt and see where it now fails.
- **The forced line does *not* appear during the attempt** → RCM read and cached
  MaxSessions at service start, so a late injection can't help. You'd need the
  hook present before TermService starts (image-load-time injection, or a
  debugger set to break on `slc.dll` load); stopping the service kills the
  svchost and the hook with it.
- **`OpenProcess` access denied even when elevated** → the svchost is protected;
  try again as SYSTEM (e.g. `psexec -s -i`).

## Notes

- The name match is loose (`RemoteConnectionManager` + `MaxSessions`) so it
  survives the category GUID changing between builds. It forces `1`, not a large
  number, to stay as close to "one extender session" as possible.
- Self-contained hook is not fully thread-safe across the brief unhooked window;
  fine for a feasibility test where the lookup happens once per connection.
- This weakens RDP session gating in that process while loaded. Revert when done.
- Not part of the docs site build — experiment code. Move or delete it freely.
