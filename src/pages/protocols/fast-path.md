---
title: Fast-path video updates
nav: Fast-path video (0x0D)
desc: How the host tells an extender in GDI mode where the video goes and how to zoom it. An RDP fast-path update that isn’t in any document we know.
section: Extender protocols
order: 9
---
{obs} With the GDI renderer there’s no visual tree to put the video in. Instead the host sends a fast-path update with code `0x0D`, which standard RDP clients ignore. The host uses it when the extender reports the [capability](/protocols/ms-dspa.html#device-capabilities) `SUP`.

With `SUP` the interface also arrives as 32-bit bitmaps with an alpha value for every pixel, so it can be drawn over the video.

## Layout

| Offset | Size | Byte order | Field |
|---|---|---|---|
| 0 | 4 | | `0D 00 00 00` |
| 4 | 4 | Little | Body length |
| 8 | 4 | Big | Version, 2 |
| 12 | 4 | Big | Inner length: body length − 8 |
| 16 | 4 | Big | Inner length − 8 |
| 20 | 4 | Big | Type |
| 24 | | Big | Depends on the type |

The first two fields are RDP’s, the rest is Media Center’s, which explains the change in byte order.

| Type | Total size | What |
|---|---|---|
| 1, 2 | 24 | Heartbeats, nothing after the header {inf} |
| 3 | 32 | Where the video goes |
| 4 | 28 | Zoom |
| 5 | 44 | Play an interface sound from a slot |
| 6 | Varies | The data of an interface sound |
| 7 | 28 | Stream start {inf}. The value is 5 |

## Type 3: position

| Offset | Size | Field |
|---|---|---|
| 24 | 2 | x |
| 26 | 2 | y |
| 28 | 2 | Width |
| 30 | 2 | Height |

In pixels of the session’s desktop. Scale them if you show the session at another size.

## Type 4: zoom

A u32 at offset 24. The user steps through these with the Zoom button or [[Ctrl+Shift+Z]].

| Value | Mode |
|---|---|
| 0 | Normal |
| 1 | Stretch the sides |
| 2 | Stretch top and bottom, cropping what doesn’t fit |
| 3 | Dynamic: the sides are stretched more than the middle |

> [!warn] SoftSled2’s decoder uses this table, but a comment in the same file has 1 and 2 the other way round. Check them against a real host before relying on them. The order 0, 1, 2, 3 as the user presses Zoom is certain.

## Types 5, 6 and 7: interface sounds

The clicks and swooshes of the menus. The extender keeps each sound in a numbered slot, so the host sends it only once.

1. **Type 6** brings the sound. After the first 44 bytes the rest is PCM: 16 bits, **big-endian**, 44,100 Hz, stereo.
2. **Type 5** follows. Its last byte, at offset 43, is the slot. If a type 6 came just before, store that sound in the slot and play it. If not, play what’s already in the slot.

SoftSled2 ignores a repeat of the same slot within 50 ms, and drops a queue of short sounds when a new one arrives, so that fast scrolling doesn’t lag behind.
