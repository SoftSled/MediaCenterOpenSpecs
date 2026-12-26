---
title: SSLDCMD: a channel for add-ins
nav: SSLDCMD channel
desc: A small text protocol between a Media Center add-in and the SoftSled extender showing it: read and change its settings, launch its apps, hear what’s playing.
section: Open specs
order: 1
---
{open} Version 1. Discovery (`hello`, `ping`), reading settings (`get`) and apps (`apps`, `tile`, `app.launch`) are {live} in [SoftSled2](https://github.com/L2N6H5B3/SoftSled2). Everything else is {design}, and may still change.

An add-in runs on the host, but the person using it sits at an extender. SSLDCMD lets the add-in find out what that extender is and work with it, for instance to offer a “sound delay” slider that does something.

## Finding out whether it’s there

SSLDCMD is a static RDP virtual channel called `SSLDCMD`. The client offers it, and code in the session opens it:

```csharp
IntPtr channel = WTSVirtualChannelOpen(WTS_CURRENT_SERVER_HANDLE, WTS_CURRENT_SESSION, "SSLDCMD");
```

If that fails with error 1, the session isn’t a SoftSled client: it’s the PC’s own screen or another kind of extender. Hide everything that needs the channel.

If it opens, send `hello` and look at the answer before using anything else.

## Frames

A 16-byte header, **little-endian**, then the body.

| Offset | Size | Field | |
|---|---|---|---|
| 0 | 4 | Magic | `SSLD` in ASCII |
| 4 | 1 | Version | 1 |
| 5 | 1 | Type | 1 request, 2 response, 3 event |
| 6 | 2 | Flags | 0 |
| 8 | 4 | Request id | Chosen by the sender of the request, repeated in the response. 0 for events |
| 12 | 4 | Body length | |
| 16 | | Body | |

- At most 64 KiB, header included.
- A read from the channel returns up to 1,600 bytes, which can be part of a message or more than one. Collect bytes and split them by length.
- If the magic isn’t where it should be, look for the next `SSLD` and carry on from there.

A `ping` with request id 1:

```hex
53 53 4C 44  01  01  00 00  01 00 00 00  04 00 00 00  70 69 6E 67
```

## Body

UTF-8 text, in lines separated by `\n`. The first line says what it is, and the rest are `key=value`.

| Type | First line |
|---|---|
| Request | Name of the command |
| Response | `ok`, or `error <code> <message>` |
| Event | Name of the event |

- Values can’t contain line breaks. Everything after the first `=` is the value.
- Keys are the same in upper and lower case.
- Ignore keys you don’t know.

A request:

```text
get
keys=avsync.trimms,display.fullscreen
```

And its response:

```text
ok
avsync.trimms=-40
display.fullscreen=true
```

## Commands

| Command | Arguments | Answer | |
|---|---|---|---|
| `hello` | `protocol`, `app` | `protocol`, `product`, `version`, `arch`, and lists: `commands`, `actions`, `settings`, `events` | {live} |
| `ping` | | | {live} |
| `get` | `keys`, separated by commas. Leave it out for everything | Each key with its value | {live} |
| `apps` | | `count`, `app.<i>.id`, `.name`, `.fav`, `.tile`, and `running` | {live} |
| `tile` | `id` (or `_all`), `variant` (`focus` or `inactive`), `offset` | `hash`, `total`, `offset`, `data` | {live} |
| `action` | `name`, and what the action needs | Depends on the action | Partly {live} |
| `set` | One or more settings | Each setting’s new value, and `<key>.applied` | {design} |
| `subscribe` | `events`, separated by commas. Empty to stop | `events`: the ones you get | {design} |

**`hello` decides what you may use.** The lists name exactly what this client can do. Check them, not the version number.

**`tile`** brings an app’s picture, a PNG of 640×360, in pieces: ask again with a higher `offset` until you have `total` bytes. `data` is Base64 of at most 12 KiB. Keep the picture under its `hash`, and fetch it again only when that changes.

**`set`** takes all the settings or none: with one bad value nothing changes, and `key` in the error says which it was. `applied` says when it takes effect: `now`, `nextmedia` or `reconnect`.

### Actions

| Action | Arguments | |
|---|---|---|
| `app.launch` | `id`. Answers with `name` and `pid`, which is 0 if the client can’t follow it, for instance with a web address | {live} |
| `avsync.nudge` | `deltams`. Answers with `avsync.trimms` | {design} |
| `display.togglefullscreen` | | {design} |
| `osd.message` | `text`, `ms` (3,000 unless given, at most 10,000) | {design} |
| `diag.mark` | `text`, to put in the log | {design} |

## Settings

Which of these can be read today is in the last column. Writing them is {design}.

| Key | Values | Write | Takes effect | Read |
|---|---|---|---|---|
| `avsync.trimms` | −3000 to 3000. Starts again at each new item | Yes | `now` | {live} |
| `avsync.baselinems` | −3000 to 3000 | Yes | `nextmedia` | {live} |
| `avsync.contentoffsetms` | Milliseconds | | | {design} |
| `video.jitterbufferms` | 0 to 2000 | Yes | `nextmedia` | {live} |
| `video.zoom` | `auto`, `normal`, `stretchsides`, `stretchtopbottom`, `dynamic` | Yes | `now` | {design} |
| `video.acceleration3d` | `true`, `false` | Yes | `reconnect` | {live} |
| `display.fullscreen` | `true`, `false` | Yes | `now` | {live} |
| `display.overscan` | `true`, `false` | Yes | `now` or `reconnect` | {live} |
| `audio.uisounds` | `true`, `false` | Yes | `now` | {live} |
| `playback.state` | `idle`, `playing`, `paused` | | | {live} |
| `playback.codec`, `playback.fps` | | | | {design} |
| `session.resolution` | `1920x1080` | | | {live} |
| `app.running` | Id of the app | | | {live} |

Reading a playback setting while nothing is playing gives an empty value, not an error.

## Events

{design} After `subscribe`, the client sends these without being asked.

| Event | Keys |
|---|---|
| `playback.changed` | `playback.state`, `playback.codec`, `playback.fps` |
| `avsync.changed` | `avsync.trimms` |
| `video.zoomchanged` | `video.zoom`, `wmc` (the mode Media Center chose) |
| `setting.changed` | `key`, `value` |

## Errors

| Code | Meaning |
|---|---|
| 1 | Unknown command or action |
| 2 | Unknown key |
| 3 | Bad value |
| 4 | Not available now |
| 5 | Read only |
| 6 | Bad version or frame |
| 7 | Busy: more than 200 requests a second, or another app is in front |
| 9 | Internal error |

Launching an app gives 3 for an id that doesn’t exist, 4 if it can’t be started and 7 if another app is already in front.

## Rules

**Versions.** New commands, keys, events and list entries don’t change the version. The number goes up only when something that exists changes its meaning. `hello` is answered with the highest version both sides know.

**Safety.** Any program in the session can open the channel, so a client offers only what’s in its list. Apps are launched by id, never by a path or command line, and nothing gives access to files, credentials or the pairing.

## Advice from building it

- Let one program at a time read the channel. SoftSled’s tools use the mutex `Local\SoftSled.SSLDCMD`.
- Keep responses under about 32 KiB. Windows 7 hosts lose larger ones, whatever the frame limit says.
- `Microsoft.MediaCenter` add-ins run on .NET 3.5, so SoftSled2 keeps its framing code in C# 3: [SsldProtocol.cs](https://github.com/L2N6H5B3/SoftSled2) can be compiled into an add-in as it is.
