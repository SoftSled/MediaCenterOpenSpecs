---
title: MS-DSMN: Session Monitoring
nav: MS-DSMN: session
desc: Tells the extender that Media Center has started, is still alive, or has ended and why. Also delivers the remote control’s key bindings.
section: Extender protocols
order: 3
spec: https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-dsmn/7b8b3bf6-7515-4f2e-9ea9-8ae95ec34647
specname: [MS-DSMN]: Device Session Monitoring Protocol
rev: revision 7.0, 1 June 2017
---
Channel `McxSess`, over [MS-DSLR](/protocols/ms-dslr.html). The host calls, the extender answers.

## Functions

| Handle | Function | Arguments | Result | |
|---|---|---|---|---|
| 0 | ShellDisconnect | Reason (u32) | `HRESULT` | {ms} |
| 1 | ShellIsActive | None | `HRESULT` | {ms} |
| 2 | Heartbeat | Screen saver flag (u32) | `HRESULT` | {ms} |
| 3 | GetQWaveSinkInfo | None | `HRESULT`, is running (u32), port (u32) | {ms} |
| 4 | Binding table | [See below](#binding-table) | `HRESULT` | {obs} |

> [!warn] SoftSled2’s code has handles 1 and 2 the other way round. It answers both with S_OK, so nothing breaks, but don’t copy the names from there. A call with a 4-byte argument is a heartbeat.

## Session life

{ms} The usual order is ShellIsActive, GetQWaveSinkInfo, then a heartbeat every 5 seconds, and ShellDisconnect at the end.

| State | Leaves it when |
|---|---|
| Start | ShellIsActive arrives: the interface is ready, so stop showing “connecting” |
| Shell running | ShellDisconnect arrives, or 60 seconds pass without a heartbeat |
| Finished | |

**Screen saver flag.** Not zero means the host is showing something that the extender’s own screen saver mustn’t cover. Windows 7 and later also send an extra heartbeat whenever the flag is 1.

**GetQWaveSinkInfo** asks whether the extender runs a qWAVE sink for measuring the network. Answering “not running” with port 2177 works {obs}.

## Disconnect reasons

{ms} §2.2.4. Worth showing to the user: several of these are things only they can fix.

| Reason | Meaning |
|---|---|
| 0 | The shell ended unexpectedly |
| 1 | Unknown (no longer used) |
| 2 | Could not initialise |
| 3 | The shell stopped responding |
| 4 | Unauthorised interface in the session |
| 5 | The user isn’t allowed: the extender was disabled on the host |
| 6 | The certificate is invalid |
| 7 | The shell can’t be started |
| 8 | The monitoring thread can’t be started |
| 9 | The message window can’t be created |
| 10 | The Terminal Services session can’t be started |
| 11 | Plug and Play failed |
| 12 | The certificate isn’t trusted |
| 13 | The product registration has expired |
| 14 | The PC is going to sleep or shutting down |
| 15 | The user closed the session |

## Binding table

{obs} Function 4 isn’t in Microsoft’s document. The host sends it once, early in the session. It says which keys to press for each remote control command. The decoded contents are in [Key bindings](/keybinds.html#what-an-extender-sends).

| Offset | Size | Field | Seen |
|---|---|---|---|
| 0 | 4 | Version | `0x00010001` |
| 4 | 4 | Number of commands, *n* | 76 |
| 8 | 4 | Number of scan codes in total, *m* | 155 |
| 12 | 8 × *n* | For each command: id (u32), number of keys (u32) | |
| 12 + 8*n* | 4 × *m* | Scan codes (u32), all commands one after another | |

All big-endian, 1,240 bytes for the table above. Commands come in the order 1–30, 43–58, 31–42, 59–76, so match on the id. A command can have no keys at all: 45 and 51 do.

**Scan codes** are PS/2 set 1, with two flags:

| Bits | Meaning |
|---|---|
| `0x000000FF` | Scan code |
| `0x00010000` | Extended key (`E0` prefix) |
| `0x01000000` | The low byte is an ASCII character, not a scan code |

Keys are listed in the order to press them. Release them in the opposite order.

> [!warn] The child tag that holds the table gives a payload size of `0xFDFF`, which is wrong. Take the length from the counts instead.
