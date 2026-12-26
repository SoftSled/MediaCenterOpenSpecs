---
title: MS-DMCT: Media Control
nav: MS-DMCT: media control
desc: The host’s remote control for the extender’s player: open this address, start here at this speed, pause, where are you.
section: Extender protocols
order: 5
spec: https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-dmct/fe37aa27-1c89-4ee4-94fd-45c159e04e49
specname: [MS-DMCT]: Device Media Control Protocol
rev: revision 4.0, 1 June 2017
---
Channel `avctrl`, over [MS-DSLR](/protocols/ms-dslr.html). The host calls, the extender plays. The stream itself is on the [RTSP pages](/media/rtsp.html).

## Functions

| Handle | Function | Arguments | Result after the `HRESULT` |
|---|---|---|---|
| 0 | OpenMedia | URL (Utf8Str), surface id (u32), timeout in seconds (u32) | |
| 1 | CloseMedia | | |
| 2 | Start | Start time (u64), use optimised preroll (u64), requested rate (u32), available bandwidth (u64) | Granted rate (u32) |
| 3 | Pause | | |
| 4 | Stop {obs} | | |
| 5 | GetDuration | | Duration (u64) |
| 6 | GetPosition | | Position (u64) |
| 7 | Unknown | | |
| 8 | RegisterMediaEventCallback | Class id (GUID), service id (GUID) | Cookie (u32) |
| 9 | UnregisterMediaEventCallback | Cookie (u32) | |

The document lists Stop in its overview but never defines it. A host does send 4.

> [!warn] Units differ. Start takes **milliseconds**, but GetPosition answers in **10 ms** steps.

## OpenMedia

{ms} The timeout is more than 5 seconds: 30 for local content, 45 for online content.

| Result | Meaning |
|---|---|
| `0x80070002` | File not found |
| `0x80004007` | Invalid request |
| `0x800DFF01` | Invalid stream |
| `0xC0000004` | This stream type isn’t supported (DRM) |
| `0x800D0003` | Unsupported stream type |
| `0x80099702` | The extender needs a firmware update |
| `0x80099703` | The extender needs an H.264 codec pack |
| `0x800B0000` | No RTSP connection |

Vista doesn’t know the firmware and codec pack results.

## Start

- **Start time**: milliseconds from the beginning. All bits set means “carry on from where you are”.
- **Requested rate**: the document says an unsigned number. On the wire it’s a 32-bit **float** {obs}: `0x3F800000` is normal speed.
- **Available bandwidth**: bits per second.

Rates seen are 1, 2, 3, 10, 20, 50 and 100, and the same negative for rewind.

### What a player has to get right {obs}

- The first Start can arrive before RTSP setup has finished. Keep it, and send one PLAY when the streams are ready.
- Media Center repeats Start during playback, with the current position, as a kind of heartbeat. Treat a start time within 2 seconds of the current position as “keep going”. For music, allow only 20 ms.
- Don’t turn those repeats into RTSP PLAY requests. A second PLAY that changes nothing ends the stream.
- Answer GetDuration truthfully. With 0, music can’t be searched.

## Events

{ms} The extender reports events by calling back. The host registers a class id and service id, and the extender creates that service **on the host** and calls function 0, `OnMediaEvent`, with an error code (u32) and a media state (u32).

| State | Name | When |
|---|---|---|
| `0x01` | BUFFERING_STOP | Enough is buffered to play |
| `0x02` | END_OF_MEDIA | The end was reached |
| `0x03` | RTSP_DISCONNECT | The RTSP connection was lost |
| `0x05` | PTS_ERROR | A time stamp is more than 200 ms early or 2,000 ms late |
| `0x06` | UNRECOVERABLE_SKEW | Sound and picture are too far apart: 500 ms at opening, 3,500 ms later |
| `0x0B` | DRM_LICENSE_ERROR | |
| `0x0E` | DRM_LICENSE_CLEAR | |
| `0x0F` | DRM_HDCP_ERROR | |
| — | DRM_HDCP_CLEAR | Named in the document, without a value |
| `0x11` | FIRMWARE_UPDATE | |

What the host does with them:

- **END_OF_MEDIA**: goes to the next item, or stops.
- **UNRECOVERABLE_SKEW**: seeks 10 ms forward to make the player start afresh. It ignores a repeat within 1,000 ms, and gives up after 15,000 ms.

## States

{ms} Start → Ready → Play ↔ Pause → Finish. OpenMedia leads to Ready, and CloseMedia ends it from anywhere.

## DRM registration on the same channel

{obs} The host also creates the [MS-DRMRI](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-drmri/2f31ff50-0679-4ec5-bd76-0bb855687128) service here: RegisterTransmitterService (0), UnregisterTransmitterService (1) and InitiateRegistration (2). An extender that can’t play protected content still has to answer.
