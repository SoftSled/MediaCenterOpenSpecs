---
title: Key bindings
desc: Every known Windows Media Center keyboard shortcut, plus what an extender sends for each button and the codes a Media Center remote uses.
section: Reference
order: 1
---
## Keyboard shortcuts

No single Microsoft page lists them all, so this table combines four sources. Point at a letter to see which source it stands for.

| Source | What it is |
|---|---|
| **S** | [Keyboard Shortcuts](https://learn.microsoft.com/en-us/previous-versions/windows/desktop/windows-media-center-sdk/bb189249(v=msdn.10)) in the Media Center SDK |
| **W** | [Microsoft TechNet’s list for Windows 7](https://learn.microsoft.com/en-us/previous-versions/technet-magazine/ff404226(v=msdn.10)) |
| **V** | Lists published for Windows Vista, by [Tweaks.com](https://tweaks.com/windows/39108/windows-media-center-keyboard-shortcuts) and [Simple Help](https://www.simplehelp.net/2008/06/18/42-keyboard-shortcuts-for-controlling-windows-media-center/) |
| **B** | The [binding table](#what-an-extender-sends) a live host sends to its extenders |

{{shortcuts}}

> [!note] [[Ctrl+Shift+P]] is Play and [[Ctrl+P]] is Pause. It’s easy to have them the wrong way round, and since Pause also resumes, the mistake can go unnoticed for a long time.

## What an extender sends

{obs} At the start of a session the host sends the extender a table of 76 commands with the keys to press for each. The extender turns a button press into those keys and sends them as ordinary RDP keyboard input. The table holds keys only, not names: the *Button* column is ours. The format of the message is on the [MS-DSMN page](/protocols/ms-dsmn.html#binding-table).

**Basis** says how we know the button: {ms} when Microsoft documents the same keys, {obs} when we have seen what it does, {inf} when we’re guessing. Rows without a button are unknown, and [help is welcome](/differences.html#unknown-keys).

{{bindings}}

There are twelve `Ctrl+Shift+F1` to `F12` entries and exactly twelve `OEMExtensibility` buttons, which is why we think they belong together.

## Remote control codes

{obs} These are the HID usages a Media Center infrared receiver reports, as used in SoftSled2’s default mapping.

{{hid}}

## Buttons an add-in can use

{ms} Media Center keeps some buttons for itself. An add-in can handle the ones marked *Yes*. Sources: [required buttons](https://learn.microsoft.com/en-us/previous-versions/windows/desktop/windows-media-center-sdk/bb189534(v=msdn.10)) and [optional buttons](https://learn.microsoft.com/en-us/previous-versions/windows/desktop/windows-media-center-sdk/bb189426(v=msdn.10)).

| Buttons | On every remote | An add-in can handle it |
|---|---|---|
| Up, Down, Left, Right, OK, Back | Yes | Yes |
| Play, Pause, Stop, Record, Rewind, Fast Forward, Skip Back, Skip Forward | Yes | Yes |
| Channel or Page Up and Down | Yes | Yes |
| Green Start button, More Information, Guide | Yes | No |
| Volume Up, Volume Down, Mute | Yes | No |
| Power, Standby, Power On, Power Off | At least one | No |
| 0 to 9, Clear, Enter, Print | No | Yes |
| OEMExtensibility0 to OEMExtensibility11 | No | Yes |
| 10, 11, 12, #, * | No | No |
| DVD Menu, DVD Angle, DVD Audio, DVD Subtitle | No | No |
| Live TV, Recorded TV, Music, Pictures, Videos, Radio, Extras | No | No |
| Zoom, Closed Captioning, OEM Application Shortcut | No | No |

Inside Media Center every button becomes a [command code](/reference/command-codes.html).
