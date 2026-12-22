# User guide

## First start
| System | Unsigned application warning |
|---|---|
| Windows | "Windows protected your PC": **More info**, then **Run anyway**. |
| macOS | Open it once, then System Settings, Privacy & Security, **Open Anyway**. |
| Linux | If the AppImage does not start (no FUSE): `./tapecut-*.AppImage --appimage-extract-and-run` |

On Windows and macOS tapecut opens in its own window. On Linux it opens in your browser;
use **Quit** (top right) to stop it.

## Docker
Put your tapes in `./videos`, then:

```sh
TAPECUT_PASSWORD=choose-one docker compose up -d
```

Open http://localhost:8000 (any user name, your password). In **Settings** pick `/videos`
as source and `/output` as destination. `PUID`/`PGID` set the owner of the exported files.
For Intel or AMD hardware encoding, uncomment `devices` in `compose.yaml`.

To reach it from other machines, keep the password and put an HTTPS reverse proxy in front:
tapecut itself does not encrypt traffic.

## 1. Settings
| Setting | Meaning |
|---|---|
| Source folders | where your captured tapes are; only read |
| Output folder | where clips are written |
| File name template | `{date} {title} {source} {index} {year} {month} {day}`; `/` creates subfolders |
| Date format | for `{date}`, e.g. `%Y-%m-%d` or `%d-%m-%Y` |
| Compression | Compatible (H.264) plays everywhere; Compact (HEVC) is smaller; Smallest (AV1) is slow without hardware |
| Deinterlace | leave on Automatic |
| Place lookup | off by default: when on, the text you type is sent to OpenStreetMap |

On the first start, the **Tapes** page shows what to do. It lists your tapes with their
state; tick several of them to detect or export them in one go. Detection of several tapes
uses each tape's camcorder, or the one selected next to the buttons.

## 2. Calibrate the camcorder (once)
1. Open a tape and pause where the date is clearly visible.
2. **Calibrate camcorder**, draw a box around the date with a little margin.
3. Type the date shown and **Validate**.

The profile is reused for every tape recorded with the same camcorder and stamp position.
A blinking stamp can be missed. If calibration fails, pick a moment with a calmer background or enlarge the box.

## 3. Detect and check
**Detect dates** reads the whole tape; this takes a while (the time remaining is shown), and
resumes if you close tapecut.
Each segment has a card with a picture. Then:
- click the picture or the timeline to jump there;
- drag a boundary on the timeline to move it (or select it and use the arrow keys, with
  Shift for bigger steps);
- correct a date (`YYYY`, `YYYY-MM` or `YYYY-MM-DD`), add a title and a place;
- **Cut here** splits at the current position, **Merge with previous** joins two segments;
- tick **Skip** for parts you do not want;
- **Undo** and **Redo** apply to what you changed since you opened the tape.

| Key | Action |
|---|---|
| Space | play or pause |
| ← → (with Shift) | move 5 s (30 s) |
| ↑ ↓ | previous or next segment |
| C | cut here |
| Ctrl/⌘ Z, Ctrl/⌘ Shift Z | undo, redo |

| Mark | Meaning |
|---|---|
| no date | nothing readable there: type the date if you know it |
| clock probably unset | 1 January is often a camcorder whose clock was never set |

## 4. Export
**Export** writes one file per segment. Running it again only makes the missing ones.
After changing a date, title or place, **Apply edits to exports** updates the metadata and
file names without encoding again. Changing start or end times needs a new export; the
older file stays.

## Playback
Formats the browser cannot read (AVI, DV, MPEG-2...) are converted on the fly. **Make a lighter proxy** creates a seekable copy, stored with tapecut's data.
On macOS a proxy may be required. The
macOS window needs Safari 16 or later.

## Your data
| System | Settings, profiles, proxies, log |
|---|---|
| Windows | `%APPDATA%\tapecut` |
| macOS | `~/Library/Application Support/tapecut` |
| Linux | `~/.local/share/tapecut` |
| Docker | the `/data` volume |

The `TAPECUT_DATA` variable moves it. Deleting that folder resets tapecut; your videos
and clips are not touched.

## Command line
```sh
tapecut scan                  # list source videos
tapecut encoders              # hardware encoders that work here
tapecut selftest              # check the installation
tapecut serve --port 8000     # web interface without a window
```
