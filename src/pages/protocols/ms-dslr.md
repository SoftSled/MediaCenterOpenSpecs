---
title: MS-DSLR: Lightweight Remoting
nav: MS-DSLR: remoting
desc: The remote call layer under session monitoring, properties and media control. Small, big-endian, and the same in both directions.
section: Extender protocols
order: 2
spec: https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-dslr/3caf1dcc-1d3d-482b-a6bc-9fa9579c91ea
specname: [MS-DSLR]: Device Services Lightweight Remoting Protocol
rev: revision 3.0, 1 June 2017
---
## Tags

{ms} Everything is a tag, and a tag can hold other tags (§2.2.1). All numbers are **big-endian**.

| Offset | Size | Field |
|---|---|---|
| 0 | 4 | Payload size, of this tag only, not its children |
| 4 | 2 | Number of children |
| 6 | *n* | Payload |
| 6 + *n* | | Children, one after another |

## A request

A dispatcher tag of 16 bytes, with one child that holds the arguments (§2.2.2).

| Offset | Size | Field | |
|---|---|---|---|
| 0 | 4 | Payload size | 16 |
| 4 | 2 | Children | 1 |
| 6 | 4 | Calling convention | 1 request, 2 response, 3 one-way |
| 10 | 4 | Request handle | Chosen by the caller, repeated in the response |
| 14 | 4 | Service handle | 0 is the dispenser, which creates the others |
| 18 | 4 | Function handle | Which function of that service |
| 22 | 4 | Argument size | |
| 26 | 2 | Children | 0 |
| 28 | *n* | Arguments | One after another, no padding |

## A response

| Offset | Size | Field | |
|---|---|---|---|
| 0 | 4 | Payload size | 8 |
| 4 | 2 | Children | 1 |
| 6 | 4 | Calling convention | 2 |
| 10 | 4 | Request handle | From the request |
| 14 | 4 | Result size | |
| 18 | 2 | Children | 0 |
| 20 | 4 | Result | `HRESULT` |
| 24 | *n* | Results | If the function has any |

A one-way call (3) gets no response.

## The dispenser

Service 0 always exists and has two functions.

| Function | Document | On the wire {obs} | Arguments |
|---|---|---|---|
| CreateService | 1 | **0** | Class id (GUID), service id (GUID), service handle (u32): 36 bytes |
| DeleteService | 2 | **1** | Service handle (u32) |

> [!warn] The document and its own example both give 1 and 2 (§2.2.2.1, §4.2). A real host sends 0 and 1. Use 0 and 1.

The caller chooses the new service’s handle. Handles belong to one channel: `avctrl` and `McxSess` can both have a service 1.

### Example

{obs} The host creates the media control service, with handle 1.

```hex
00 00 00 10  00 01                                    16 bytes, 1 child
00 00 00 01  00 00 00 01                              request, handle 1
00 00 00 00  00 00 00 00                              dispenser, CreateService
00 00 00 24  00 00                                    36 bytes, no children
18 C7 C7 08 C5 29 46 39 A8 46 58 47 F3 1B 1E 83       class: media control
60 1D F4 77 89 B6 43 B4 95 BC 50 E8 DF EF 12 EB       service: media control
00 00 00 01                                           new service handle
```

The answer is S_OK:

```hex
00 00 00 08  00 01                                    8 bytes, 1 child
00 00 00 02  00 00 00 01                              response, to request 1
00 00 00 04  00 00                                    4 bytes, no children
00 00 00 00                                           S_OK
```

## In an RDP channel

{obs} On the wire each message has the usual 8-byte RDP channel header in front, which is **little-endian**: the message length, then flags. For a message that fits in one piece the flags are `0x13` (first, last, show protocol).

```hex
18 00 00 00  13 00 00 00
```

> [!note] Many RDP libraries add this header for you. If yours does, adding it again breaks every message.

## Types

{ms} §2.2.1.

| Type | Encoding |
|---|---|
| BYTE, WORD, DWORD, DWORD64 | 1, 2, 4 and 8 bytes, big-endian |
| GUID | First three parts big-endian, last eight bytes as they are. This isn’t the layout .NET’s `Guid.ToByteArray` gives |
| Utf8Str | Length in bytes (u32), then UTF-8 without a terminator |
| Blob | Length (u32), then the bytes |

## Error codes

{ms} Facility 0x817, all of the form `0x8817xxxx`.

| Code | Meaning | Code | Meaning |
|---|---|---|---|
| `0x8817000E` | Out of memory | `0x88170106` | Out of handles |
| `0x88170057` | Invalid argument | `0x88170107` | Service was released |
| `0x88174003` | Invalid pointer | `0x88170108` | Invalid calling convention |
| `0x88174005` | Failed | `0x88170109` | Invalid request handle |
| `0x8817FFFF` | Unexpected | `0x8817010A` | Invalid stub handle |
| `0x88170100` | Proxy not found | `0x8817010B` | Aborted |
| `0x88170101` | Stub not found | `0x8817010C` | Invalid operation |
| `0x88170102` | Invalid settings | `0x8817010D` | Invalid tag operation |
| `0x88170103` | Wrong number of children | `0x8817010E` | No more children |
| `0x88170104` | Invalid function | `0x8817010F` | Tag seek error |
| `0x88170105` | Too long | `0x88170110` | Send buffer too small |
| | | `0x88170111` | Disconnected |

## Both directions

Either side can call the other. The host is the caller for nearly everything, but [media events](/protocols/ms-dmct.html#events) go the other way: the extender creates a service on the host and calls that.
