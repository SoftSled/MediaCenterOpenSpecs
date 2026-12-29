---
title: MS-RRSP2: Remote Rendering
nav: MS-RRSP2: rendering
desc: Media Center’s interface, sent as objects rather than pictures. The host builds a tree of visuals and animations, and the extender draws it.
section: Extender protocols
order: 8
spec: https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-rrsp2/12e7b520-3f16-4c8d-9f2b-43d836955681
specname: [MS-RRSP2]: Remote Rendering Server Protocol Version 2.0
rev: revision 6.0, 1 June 2017
---
Channel `splash`, **big-endian** throughout. It’s used when the extender reports the [capabilities](/protocols/ms-dspa.html#device-capabilities) `RUI` and `BIG` as true.

> [!warn] `RUI` alone isn’t enough: remote rendering only works with `BIG` true as well. {obs}

The host creates objects on the extender and sends them messages. An object belongs to a class, and the meaning of a message number depends on the class of the object that receives it. So a client has to remember the class of every object.

## Handshake

{ms} The first bytes in each direction, in **network byte order**.

**Client to host**, 12 bytes:

| Offset | Field | Value |
|---|---|---|
| 0 | `cbSize` | 12 |
| 4 | `dwVersion` | `0x00010006` |
| 8 | `dwMagic` | `0x19740721` |

**Host to client**, 36 bytes, with real values {obs}:

| Offset | Field | Seen |
|---|---|---|
| 0 | `cbSize` | 36 |
| 4 | `dwVersion` | `0x00010006` |
| 8 | `dwMagic` | `0x19740721` |
| 12 | `idContextApplication` | 1 |
| 16 | `idContextRender` | 2 |
| 20 | `dwReserved1` | 0 |
| 24 | `cItemsPerGroupBits` | 20 |
| 28 | `cGroupBits` | 4 |
| 32 | `idObjectBrokerClass` | `0x01000000` |

{obs} The host first sends 8 bytes that aren’t documented, `50 F1 23 00 00 00 00 00`. Skip them.

## Framing

{ms} After the handshake, everything starts with a command (u32): 1 for a buffer, 2 for shutdown. A buffer then has 20 bytes of information:

| Offset | Field | |
|---|---|---|
| 0 | `idContextSrc` | |
| 4 | `idContextDest` | |
| 8 | `idBuffer` | Not 0: this is data (an image or a sound) that later messages refer to by this id |
| 12 | `nFlags` | Bit 0: the buffer is a batch of messages. Otherwise it is one message |
| 16 | `cbSizeBuffer` | Bytes that follow |

A **batch** starts with `idPredicateBuffer` and `uOffsetFirstEntry`. Each entry starts with the offset of the next entry, 0 for the last.

Each **message** starts with 12 bytes, and the fields in the tables below come after them:

| Offset | Field | |
|---|---|---|
| 0 | `_size` | Of the whole message |
| 4 | `_msgid` | Signed |
| 8 | `_idObjectSubject` | The object it’s for |

The handshake and framing are always in network byte order. For the contents of messages the document says “client byte order”, as agreed through the capabilities (§2.2.4), which sounds as if a little-endian client could ask for its own. In practice `BIG` has to be true, so the contents are big-endian too {obs}. That includes text: class names are UTF-16 **big-endian**.

## Types

{ms} §2.2.6.

| Type | Bytes | Layout |
|---|---|---|
| u32, i32, f32 | 4 | |
| `BLOBREF` | 4 | Size (u16), offset (u16) of data elsewhere in the message |
| `Vector3` | 12 | x, y, z (f32) |
| `Rotation` | 16 | Axis (`Vector3`), angle (f32) |
| `Rectangle` | 16 | Four i32 |
| `RectangleF` | 16 | Four f32 |
| `Size` | 8 | Two f32 |
| `Point` | 8 | Two i32 |
| `Color` | 4 | u32 |
| `ColorF` | 16 | a, r, g, b (f32) |
| `ImageHeader` | 24 | Actual size, original size, stride, format |
| `SoundHeader` | 22 | Like `WAVEFORMATEX`, with the number of data bytes at the end |

### Image formats

| Value | Format | Value | Format |
|---|---|---|---|
| `0x00208888` | ARGB, 32 bits | `0x00200000` | Any 32 bits |
| `0x00200888` | RGB, 32 bits | `0x00180000` | Any 24 bits |
| `0x00180888` | RGB, 24 bits | `0x00100000` | Any 16 bits |
| `0x00101555` | ARGB 1555 | `0x00080000` | Any 8 bits |
| `0x00100555` | RGB 555 | `0x21100000` | YUY2 |
| `0x00100565` | RGB 565 | `0x00080008` | Luminance, 8 bits |

## How things are drawn

- **Visual**: a rectangle in a tree, with position, size, scale, rotation, colour and alpha. `ChangeParent` builds the tree.
- **RenderBuilder**: a list of drawing instructions. Draw messages carry one in `rb` and add themselves to it; `Visual_SetContent` attaches the list to a visual. Category 0 is before the scene, 1 is part of it.
- **SurfacePool and Surface**: textures. `Rasterizer_LoadRawImage` fills a surface from a data buffer.
- **Animation**: key frames with interpolation, bound to a property with `AnimationManager`. The extender runs them alone, so the interface stays smooth on a slow network.
- **Broker**: `CreateClass` names a class and gives it an id, and `CreateObject` makes an object of it. The construction message in `CreateObject` is the class’s own `Create`.

`Animation_Stop` and `SetStopCommand` take 0 (stay), 1 (go to the beginning) or 2 (go to the end).

{obs} A Windows 7 host also creates classes that aren’t in the document: `NullDevice`, `InputRouter`, `DesktopManager` and `ParticleSystem`. It sends message 26 to the device, apparently a ping, and message 25 to animations. Ignore what you don’t know, and use `_size` to skip it. `InputRouter` is the exception if you want a mouse in add-ins: see [Mouse and touch](/protocols/remote-ui-input.html).

## Mouse and touch

{obs} The host ignores the RDP mouse when it renders remotely. The extender has to find the item under the pointer and report it on this channel, with messages that aren’t in the document. The same route gives real finger scrolling. See [Mouse and touch in the remote interface](/protocols/remote-ui-input.html).

## Speed

{obs} The host sends exactly five 1,600-byte pieces, 8,000 bytes, and then waits for the client’s network acknowledgement. So speed depends on the round trip and not on bandwidth: a Wi-Fi client gets 20 to 25 Mbit/s however fast the link is. A small TCP relay on the host itself shortens the round trip that counts, and raised it to between 190 and 250 Mbit/s.

## Messages

All 181, from §2.2.4 and §2.2.5. Classes whose name starts with *Local* are callbacks, from the extender to the host. A yellow note marks a place where the document seems to be wrong. [As JSON](/data/rrsp2.json), with sizes.

{{rrsp2}}

### Values in callbacks

| Message | Field | Values |
|---|---|---|
| `LocalDeviceCallback_OnSurfacePoolAllocation` | `nResult` | 0 not allocated, 1 as requested, 2 can’t be moved, 3 out of memory |
| `HostWindow_SetCloseReason` | `nCloseReason` | −1 unknown, 0 forced from outside, 1 the user, 2 automatic restart, 3 the renderer, 4 error |
| `ContextRelay_Create` | `protocol` | 1 RDP virtual channel, 2 TCP, 3 UDP, 4 named pipes |
| `Gradient_SetOrientation` | `dir` | 0 horizontal, 1 vertical |
