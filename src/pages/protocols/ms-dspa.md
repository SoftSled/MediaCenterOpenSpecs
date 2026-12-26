---
title: MS-DSPA: Property Access
nav: MS-DSPA: properties
desc: Named properties on the extender. One set describes what the device can do, and shapes the whole Media Center session. The other is volume and mute.
section: Extender protocols
order: 4
spec: https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-dspa/30db849b-5a79-4844-a2f3-140ef7e82f34
specname: [MS-DSPA]: Device Session Property Access Protocol
rev: revision 4.0, 1 June 2017
---
Over [MS-DSLR](/protocols/ms-dslr.html). The same interface is created twice: with the capabilities class on `devcaps`, and with the audio and video class on `avctrl`.

## Functions

| Handle | Function | Arguments | Result |
|---|---|---|---|
| 0 | GetStringProperty | Name (Utf8Str) | `HRESULT`, value (Utf8Str) |
| 1 | Probably SetStringProperty {inf} | | The document’s example mentions it, but nothing defines it |
| 2 | GetDWORDProperty | Name (Utf8Str) | `HRESULT`, value (u32) |
| 3 | SetDWORDProperty | Name (Utf8Str), value (u32) | `HRESULT` |

| Result | Meaning |
|---|---|
| `S_OK` (0) | Here it is |
| `S_FALSE` (1) | There is no such property |
| `E_NOTIMPL` (`0x80004001`) | Not supported |

## Audio and video properties

{ms} On `avctrl`.

| Name | Type | |
|---|---|---|
| `XspHostAddress` | String | The host’s own address, IPv4 or IPv6. SoftSled2 answers with the address it connected to |
| `IsMuted` | DWORD | 0 or 1 |
| `Volume` | DWORD | 0 to 65535 |
| `WmvTrickModesSupported` | DWORD | Read only |

## Device capabilities

On `devcaps`. The host asks for each of these at the start of the session, and Media Center turns features on or off accordingly. True is any value but 0.

The third column is what SoftSled2 answers, as an example of a set that works. *Setting* means it depends on the user’s choice.

{{capabilities}}

### Strings

| Name | Value |
|---|---|
| `NAM` | Name of the client. The document’s example is `McxClient` |
| `PRT` | Formats the device can play, see below. At most 2048 characters |
| `XTY` | Kind of extender. At most 2048 characters |
| `PBV` | Version |

`PRT`, `XTY` and `PBV` don’t exist on Vista.

> [!note] The document says `XTY` must not begin with X. An Xbox 360 answers `XBOX360XTT` {obs}.

## What the device can play

{ms} `PRT` is a UPnP `protocolInfo` list. Each entry has a transport, a MIME type and one or more profile names, which are either DLNA’s (`DLNA.ORG_PN`) or Microsoft’s (`MICROSOFT.COM_PN`):

```text
rtsp-rtp-udp:*:audio/mpeg:DLNA.ORG_PN=MP3
rtsp-rtp-udp:*:video/mpeg:MICROSOFT.COM_PN=DVRMS_MPEG2
```

The host uses it to decide whether to send a file as it is or convert it. If the only audio profile is MP3, everything else is converted to MP3 or WMV first {obs}.

| Content | Profile names |
|---|---|
| WMA | `WMABASE`, `WMAFULL`, `WMAPRO`, `WMALSL` (Microsoft, lossless) |
| MP3 and PCM | `MP3`, `WAV_PCM` (Microsoft) |
| Recorded TV, MPEG-2 | `DVRMS_MPEG2` (Microsoft) |
| WMV | `WMVHIGH_PRO`, `WMVHIGH_FULL`, `WMVHIGH_LSL` (Microsoft) |
| VC-1 Advanced Profile | `VC1_APL2_FULL`, `VC1_APL2_PRO`, `VC1_APL2_LSL`, `VC1_APL3_FULL`, `VC1_APL3_PRO` (Microsoft) |
| MPEG-4 Part 2 | `MPEG4_P2_MP4_ASP_L5_…`, `MPEG4_P2_AVI_ASP_L5_…`, `MPEG4_P2_TS_ASP_…`, each ending in `MPEG1_L3` or `AC3` for the sound (Microsoft for MP4 and AVI) |
| H.264 | `AVC_MP4_MP_HD_…`, `AVC_MP4_MP_SD_…`, `AVC_TS_MP_HD_…`, `AVC_AVI_MP_HD_L4_1_…`, each ending in `MPEG1_L3` or `AC3` |
| MPEG-1 and program streams | `MPEG1`, `MPEG_PS_NTSC`, `MPEG_PS_PAL` |

## Frame rate with GDI

{obs} When the extender uses the GDI renderer, Media Center limits its animations to 15 frames per second. A DWORD called `FPS` on the host changes that:

```text
HKLM\SOFTWARE\Microsoft\MediaCenterPeripheral\Capabilities
    FPS = REG_DWORD, frames per second
```

## Example

{obs} The host asks for `XspHostAddress`, and the extender answers `192.0.2.5`.

```hex
00 00 00 10  00 01                                    request, 16 bytes, 1 child
00 00 00 01  00 00 00 04  00 00 00 02  00 00 00 00    request 4, service 2, GetStringProperty
00 00 00 12  00 00                                    18 bytes
00 00 00 0E  58 73 70 48 6F 73 74 41 64 64 72 65 73 73   "XspHostAddress"
```

```hex
00 00 00 08  00 01                                    response, 8 bytes, 1 child
00 00 00 02  00 00 00 04                              to request 4
00 00 00 11  00 00                                    17 bytes
00 00 00 00                                           S_OK
00 00 00 09  31 39 32 2E 30 2E 32 2E 35               "192.0.2.5"
```
