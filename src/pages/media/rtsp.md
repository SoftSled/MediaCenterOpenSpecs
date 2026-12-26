---
title: RTSP in extender sessions
nav: The RTSP session
desc: How a Media Center host streams TV, video and music to an extender: the requests, the headers it depends on, seeking, trick play and the end of a stream.
section: Media streaming
order: 1
---
{obs} Unless marked otherwise, everything here was observed between SoftSled2 and Windows 7 hosts. The host’s side is the Windows Media Player network sharing service (`WMPNss`), which builds on [MS-RTSP](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-rtsp/80928bae-fa7a-4006-83ce-0d1909eac0d8) and Microsoft’s [DLNA extensions](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-dlnhnd/a12b022a-b793-46b2-aaa9-6100611b5038), and speaks to nobody in quite the way it speaks to an extender.

The address comes in [OpenMedia](/protocols/ms-dmct.html#openmedia):

```text
rtsp://192.0.2.10:8554/McxDMS/Mcx1-HOST/?mediaid=00000000-0000-0000-0000-000000000000&WMDRMND=0
```

## The dialogue

Control runs over TCP on port 8554. Media runs over UDP.

| Step | Request | Notes |
|---|---|---|
| 1 | `DESCRIBE` | The answer is an SDP of around 7 KB for television. [What’s in it](/media/formats.html) |
| 2 | `SETUP` audio, `SETUP` video | Each takes nearly a second on a real host. One session covers both |
| 3 | `PLAY` | Once. Media starts within milliseconds |
| 4 | Keep-alive | Every 20 seconds |
| 5 | `PAUSE`, `PLAY` | To pause, seek or change speed |
| 6 | `TEARDOWN` | |

The host lists the audio stream first, with the control addresses `audio` and `video`.

### Headers on every request

```text
User-Agent: MCExtender/1.50.0.0
Accept-Language: en-us, *;q=0.1
Supported: com.microsoft.wm.srvppair, com.microsoft.wm.sswitch, com.microsoft.wm.eosmsg,
           com.microsoft.wm.predstrm, com.microsoft.wm.fastcache, com.microsoft.wm.locid,
           com.microsoft.wm.rtp.asf, dlna.announce, dlna.rtx, dlna.rtx-dup,
           com.microsoft.wm.startupprofile
```

(One header on the wire: the line breaks in `Supported` are only here to make it readable.)

- **`User-Agent` decides which formats you get.** `1.50` is the family the Xbox 360 uses. A Linksys extender says `1.0.0.0`, and apparently isn’t offered H.264 {inf}.
- `com.microsoft.wm.eosmsg` asks for a message at the [end of the stream](#end-of-the-stream).

### SETUP

```text
SETUP rtsp://192.0.2.10:8554/McxDMS/Mcx1-HOST/audio?... RTSP/1.0
Transport: RTP/AVPF/UDP;unicast;client_port=4900-4901
Blocksize: 1450
Buffer-Info.dlna.org: dejitter=6624000;CDB=6553600;BTM=0;TD=2000;BFR=1
```

```text
Transport: RTP/AVPF/UDP;unicast;client_port=4900-4901;server_port=50004-50005;ssrc=be295b4d;rtcp-fb-ssrc=b77337eb;mode=PLAY
Session: 1234567890123456789
```

| Part | Meaning |
|---|---|
| `ssrc` | What the host’s packets carry |
| `rtcp-fb-ssrc` | What **you** must use as sender in your RTCP packets |
| `server_port` | The same pair for both streams, so tell them apart by SSRC |
| `CDB` | Size of your buffer in bytes. SoftSled2 uses 6,553,600 or 39,321,600 |
| `TD` | Your target buffer in milliseconds |
| `BFR=1` | You will send [buffer fullness reports](/media/rtp.html#buffer-fullness-reports) |

> [!warn] With `BFR=0`, or without real reports, the host sends at about a fifth of the speed needed for playback.

### PLAY

```text
PLAY rtsp://192.0.2.10:8554/McxDMS/Mcx1-HOST/?... RTSP/1.0
Session: 1234567890123456789
Scale: 1.000
```

```text
Scale: 1
Speed: 1
Range: npt=0-
RTP-Info: url=audio;seq=21936;rtptime=43906, url=video;seq=17774;rtptime=24759
```

- Always send `Scale`. Without it, a resume jumped about 30 seconds ahead.
- Don’t send `Speed`.
- Send `Range` only to seek.

## Seeking

`PAUSE`, then `PLAY` with a `Range`. Both can be sent at once, without waiting in between, and take about 20 ms together.

```text
Range: npt=46.560-
```

Packets from before the seek keep arriving for a moment. Drop everything with a sequence number before the `seq` in the new `RTP-Info`.

## Pause and trick play

- **Pausing while paused** is answered with 400. Keep track of the state yourself.
- **Fast forward and rewind** happen on the host: ask for them with `Scale`, negative for rewind. The host sends selected pictures, and no sound at any speed but 1.
- The [speeds Media Center asks for](/protocols/ms-dmct.html#start) are 1, 2, 3, 10, 20, 50 and 100.
- **Music can’t do this**: its SDP says `a=type:notstridable`.

## End of the stream

The host tells you in one of two ways. Answer both with 200 and the same `CSeq` and `Session`, play what you still have buffered, and then report [END_OF_MEDIA](/protocols/ms-dmct.html#events).

```text
ANNOUNCE ...
Event-Type.dlna.org: 2000
```

```text
SET_PARAMETER ...
X-Notice: 2101 "End-of-Stream Reached"
Content-Type: application/x-wms-extension-cmd

EOF: true
```

## What the host says about itself

`Server: WMPNss/12.00.7601.23403` on Windows 7 with SP1. Its `Supported` header leaves out `locid`, `rtp.asf` and `startupprofile` and adds `com.microsoft.wmdrm-nd`. The answers also have `X-Playlist-Gen-Id`, `Cache-Control` and `Content-Base`.
