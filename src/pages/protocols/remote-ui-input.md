---
title: Mouse and touch in the remote interface
nav: Mouse and touch
desc: With MS-RRSP2 the host ignores the RDP mouse. The extender finds the item under the pointer itself and reports it on the splash channel, with messages no document describes.
section: Extender protocols
order: 9
---
None of this is in Microsoft’s documents. It works against Windows 7 hosts: hovering, left clicks, the wheel, the mouse toolbars and finger scrolling have all been used in real sessions {obs}. The right and middle buttons are sent the same way, but nobody has confirmed them yet. Field names come from Media Center’s own assemblies {meta}.

It only concerns [MS-RRSP2](/protocols/ms-rrsp2.html) sessions. In GDI mode the ordinary RDP mouse works. Keys and remote buttons go over RDP in both modes.

> [!note] Nothing has to be installed on the host, and there’s no capability to report. We’ve only sent these messages from SoftSled, but nothing in them depends on it.

## How it works

1. The extender has the whole tree of visuals, so it does the hit test: which item is under the pointer, and where in that item.
2. It sends an `OnInput` message to the host’s *input router*, naming the item by its object handle.
3. Media Center treats it as its own mouse: hover, focus, clicks, scrolling.

The difficulty is the address. Media Center draws over the network, but its own input router is on a second connection that never leaves the host. The extender doesn’t see it being created, so it has to know its number. An add-in runs in a process of its own, and does announce its router.

## Which item is hit

The low bits of a visual’s data bits (`Visual_ChangeDataBits`) say what it does for the mouse, and the next group says the same for touch. {meta}

| Mouse | Touch | Name | |
|---|---|---|---|
| `0x01` | `0x10` | Traversable | Look at this visual and its children. Without it, skip the whole branch |
| `0x02` | `0x20` | Hittable | The visual itself can be hit |
| `0x04` | `0x40` | Returnable | This is an item to report |

To do the same search as Media Center’s own renderer {obs}:

- Start at the root and look at the children first, last child first, because that one is drawn on top.
- A visual is hit if it’s hittable and the point is inside its size. Then climb from there to the nearest *returnable* visual, itself included. That is the item to report.
- Children can stick out of their parent and still be hit. Don’t clip to the parent: on the home menu, the tiles to the left of the selected one are outside theirs.
- Ignore opacity. Media Center clears the bits of what can’t be used.

Touch bits don’t promise that something scrolls. The page titles at the top of an information window have them, and don’t move.

## Where to send it

Everything goes in a [buffer](/protocols/ms-rrsp2.html#framing) of its own, with `nFlags` 0. The buffer’s header is big-endian as always. The contents are not, for Media Center itself: that connection is local to the host, so it uses the host’s own byte order.

| | Media Center | An add-in |
|---|---|---|
| `idContextSrc` | `idContextRender` + 1, so usually 3 | `idContextRender`, usually 2 |
| `idContextDest` | `idContextApplication`, usually 1 | `ctxic` from its router’s `Create` |
| Callback | 4 | `objic` from its router’s `Create` |
| Input router | `0x0100001E` | The router’s own handle |
| Contents | **Little-endian** | Big-endian |

The host picks the connection by `idContextSrc`. A wrong router isn’t an error: the message is silently ignored.

> [!warn] The numbers for Media Center are fixed only because it always creates its objects in the same order. We worked them out from the Windows 7 assemblies and confirmed them against a Windows 7 host. The Windows 8.1 assembly gives the same ones, but we haven’t tried such a host.

### Add-ins

An add-in creates an object of class `Splash::Desktop::InputRouter`, which the extender does see. After the usual 12 bytes, its messages have:

| Id | Message | Fields |
|---|---|---|
| 0 | `UnRegisterWithInputSource` | None |
| 1 | `RegisterWithInputSource` | `idGroup` u32, `idSource` u32 |
| 2 | `Create` | `objic` u32, `ctxic` u32 |

`idGroup` is the group whose items belong to the add-in. An item’s group is in its handle, above the lowest `cItemsPerGroupBits` bits and `cGroupBits` wide (both from the [handshake](/protocols/ms-rrsp2.html#handshake)). So for every item that is hit: if its group belongs to a registered router, send to that router, and otherwise to Media Center.

Sending an add-in’s items to Media Center’s router does nothing useful {obs}. When the pointer goes from one to the other, send the one it left a *leave* message, or its item stays highlighted.

## OnInput

Message 0 of the input callback. 20 bytes, followed by the event:

| Offset | Field | Value |
|---|---|---|
| 0 | `_size` | 20 and the event |
| 4 | `_msgid` | 0 |
| 8 | `_idObjectSubject` | The callback, 4 for Media Center |
| 12 | Target | The input router |
| 16 | Event | `BLOBREF`, the event’s size and offset (20) |

> [!warn] In a little-endian message the `BLOBREF` is swapped as **one 32-bit number**, with the size in the upper half. So the offset comes first: 68 bytes at offset 20 is `14 00 44 00`.

`ownerMessage`, at offset 16 of the event, says what kind it is: 1 keyboard, 2 HID command, 3 application command, 4 mouse, 5 gesture, 6 gesture hint {meta}. We only use 4 and 5.

### Mouse event

68 bytes, the last two of which are padding:

| Offset | Field | Type | |
|---|---|---|---|
| 0 | `cbSize` | u32 | 68 |
| 4 | `nMsg` | i32 | 0 |
| 8 | `idObjectSubject` | u32 | 0 |
| 12 | `ownerCookie` | u32 | 0 |
| 16 | `ownerMessage` | u32 | 4: mouse |
| 20 | `uMessage` | u32 | See below |
| 24 | `dwSubject` | u32 | Item that gets the event, or 0 |
| 28 | `ptPosition` | 2 × i32 | Pointer in that item’s own pixels |
| 36 | `dwNatural` | u32 | Item really under the pointer |
| 40 | `ptNatural` | 2 × i32 | Pointer in that item’s own pixels |
| 48 | `ptPhysical` | 2 × i32 | Pointer on the screen |
| 56 | `nModifiers` | u32 | Send 0 |
| 60 | `bButton` | u32 | 1 left, 2 right, 4 middle. 0 for the rest |
| 64 | `wheelDelta` | i16 | 120 for each notch, positive is up |

`uMessage` is the Windows message number:

| Value | Message | Value | Message |
|---|---|---|---|
| `0x200` | Move | `0x207` | Middle button down |
| `0x201` | Left button down | `0x208` | Middle button up |
| `0x202` | Left button up | `0x20A` | Wheel |
| `0x204` | Right button down | `0x2A3` | Leave: nothing is under the pointer |
| `0x205` | Right button up | | |

> [!warn] Never put a held button (`0x10`, `0x20`, `0x40`) in `nModifiers`. Media Center then tries to capture the mouse with a window that doesn’t know the extender’s items, and **the shell crashes** some seconds later: “Shell exited unexpectedly”. {obs}

So the extender does the capturing. While a button is down, `dwSubject` stays the item it went down on, and `dwNatural` follows the pointer. That’s how Media Center knows whether the button was released on the same item.

### Example

The pointer moves over item `0x0100017B`, at 155, 20 in that item and at 400, 300 on the screen. With the command and buffer header, 112 bytes:

```hex
00 00 00 01 00 00 00 03 00 00 00 01 00 00 00 00
00 00 00 00 00 00 00 58
58 00 00 00 00 00 00 00 04 00 00 00 1E 00 00 01
14 00 44 00
44 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
04 00 00 00 00 02 00 00 7B 01 00 01 9B 00 00 00
14 00 00 00 7B 01 00 01 9B 00 00 00 14 00 00 00
90 01 00 00 2C 01 00 00 00 00 00 00 00 00 00 00
00 00 00 00
```

## The mouse toolbars

Media Center shows its Back and Home buttons, the clock and the playback controls while the mouse is in use. Its window normally notices that by itself, but it doesn’t see this mouse. So send it `OnMouseIdle`, message 9 of the window’s callback, to the same contexts and in the same byte order as for Media Center above:

| Offset | Field | Value |
|---|---|---|
| 0 | `_size` | 20 |
| 4 | `_msgid` | 9 |
| 8 | `_idObjectSubject` | 5, the window’s callback |
| 12 | Target | `0x0100001D`, the window |
| 16 | `fNewIdle` | 0 in use: show them. 1 idle: hide them |

Media Center’s own rule is more than 2 pixels of movement for in use, and 5 seconds without for idle. A key press can make it idle too, so repeat the 0 about once a second while the mouse keeps moving.

## Touch

Media Center has touch support for Windows 7, and it works through the same input router. The galleries, the guide, cast lists, long texts and the home menu then follow the finger, coast after a flick and bounce at the end.

Hit test with the touch bits, and send `OnInput` with this event of 52 bytes:

| Offset | Field | Type | |
|---|---|---|---|
| 0 | `cbSize` | u32 | 52 |
| 4 | `nMsg` | i32 | 0 |
| 8 | `idObjectSubject` | u32 | 0 |
| 12 | `ownerCookie` | u32 | 0 |
| 16 | `ownerMessage` | u32 | 5: gesture |
| 20 | `dwSubject` | u32 | Item touched. The same for the whole gesture |
| 24 | `nType` | i32 | 1 start, 2 end, 4 pan |
| 28 | `nFlags` | i32 | 1 begin, 2 end, 4 inertia |
| 32 | `nSequenceId` | u32 | One number for the whole gesture, another for the next |
| 36 | `ptWindow` | 2 × i32 | Finger, in pixels of the root visual |
| 44 | `ptClient` | 2 × i32 | Finger, in the item’s own pixels |

A drag is:

| Step | `nType` | `nFlags` | `ptWindow` |
|---|---|---|---|
| Finger down | 1 start | 0 | Where it is |
| Drag begins | 4 pan | 1 begin | Where it is |
| Each movement | 4 pan | 0 | Where it is |
| Finger up | 4 pan | 2 end, or 6 after a flick | Where it is, or for a flick the **speed** in pixels a second |
| Done | 2 end | 0 | Where it was |

- Without the pan with *begin*, Media Center drops the others.
- After a flick, Media Center does the coasting. Send nothing more. A new start and end stops it, for when someone puts a finger on a moving list.
- Send a tap as a mouse click: move, button down, button up, leave. Without the *leave* Media Center thinks the pointer is still there, and keeps scrolling if that’s a scroll arrow.
- Many movements a second aren’t needed. SoftSled sends one every 30 ms at most.

> [!warn] In a **big-endian** message, for an add-in, leave the four numbers of `ptWindow` and `ptClient` little-endian for start and end. Media Center forgets to swap them there. For pan they are big-endian like everything else. We checked this by giving messages to Windows 7’s own library, not yet with an add-in that scrolls.

The assemblies name more types: 3 zoom, 5 rotate, 6 two-finger tap, 7 press and tap {meta}. We haven’t tried those.

### When nothing scrolls

Some items with touch bits don’t scroll, or only in one direction, and no answer says so. The extender can tell by watching whether the item, something in it or something around it changes position. SoftSled waits 600 ms, then sends arrow keys instead and remembers it for that item and direction.

Lists in an add-in only scroll by touch if the add-in asks for it, with `GesturePanEnabled="true"` on the `ScrollingHandler` {meta}.
