---
title: How an extender session works
nav: Overview
desc: The whole path from an extender appearing on the network to Media Center on the TV, and which protocol does what.
section: Extender protocols
order: 1
---
An extender is a Remote Desktop client with extras. Media Center runs on the host, in a session of its own, and its interface reaches the extender over RDP. Video and music don’t: they come directly over RTSP, and the extender plays them itself.

## The path to a picture

<figure>
<svg viewBox="0 0 820 470" role="img" aria-label="Sequence between extender and host: discovery, trust agreement, advertisement, RDP connection, services on the channels, then media over RTSP">
<style>.l{fill:#e8eef9;font:600 15px 'Segoe UI',sans-serif}.t{fill:#e8eef9;font:14px 'Segoe UI',sans-serif}.d{fill:#9fb0cc;font:13px 'Segoe UI',sans-serif}.a{stroke:#38b6ff;stroke-width:2;fill:none}</style>
<defs><marker id="h" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0l10 5-10 5z" fill="#38b6ff"/></marker></defs>
<rect x="10" y="10" width="150" height="38" rx="9" fill="#0d1a33" stroke="#38b6ff"/><text x="85" y="34" text-anchor="middle" class="l">Extender</text>
<rect x="660" y="10" width="150" height="38" rx="9" fill="#0d1a33" stroke="#38b6ff"/><text x="735" y="34" text-anchor="middle" class="l">Host</text>
<path d="M85 48V460M735 48V460" stroke="rgba(120,170,255,.35)" stroke-width="2" stroke-dasharray="4 5"/>
<g><text x="410" y="80" text-anchor="middle" class="t">1. Here I am</text><path d="M90 90H730" class="a" marker-end="url(#h)"/><text x="410" y="108" text-anchor="middle" class="d">SSDP, UPnP device description</text></g>
<g><text x="410" y="145" text-anchor="middle" class="t">2. We both know the setup key</text><path d="M90 155H730" class="a" marker-start="url(#h)" marker-end="url(#h)"/><text x="410" y="173" text-anchor="middle" class="d">MS-DTAG over HTTP, once per pairing</text></g>
<g><text x="410" y="210" text-anchor="middle" class="t">3. Connect here, with this account</text><path d="M730 220H90" class="a" marker-end="url(#h)"/><text x="410" y="238" text-anchor="middle" class="d">MS-RXAD over HTTP</text></g>
<g><text x="410" y="275" text-anchor="middle" class="t">4. Remote Desktop connection, port 3390</text><path d="M90 285H730" class="a" marker-end="url(#h)"/><text x="410" y="303" text-anchor="middle" class="d">Static virtual channels: McxSess, devcaps, avctrl, splash</text></g>
<g><text x="410" y="340" text-anchor="middle" class="t">5. What can you do? Draw this. Play that.</text><path d="M730 350H90" class="a" marker-end="url(#h)"/><text x="410" y="368" text-anchor="middle" class="d">MS-DSMN, MS-DSPA, MS-DMCT, MS-RRSP2</text></g>
<g><text x="410" y="405" text-anchor="middle" class="t">6. Send me the media</text><path d="M90 415H730" class="a" marker-start="url(#h)" marker-end="url(#h)"/><text x="410" y="433" text-anchor="middle" class="d">RTSP on port 8554, RTP and RTCP over UDP</text></g>
</svg>
</figure>

1. The extender announces itself with SSDP. Its [device description](/protocols/ms-rxad.html#device-description) names the two UPnP services the host needs.
2. The user types the extender’s eight-digit setup key on the host. [MS-DTAG](/protocols/ms-dtag.html) proves both sides have the key without sending it, and each side keeps the other’s certificate.
3. Whenever the host is available it calls [MS-RXAD](/protocols/ms-rxad.html) on the extender with its address, a user name and an encrypted password.
4. The extender connects with RDP and logs on as that user.
5. Media Center starts and creates services on the extender through the virtual channels.
6. When something has to be played, [MS-DMCT](/protocols/ms-dmct.html) hands over an RTSP address and the extender [fetches the stream itself](/media/rtsp.html).

> [!note] On Windows 11, steps 1 to 3 work with some changes, and step 4 is refused. See [Pairing on Windows 11](/protocols/pairing-windows-11.html).

## Ports

{obs}

| Port | Protocol | Listens | Used for |
|---|---|---|---|
| 1900/udp | SSDP | Both | Discovery |
| 3391/tcp | HTTP | Extender | Device description and SOAP. SoftSled2’s choice: the real address is in the SSDP announcement |
| 3390/tcp | RDP | Host | The session. The host’s listener is called `EH-Tcp` |
| 8554/tcp | RTSP | Host | Media control |
| 50004–50005/udp | RTP, RTCP | Host | Media, both streams on one pair. Seen in practice: read them from the `Transport` header |
| 2177 | qWAVE | Extender | Network quality measurement, if the extender offers it |

## Virtual channels

{obs} All are static RDP virtual channels. Which protocol runs where isn’t in Microsoft’s documents: they leave the transport open.

| Channel | Carries | Byte order |
|---|---|---|
| `McxSess` | [MS-DSMN](/protocols/ms-dsmn.html) | Big-endian |
| `devcaps` | [MS-DSPA](/protocols/ms-dspa.html), device capabilities | Big-endian |
| `avctrl` | [MS-DMCT](/protocols/ms-dmct.html), [MS-DSPA](/protocols/ms-dspa.html) for volume and mute, [MS-DRMRI](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-drmri/2f31ff50-0679-4ec5-bd76-0bb855687128) for protected content | Big-endian |
| `splash` | [MS-RRSP2](/protocols/ms-rrsp2.html) | Big-endian |
| `SSLDCMD` | [SSLDCMD](/open/ssldcmd.html), ours, only with SoftSled | Little-endian |

RDP security is the standard kind, with RC4. The host doesn’t offer TLS or network level authentication on this listener.

## Service ids

{ms} [MS-DSLR](/protocols/ms-dslr.html) finds a service by two GUIDs. The class says which implementation, the service says which interface.

| Service | Channel | Class id | Service id |
|---|---|---|---|
| Media control (DMCT) | `avctrl` | `18c7c708-c529-4639-a846-5847f31b1e83` | `601df477-89b6-43b4-95bc-50e8dfef12eb` |
| Media events (DMCT) | `avctrl` | New for each registration | `6d72a615-ca26-4420-95ac-4e4695991015` |
| Audio and video properties (DSPA) | `avctrl` | `077bfd3a-7028-4913-bd14-53963dc37754` | `1eeeda73-2b68-4d6f-8041-52336cf46072` |
| Device capabilities (DSPA) | `devcaps` | `ef22f459-6b7e-48ba-8838-e2bef821df3c` | `1eeeda73-2b68-4d6f-8041-52336cf46072` |
| Session monitoring (DSMN) | `McxSess` | `a30dc60e-1e2c-44f2-bfd1-17e51c0cdf19` | `73e8f48c-033c-4590-a59f-fb844eb24681` |
| DRM registration (DRMRI) | `avctrl` | `b707af79-ca99-42d1-8c60-469fe112001e` | `acb96f70-e61f-45cb-9745-86c47dcbb156` |

## Two ways to draw

The host picks one from the [capabilities](/protocols/ms-dspa.html#device-capabilities) the extender reports.

| | Remote renderer | GDI |
|---|---|---|
| Capability | `RUI` and `BIG` true, `GDI` false | `GDI` true, `RUI` false |
| Interface | [MS-RRSP2](/protocols/ms-rrsp2.html): visuals, surfaces and animations the extender draws itself | Ordinary RDP bitmaps |
| Animation | Full, at the extender’s own frame rate | Limited: 15 frames per second unless [changed](/protocols/ms-dspa.html#frame-rate-with-gdi) |
| Mouse and touch | The extender does the hit test and [reports the item](/protocols/remote-ui-input.html) | The ordinary RDP mouse. No touch scrolling |
| Video placement | A video surface in the visual tree | [Fast-path video updates](/protocols/fast-path.html) |
| Work to build | A lot | Little: most of it comes with an RDP library |
