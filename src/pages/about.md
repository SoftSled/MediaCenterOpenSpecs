---
title: Sources and licence
nav: Sources and licence
desc: Where the information comes from, how it was checked, and what you may do with it.
section: About
order: 2
---
## Sources

**Microsoft’s documents.** The extender protocols are part of the [Windows Open Specifications](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-winprotlp/e36c976a-6263-42a8-b119-7a3cc41ddd2a). The pages here describe them in our own words, with the numbers and names you need to implement them, and refer to sections with §. They don’t replace the originals: for anything normative, read those. Each protocol page links to its document.

**SoftSled2.** What is marked {obs} was found while building [SoftSled2](https://github.com/L2N6H5B3/SoftSled2), a software extender, mostly against Windows 7 hosts. Other versions of Windows can differ. [Pairing on Windows 11](/protocols/pairing-windows-11.html) was found on a single Windows 11 PC.

**Media Center’s assemblies.** What is marked {meta} comes from the names and values of public and internal types. There’s no decompiled code on this site.

## How it was checked

- The pairing calculation reproduces the authenticators in the example of MS-DTAG §4.
- The binding table was decoded from a captured message with no bytes left over.
- The two clocks in the example RTP packet agree.
- The [mouse and touch](/protocols/remote-ui-input.html) messages were read back correctly by Windows 7’s own library, and then used in real sessions.
- The RRSP2 table was extracted from the document by a script, and doubtful entries are marked.

Addresses, ids and names in the examples are made up, except in Microsoft’s own example.

## Adding to it

Each page is a Markdown file in `src/pages`, and the big tables are JSON files in `src/data`. Run `node build.mjs` to make the site again: it needs no packages, and it fails if a link inside the site is broken. The `README` has the details.

When you add something, say how you know it. A capture from a real extender is worth more than anything: the Xbox 360 and the Linksys DMA2100 and DMA2200 know things that no document mentions. **Remove addresses, account names, passwords and serial numbers from captures before you share them.**

## Not Microsoft

This is a community reference. It isn’t affiliated with, sponsored by or endorsed by Microsoft. Windows, Windows Media Center, Windows Media, Windows Vista and Xbox are trademarks of Microsoft Corporation. DLNA, Dolby, Linksys and other names belong to their owners. They’re used here only to say what something works with.

Microsoft’s documents are Microsoft’s copyright and aren’t reproduced here. Some of the technology may be covered by patents: the notice at the start of each document says what Microsoft allows.
