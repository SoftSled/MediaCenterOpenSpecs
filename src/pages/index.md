---
title: Windows Media Center specifications
nav: Home
desc: Protocols, data structures, APIs and key bindings for Windows Media Center and its extenders: what Microsoft published, what we have since worked out, and what we designed ourselves.
section: Start
order: 1
---
<div class="cards">
<a href="/keybinds.html"><strong>Key bindings</strong><span>Every keyboard shortcut, the keys an extender sends, and the codes a remote uses.</span></a>
<a href="/protocols/index.html"><strong>How an extender session works</strong><span>From discovery and pairing to a picture on the TV: ports, channels and service ids.</span></a>
<a href="/media/rtsp.html"><strong>RTSP in extender sessions</strong><span>The real dialogue between a host and an extender, with the headers that matter.</span></a>
<a href="/media/formats.html"><strong>H.264, MPEG-2 and audio</strong><span>What the host offers for each kind of video and sound, and how to decode it.</span></a>
<a href="/open/ssldcmd.html"><strong>SSLDCMD</strong><span>Our own channel, for Media Center add-ins that talk to an extender.</span></a>
<a href="/open/wmcaddin.html"><strong>.wmcaddin</strong><span>Our signed, single-file package for Media Center add-ins.</span></a>
</div>

## The extender protocols

| Document | What it does | Where it runs |
|---|---|---|
| [MS-DTAG](/protocols/ms-dtag.html) | Pairing: host and extender prove they know the same setup key and swap certificates | UPnP, HTTP |
| [MS-RXAD](/protocols/ms-rxad.html) | The host tells a paired extender where to connect, and as whom | UPnP, HTTP |
| [MS-DSLR](/protocols/ms-dslr.html) | Remote calls, which the next three are built on | RDP channels |
| [MS-DSMN](/protocols/ms-dsmn.html) | Session life: started, still alive, ended and why | `McxSess` |
| [MS-DSPA](/protocols/ms-dspa.html) | Properties: what the extender can do, volume, mute | `devcaps`, `avctrl` |
| [MS-DMCT](/protocols/ms-dmct.html) | Media control: open, start, pause, position | `avctrl` |
| [MS-RRSP2](/protocols/ms-rrsp2.html) | Draws the animated Media Center interface on the extender | `splash` |

Media Center’s remote interface can also be used with a [mouse or a finger](/protocols/remote-ui-input.html), which no document mentions.

Trying this with a newer Windows? See [Pairing on Windows 11](/protocols/pairing-windows-11.html).

## Where the facts come from

Every page says how well each thing is known. The labels are:

| Label | Meaning |
|---|---|
| {ms} | In a document Microsoft published. We describe it in our own words and link to the original. |
| {obs} | Seen on the wire, or in a running system, while building [SoftSled2](https://github.com/L2N6H5B3/SoftSled2). |
| {meta} | Read from the type information in Media Center’s own assemblies. |
| {inf} | Our best explanation. Treat it as a lead, not a fact. |
| {open} | Designed by this community. Marked {live} or {design}, depending on whether it exists yet. |

Where Microsoft’s documents and a real host disagree, the page says so, and [Differences and open questions](/differences.html) lists them all.

## Data you can use

The larger tables are also available as JSON: [key bindings](/data/keybinds.json), [command codes](/data/commands.json), [extender capabilities](/data/capabilities.json) and [all 181 RRSP2 messages](/data/rrsp2.json).
