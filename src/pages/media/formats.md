---
title: Formats: H.264, MPEG-2 and audio
nav: Formats and SDP
desc: What the host’s SDP offers for each kind of video and sound, how to read it, and what a decoder needs.
section: Media streaming
order: 2
---
{obs} The SDP for television and video lists **every format the host could send**, not the one it will send. The payload type of each packet says which one it is.

> [!warn] The format can change in the middle of a stream, for instance at a channel change or an advertisement. Look at the payload type of every packet, not just the first.

## Payload types for TV and video

These numbers are from one host. Read the real ones from the SDP.

| Type | Stream | Encoding | Content |
|---|---|---|---|
| 96, 98, 100, 102 | Audio | `vnd.ms.wm-MPA/90000` | MPEG audio, layer 1 or 2, mono or stereo |
| 104, 106, 108 | Audio | `vnd.ms.wm-AC3/48000` | Dolby Digital, 2, 4 or 6 channels |
| 110, 112, 114, 116 | Audio | `x-wmf-pf/1000` | PCM: 48 or 44.1 kHz, stereo or 5.1 |
| 118, 120, 122, 124 | Audio | `x-wmf-pf/1000` | Dolby Digital in Windows Media form: 48 or 96 kHz, stereo or 5.1 {inf} |
| 126, 0 | Video | `vnd.ms.wm-MPV/90000` | MPEG-1 and MPEG-2 |
| 2, 4 | Video | `x-wmf-pf/1000` | H.264, at 720×480 and 1280×720 |
| Each of these + 1 | Both | `rtx` | [Retransmissions](/media/rtp.html#retransmission) of that type |

> [!warn] After 127 the host carries on at 0. Those are still dynamic types: 0 isn’t PCMU here, whatever RFC 3551 says. Some RTP libraries need to be told.

All of them carry the same [Windows Media payload header](/media/rtp.html). Only then do the formats differ.

### The rest of the SDP

```text
m=audio 0 RTP/AVPF 96 97 98 99 … 125
b=AS:197
a=control:audio
a=mid:1
a=rtpmap:104 vnd.ms.wm-AC3/48000/2
a=rtpmap:105 rtx/48000
a=fmtp:105 apt=104;rtx-time=20000
a=rtcp-fb:* nack
a=rtcp-fb:* bfr 101
a=trans-rate-adapt.dlna.org:1
a=key-mgmt:wmdrm …

m=video 0 RTP/AVPF 126 127 0 1 2 3 4 5
b=AS:6292
a=control:video
a=mid:2
```

| Line | Meaning |
|---|---|
| `apt`, `rtx-time` | Which type this one repeats, and for how many milliseconds the host keeps packets |
| `rtcp-fb:* nack` | You may ask for lost packets |
| `rtcp-fb:* bfr 101` | You should send [buffer reports](/media/rtp.html#buffer-fullness-reports) |
| `trans-rate-adapt.dlna.org:1` | The host can lower the bit rate |
| `contentFeatures.dlna.org` | For US television: `DLNA.ORG_PN=WMDRMND_MPEG_ES_NTSC_XAC3` |

## `x-wmf-pf`: formats described by Windows Media

H.264 and PCM have no encoding name of their own. The `fmtp` line has a MIME type and a `config` string that is a DirectShow media type, split up with slashes:

```text
config=<major type>/<fixed size>/<temporal compression>/<sample size>/<format type>/<format block in hex>
```

| Field | H.264 | PCM |
|---|---|---|
| MIME type | `video/vnd.avi;codec="H264"` | `audio/vnd.wave;codec=1` |
| Major type | `73646976-0000-0010-8000-00AA00389B71` (video) | `73647561-0000-0010-8000-00AA00389B71` (audio) |
| Format type | `F72A76A0-EB0A-11D0-ACE4-0000C0CC16BA` (VideoInfo2) | `05589F81-C356-11CE-BF01-00AA0055595A` (WaveFormatEx) |
| Format block | `VIDEOINFOHEADER2`, with a `BITMAPINFOHEADER` that says `H264` | `WAVEFORMATEX` |

The RTP clock of `x-wmf-pf` is **1000 Hz**, not 90,000.

## H.264

- The stream is in **Annex B** form: start codes `00 00 00 01`, not lengths.
- Each picture starts with an access unit delimiter (type 9). SPS and PPS are repeated in the stream before key frames, so there’s no need for them in the SDP.
- The size in the SDP is only a label: take the real one from the SPS.
- The RTP packets follow the Windows Media payload format, **not** RFC 6184. There are no FU-A or STAP-A packets. A standard H.264 depacketiser produces garbage.
- Start decoding at a packet with the S bit, and wait for the next one after a loss.

Key frame packet of a real stream: [taken apart byte by byte](/media/rtp.html#a-real-packet).

### Getting H.264 at all

1. Say `MCExtender/1.50.0.0` or similar in [`User-Agent`](/media/rtsp.html#headers-on-every-request).
2. List H.264 profiles such as `AVC_MP4_MP_HD_AC3` in the [`PRT` capability](/protocols/ms-dspa.html#what-the-device-can-play).

## MPEG-2

- `vnd.ms.wm-MPV`: an MPEG elementary stream, clock 90,000 Hz. The same type covers MPEG-1, so look at the sequence extension.
- Pictures arrive in **decoding order**. With B pictures, that isn’t the order to show them in: use the [presentation time](/media/rtp.html#which-time-to-use), not the RTP time stamp.
- Much of television is interlaced. SoftSled2 deinterlaces MPEG-2 with FFmpeg’s yadif filter.

## Audio

| Encoding | What you get |
|---|---|
| `vnd.ms.wm-MPA` | Whole MPEG audio frames. `fmtp` has `layer`, `mode`, `samplerate` and `bitrate` |
| `vnd.ms.wm-AC3` | Whole Dolby Digital frames |
| `x-wmf-pf`, PCM | Samples as described by the `WAVEFORMATEX` |
| `wma` | See below |
| `MPA`, for MP3 music | RFC 2250. Skip its 4-byte header |

PCM takes far more bandwidth than the others and is the first to suffer without buffer reports: it dropped to 17–20% of the needed speed.

## Music

A music file gets an SDP with one stream and one format. For WMA:

```text
s=Title of the track
b=AS:129
a=range:npt=0-169.040
a=type:notstridable
m=audio 0 RTP/AVPF 96 97
a=rtpmap:96 wma/1000/2
a=fmtp:96 version=STD;profile=1;samplesize=16;samplerate=44100;blocksize=5945;bitrate=128016;preroll=1579;config=008800000f00e55c0000
a=predecbufsize.dlna.org:25267
a=rtcp-fb:96 nack
```

| Field | For the decoder |
|---|---|
| `blocksize` | `nBlockAlign`. A WMA decoder needs exactly this much per call |
| `bitrate` | Divided by 8, `nAvgBytesPerSec` |
| `config` | The extra data after `WAVEFORMATEX` |
| `range` | The length, in seconds |

There’s no `bfr` line here.
