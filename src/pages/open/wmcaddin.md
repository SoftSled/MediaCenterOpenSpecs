---
title: The .wmcaddin format
nav: .wmcaddin packages
desc: One signed file with everything a Media Center add-in needs. It says what to install and never brings its own installer.
section: Open specs
order: 2
---
{open} Format 1. The packaging tool and the installer are {live} and tested against a simulated PC. **Installing on a real Media Center hasn’t been tried yet**, so details may still change.

Media Center add-ins usually come as an MSI that copies a library to the global assembly cache and runs `RegisterMCEApp.exe`. Each one does it a little differently, and many leave things behind. A `.wmcaddin` only describes what the add-in consists of. The installer is always the same one, so adding, updating and removing works the same way for all of them.

## The file

A short text header, an empty line, and then a zip file.

```text
WMCADDIN 1
key: <RSA modulus, Base64>
signature: <signature, Base64>

<zip>
```

- ASCII, lines end with LF only.
- `key` and `signature` come together or not at all: a package can be unsigned.
- Because of the header, ordinary zip programs may complain. Skip to after the empty line.

| Limit | |
|---|---|
| Header | 4,096 bytes |
| Package | 50 MB |
| Unpacked | 200 MB, counted while unpacking and not taken from the zip’s own numbers |
| Files | 2,000 |

### Signature

RSA with PKCS #1 v1.5 and SHA-256, over the bytes `WMCADDIN 1\n` followed by the zip. The key has at least 2,048 bits, and its exponent is always 65537, so only the modulus is in the file.

A valid signature says that the package is unchanged and who signed it. **It doesn’t say that you can trust them:** compare the key with the one you know. If an update is signed with another key than the version it replaces, the installer says so, and with `/quiet` it refuses.

To compare keys by eye, show the first 20 hexadecimal digits of the SHA-256 of the modulus, in groups of four: `3F2A-91C0-77DE-04B8-A6E1`.

## Inside the zip

| Path | |
|---|---|
| `addin.xml` | The manifest. Always the first entry |
| `lib/` | Libraries, for the global assembly cache |
| `register/` | Registration files for Media Center |
| `files/` | Anything else the add-in needs, folders allowed |
| `data/` | Starting versions of files that will change |

A package is refused if it has a file the manifest doesn’t mention, lacks one it does mention, has the same name twice (upper and lower case count as the same), or has a path that is absolute or contains `..` or `:`. Names use letters, digits, spaces and `. _ ( ) -`, at most 100 characters, and paths at most 180.

## addin.xml

```xml
<addin format="1" id="example-radio" version="1.2.0">
  <name>Example Radio</name>
  <publisher>Example Project</publisher>
  <description>Internet radio with presets.</description>
  <icon>files/icon.png</icon>

  <requires mediaCenter="6.1" />

  <library file="lib/ExampleRadio.dll" />
  <register file="register/radio.xml" />
  <file name="files/stations.xml" />

  <data folder="ExampleRadio">
    <file name="settings.xml" from="data/settings.xml" write="users" />
    <file name="radio.log" write="users" />
    <picture name="tile.png" resource="STARTMENU.QUICKLINK.MUSIC.FOCUS.PNG" />
  </data>

  <setting id="server" type="address" title="Station server" hint="For example http://radio.example"
           file="settings.xml" path="radio/server" />
  <setting id="quality" type="choice" title="Quality" file="settings.xml" path="radio/quality">
    <option value="high">High</option>
    <option value="low">Low, for slow connections</option>
  </setting>
</addin>
```

| Element | Needed | |
|---|---|---|
| `addin` | Yes | `format` is 1. `id`: lower case letters, digits and hyphens, at most 40, and not `wmc-central`. `version`: three numbers |
| `name`, `publisher` | Yes | At most 60 characters. The name is also used for files, so it has the same rules as they do |
| `description` | | At most 500 characters |
| `icon` | | PNG, 256×256, in `files/` |
| `requires` | | `mediaCenter`: 6.1 (Windows 7, and the default), 6.2, 6.3 or 6.4 |
| `library` | | A strong-named .NET 3.5 library. The file has the library’s own name, plus `.dll` |
| `register` | At least one | A registration file |
| `file` | | A file in `files/` |
| `data` | | A folder in `C:\ProgramData`, see below |
| `setting` | | Something to ask the user |

An element or attribute that isn’t in this list is an error, not something to skip: half an installation is worse than none.

**There’s deliberately no way to run a program**, install a service or change the registry. An add-in that needs that isn’t suited to this format.

### Data

Files here belong to the user. They’re created on the first installation and an update leaves them alone.

| | |
|---|---|
| `file name=` | A file in the data folder |
| `from=` | What it starts as. Without it, the file starts empty |
| `write="users"` | Ordinary users may change it. That includes the accounts of extenders |
| `picture resource=` | Copied out of **this PC’s** `ehres.dll`, so that nobody has to pass on Microsoft’s pictures |

### Settings

The installer asks for these and writes the answers to an XML file in the data folder, at `path`.

| Type | Answer |
|---|---|
| `text` | Anything up to 500 characters |
| `address` | A complete `http` or `https` address, without user name or password |
| `yesno` | `true` or `false` |
| `choice` | One of the `option` values |

There is no type for passwords, on purpose: the file is readable. Let the add-in ask for them itself.

## Registration files

The usual Media Center format, as for `RegisterMCEApp.exe`, with placeholders that the installer fills in:

| Placeholder | Becomes |
|---|---|
| `$(Library:Name)` | Full name of the library, with version and public key |
| `$(Data)` | The data folder |
| `$(Program)` | The program folder |

```xml
<application title="Example Radio" id="{11111111-1111-4111-8111-111111111111}"
             CompanyName="Example Project" description="Internet radio with presets.">
  <entrypoint id="{22222222-2222-4222-8222-222222222222}"
              addin="ExampleRadio.AddIn, $(Library:ExampleRadio)"
              title="radio" description="Listen to your stations."
              ImageUrl="$(Data)\tile.png">
    <category category="More Programs" />
  </entrypoint>
</application>
```

## What installing does

| Where | What |
|---|---|
| Global assembly cache | The libraries |
| `C:\Program Files\Media Center Add-ins\<id>\` | `lib`, `register` and `files`, and the package itself as `installed.wmcaddin` |
| `C:\ProgramData\<data folder>\` | The data |
| Programs and Features | An entry called `WmcAddIn-<id>` |

- `installed.wmcaddin` is the only record. Everything needed to remove the add-in is in it.
- The version before stays as `previous.wmcaddin`. If an update fails, the installer goes back to it.
- An older version than the installed one is refused: remove the newer one first.
- Another add-in with the same library, ids or data folder is refused too.
- Media Center has to be closed in every session, extenders included. Recording goes on without it.
- Removing leaves the data unless the user chooses otherwise.
- The installer needs administrator rights and .NET Framework 4.8.
- Only one installation runs at a time, guarded by the mutex `Global\WmcAddIns`.

## As an installer

For people without a tool that reads packages, `wmcaddin setup` adds the package to the end of a ready-made setup program:

| Part | |
|---|---|
| Setup program | |
| Package | Exactly as it was, so the signature still holds |
| Suggested answers | XML: `<answers><set id="server">http://radio.example</set></answers>` |
| Length of the package | 8 bytes, little-endian |
| Length of the answers | 8 bytes, little-endian |
| Mark | `WMCADDIN-SETUP-1`, 16 bytes |

`wmcaddin zip` makes the other kind: a zip with the plain setup program and the `.wmcaddin` beside it. `Setup.exe` installs the package in its own folder, and asks which one if there are several.

To read a combined installer, start from the end: the mark, the lengths, then the parts. The answers aren’t covered by the signature, so treat them as suggestions and check them like anything a user types.

| Switch | |
|---|---|
| `/quiet` | No window |
| `/set id=value` | Answer a setting |
| `/log file` | Write a log |
| `/package file` | Only for the plain setup program: install this package instead of the one beside it |
| `/uninstall` | Remove, and keep the settings. The plain setup program needs the id after it: `/uninstall example-radio` |
| `/settings` | With `/uninstall`: remove the settings too |

| Exit code | |
|---|---|
| 0 | Done |
| 1 | Failed |
| 2 | Media Center is open |
| 3 | Not possible on this PC |

## Making the same file twice

The same input should give the same package, so that others can check a build: `addin.xml` first, the rest sorted by name (ordinal), and every date set to 1 January 2000, 00:00.
