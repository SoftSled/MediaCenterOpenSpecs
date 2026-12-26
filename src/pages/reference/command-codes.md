---
title: Command codes and API values
nav: Command codes and API values
desc: The numbers behind Media Center’s commands, special keys, pages and playback states.
section: Reference
order: 2
---
{meta} All values on this page were read from the assemblies in Media Center 6.3 (Windows 8.1).

## CommandCode

`Microsoft.MediaCenter.UI.CommandCode`: what a button press becomes inside Media Center. MCML’s `ShortcutHandler` accepts a smaller set, marked in the last column.

> [!note] These numbers aren’t the ids in the [extender binding table](/keybinds.html#what-an-extender-sends). Play is 4 here and 8 there.

{{commands}}

## Special keys in HTML add-ins

`SpecialKeys` in `ehshell`: key codes an HTML page in Media Center receives for remote buttons that have no ordinary key.

| Button | Key code |
|---|---|
| More information | −100 |
| DVD menu | −101 |
| Fast forward | −102 |
| Record | −103 |
| Rewind | −104 |
| Live TV | −105 |
| My TV | −106 |
| Recorded TV | −107 |
| Guide | −108 |
| OEMExtensibility0 to 11 | −110 to −121 |

## PageId

`Microsoft.MediaCenter.PageId`: where `MediaCenterEnvironment.NavigateToPage` can go.

| Value | Page | Value | Page |
|---|---|---|---|
| 0 | `ExtensibilityUrl` | 12 | `MyTV` |
| 1 | `FMRadio` | 13 | `MyVideos` |
| 2 | `InternetRadio` | 14 | `PhotoDetails` |
| 3 | `LiveTV` | 15 | `RecordedTV` |
| 4 | `ManageDisks` | 16 | `RecorderStorageSettings` |
| 5 | `MovieLibrary` | 17 | `ScheduledTVRecordings` |
| 6 | `MorePrograms` | 18 | `Slideshow` |
| 7 | `MusicAlbums` | 19 | `SlideshowSettings` |
| 8 | `MusicArtists` | 20 | `Start` |
| 9 | `MusicSongs` | 21 | `TVGuide` |
| 10 | `MyMusic` | 22 | `Visualizations` |
| 11 | `MyPictures` | 23 | `WebAddIn` |

## MediaType

| Value | Name | Value | Name |
|---|---|---|---|
| −1 | `Unknown` | 4 | `Dvd` |
| 0 | `TV` | 5 | `Dvr` |
| 1 | `Audio` | 6 | `Datacast` |
| 2 | `Video` | 7 | `MediaCollection` |
| 3 | `Radio` | | |

## PlayState

| Value | Name | Value | Name |
|---|---|---|---|
| 0 | `Stopped` | 3 | `Buffering` |
| 1 | `Paused` | 4 | `Finished` |
| 2 | `Playing` | 5 | `Undefined` |

## Dialogs

| `DialogButtons` (flags) | | `DialogResult` | |
|---|---|---|---|
| 0 | `None` | 0 | `Ok` |
| 1 | `Ok` | 1 | `Cancel` |
| 2 | `Cancel` | 2 | `Yes` |
| 4 | `Yes` | 3 | `No` |
| 8 | `No` | 4 | `Closed` |
| | | 5 | `Timeout` |
| | | 6 | `Active` |

> [!warn] The two don’t line up. Comparing a `DialogResult` with a `DialogButtons` value compiles after a cast and is wrong for every button.

## MediaItemPlaybackCapabilities

Flags: `AllowFastForward` 1, `AllowRewind` 2, `AllowSeekForward` 4, `AllowSeekBack` 8, `AllowNext` 16, `AllowPrevious` 32, `All` 63.
