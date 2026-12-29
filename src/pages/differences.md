---
title: Differences and open questions
nav: Differences and open questions
desc: Where Microsoft’s documents and real hosts disagree, and what nobody seems to know yet.
section: About
order: 1
---
## Where the documents are wrong

Trust the last column: it’s what a real host does, or what fits.

| Document | It says | Instead | |
|---|---|---|---|
| [MS-DSLR](/protocols/ms-dslr.html#the-dispenser) §2.2.2.1, §4.2 | CreateService is function 1, DeleteService is 2 | 0 and 1 | {obs} |
| [MS-DMCT](/protocols/ms-dmct.html#start) | The requested rate is an unsigned number | It’s a 32-bit float | {obs} |
| [MS-DMCT](/protocols/ms-dmct.html#functions) | Stop exists, without a function number | 4 | {obs} |
| [MS-DTAG](/protocols/ms-dtag.html#authenticators) | Doesn’t say how to write the endpoint id and certificate in an authenticator | With `uuid:`, and without line breaks | Checked with its own example |
| [MS-DSPA](/protocols/ms-dspa.html#strings) | `XTY` must not begin with X | The Xbox 360 answers `XBOX360XTT` | {obs} |
| [MS-DSPA](/protocols/ms-dspa.html#device-capabilities) | Doesn’t have `HCS` and `TBP` | Windows 7 asks for them | {obs} |
| [MS-RRSP2](/protocols/ms-rrsp2.html#framing) §2.2.4 | Messages are in the client’s byte order, as agreed through the capabilities | Always big-endian: `RUI` only works with `BIG` true | {obs} |
| [MS-RRSP2](/protocols/ms-rrsp2.html#animation) | `Animation_SetColorF` is message 0 | 12 | {obs} |
| [MS-RRSP2](/protocols/ms-rrsp2.html#animation) | `Animation_SetRepeatCount` is message 30 | 31 is used for it | {obs} |
| [MS-RRSP2](/protocols/ms-rrsp2.html#xedevice) | `CreateLine` of `XeDevice` and `Dx9Device` is message 0 | 8 | {inf} |
| [MS-RRSP2](/protocols/ms-rrsp2.html#xaudsounddevice) | `XAudSoundDevice_SetVolume` is message 0x36 | 5 | {inf} |

## Not documented at all

- [Function 4 of MS-DSMN](/protocols/ms-dsmn.html#binding-table), which sends the key bindings.
- [Fast-path update 0x0D](/protocols/fast-path.html), for video, zoom and sounds in GDI mode.
- [Buffer fullness reports](/media/rtp.html#buffer-fullness-reports), without which the host hardly sends anything.
- [Mouse and touch](/protocols/remote-ui-input.html) with remote rendering, and the class `InputRouter`.
- How the [setup key](/protocols/ms-dtag.html#the-setup-key) picks out one extender.

## Open questions

If you know the answer to one of these, or have a capture from a real extender that shows it, that would help everyone.

### Unknown keys

The [binding table](/keybinds.html#what-an-extender-sends) has keys we can’t name:

| Id | Keys | What we think |
|---|---|---|
| 14 | Browser Back | Why does Back have two entries, and this one keys while 45 has none? |
| 51 | None | |
| 52 | [[Ctrl+Shift+G]] | |
| 60 | [[Ctrl+Shift+H]] | |
| 61–63 | [[Ctrl+Alt+F10]] to [[Ctrl+Alt+F12]] | Perhaps the 10, 11 and 12 number buttons of Japanese remotes |
| 74 | [[Ctrl+Shift+N]] | |
| 75 | [[Ctrl+Shift+D]] | |
| 76 | [[Ctrl+Alt+N]] | |

Pressing them in Media Center on a PC, with different things on screen, might already settle some.

### Protocols

- What are functions 7 of [MS-DMCT](/protocols/ms-dmct.html#functions) and 1 of [MS-DSPA](/protocols/ms-dspa.html#functions)?
- What do the two unknown fields in the [buffer fullness report](/media/rtp.html#buffer-fullness-reports) mean?
- What are the 8 bytes a host sends before the [MS-RRSP2 handshake](/protocols/ms-rrsp2.html#handshake)?
- What do device message 26 and animation message 25 do in MS-RRSP2?
- Are the [fixed input addresses](/protocols/remote-ui-input.html#where-to-send-it) the same on Windows Vista, 8 and 8.1 hosts?
- Why doesn’t Media Center pass input for an [add-in’s items](/protocols/remote-ui-input.html#add-ins) on to the add-in? Its code looks as if it should.
- Do the zoom, rotate and two-finger [gestures](/protocols/remote-ui-input.html#touch) do anything?
- Does anything besides `User-Agent` and `PRT` decide whether H.264 is offered?

### Windows 10 and 11

[Pairing works on Windows 11](/protocols/pairing-windows-11.html), but the session is refused.

- Does any edition of Windows 10 allow extender sessions? We’ve only seen the licence files of Windows 11, and not those of Home or LTSC.
- Does an Xbox 360 or another hardware extender get as far as SoftSled2?
- Does pairing work from the start with only the [driver file](/protocols/pairing-windows-11.html#the-extender-interface)?
