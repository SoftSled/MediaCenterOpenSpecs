---
title: RTP packets, timing and feedback
nav: RTP packets and feedback
desc: The payload header in front of every piece of media, the clock that keeps sound and picture together, and the reports the host needs from you.
section: Media streaming
order: 3
---
## The payload header

{ms} Defined in *RTP Payload Format for Windows Media Audio and Video* (Microsoft, 2004, §3.6), a separate document from the Open Specifications. After the RTP header comes this one, with a varying length. All numbers are big-endian. Three groups of flags say which fields are there, and the fields come in the order of the tables.

### First: about the packet

| Bit | Name | When set |
|---|---|---|
| `0x80` | ST | A 32-bit send time follows |
| `0x40` | CP | A 64-bit NTP time and a 32-bit RTP time follow |
| `0x20`, `0x10`, `0x08` | R1–R3 | Reserved. A 32-bit field for each |
| `0x04`, `0x02` | | Not used |
| `0x01` | B2P | The second group follows |

### Second: about the piece of media

| Bit | Name | Meaning |
|---|---|---|
| `0xC0` | F | 0 middle, 1 first, 2 last piece of a unit, 3 a whole unit |
| `0x20` | OP | A 16-bit offset follows, counted from its own end to the end of this payload. Another payload may come after it |
| `0x10` | S | Sync point: decoding can start here. The document says it only counts when F is 0 or 3, but hosts set it on first pieces too {obs} |
| `0x08` | D1 | Something is missing before this |
| `0x04` | D2 | This can be dropped |
| `0x02` | E | Encrypted |
| `0x01` | B3P | The third group follows |

### Third: times and extensions

| Bit | Name | When set |
|---|---|---|
| `0x80` | D3 | A 32-bit decoding time follows |
| `0x40` | P | A 32-bit presentation time follows |
| `0x20` | N | A 64-bit NPT follows, in units of the RTP clock |
| `0x10` to `0x02` | R6–R9 | Reserved. A 32-bit field for each |
| `0x01` | X | Extensions follow |

An extension is a byte with its type (low 7 bits, `0x80` marks the last one), a byte with its length, and the data.

## Which time to use

{obs} There are up to four times in a packet, and only one is good for keeping sound and picture together.

| Source | Use it? |
|---|---|
| **Extension type 4** | **Yes.** The first 8 bytes are the presentation time in units of 100 ns, **little-endian**, on one clock for both streams. It was on every unit we saw |
| NPT | As a fallback. The position in the content, in units of the RTP clock: milliseconds for `x-wmf-pf` |
| RTP time stamp | No: it’s when the data was sent, not when to show it |
| Send time (ST) | No |

## A real packet

{obs} The first piece of an H.264 key frame, after the RTP header:

```hex
C1                                      ST, CP, second group follows
00 8D FD 5C                             send time
00 00 24 40 AD 83 CA 24  00 8D FD 5C    NTP and RTP time
59                                      first piece, sync point, discontinuity, third group follows
21                                      NPT and extensions follow
00 00 00 00 00 00 10 90                 NPT: 4,240 ms
84 09                                   last extension, type 4, 9 bytes
00 F9 86 02 00 00 00 00  01             42,400,000 × 100 ns = 4.24 s
00 00 00 01 09 10                       H.264: access unit delimiter
...
00 00 00 01 27 64 00 1F ...             H.264: SPS, High profile, level 3.1
```

Both clocks say 4.24 seconds. The next piece of the same picture has `18` in the second group: middle, sync point, discontinuity.

## Putting it together

1. Sort by sequence number, and drop what is older than the last `RTP-Info`.
2. Collect pieces from F = 1 to F = 2. F = 3 is a unit by itself.
3. With OP, there may be another payload in the same packet, after the given offset. It has its own header, which starts at the **second** group.
4. If a piece is missing, throw the whole unit away. For video, skip to the next unit with S.
5. Take the time from the first piece.

## Retransmission

{obs} The SDP offers `nack` feedback and `rtx` payload types, and says the host keeps packets for 20 seconds. If that follows RFC 4585 and RFC 4588 {inf}, you name the lost sequence numbers, and the packets come again with the `rtx` payload type and the original sequence number in the first two bytes. SoftSled2 doesn’t use it, so we haven’t seen it work.

## RTCP

{obs} About every 100 ms, send one compound packet for each stream: receiver report, SDES with a CNAME, and a buffer fullness report. Use the `rtcp-fb-ssrc` from [SETUP](/media/rtsp.html#setup) as the sender. The host sends no sender reports, so there’s nothing to synchronise with there.

## Buffer fullness reports

{obs} The host sends as fast as your buffer allows, and knows that only from this report. The format was worked out from a capture of an Xbox 360. **A constant isn’t enough:** the Xbox reports how full each buffer really is, close to the target for sound and 3,200 to 4,200 ms for video. SoftSled2 sends the real value for sound. For video it gets by with a value that climbs to the target.

40 bytes, big-endian:

| Offset | Size | Field | Value |
|---|---|---|---|
| 0 | 1 | Version, format | `0x83` |
| 1 | 1 | Packet type | 205, transport feedback |
| 2 | 2 | Length | 9 |
| 4 | 4 | Sender SSRC | `rtcp-fb-ssrc` |
| 8 | 4 | Media SSRC | `ssrc` |
| 12 | 4 | Unknown | `0x044F5200` for audio, `0x17BD922B` for video |
| 16 | 4 | Unknown | `0x03E80000` for audio, `0x17700000` for video |
| 20 | 2 | Buffer fill | Milliseconds |
| 22 | 2 | | `0xFFFF` |
| 24 | 2 | Next sequence number expected | |
| 26 | 2 | | 0 |
| 28 | 8 | | 0 |
| 36 | 2 | | `0xFFFF` |
| 38 | 2 | Target buffer | Milliseconds, the same as `TD` in SETUP |

The Xbox varies the two unknown fields a little. These values, copied from it, work as constants. If you know what they mean, [tell us](/differences.html).
