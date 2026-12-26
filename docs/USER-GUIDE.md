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

Change the password later in **Settings → Password**; the browser then asks for the new one.
It is kept hashed in `./data/password.json` and replaces `TAPECUT_PASSWORD`. Forgotten it?
Delete that file and restart the container: `TAPECUT_PASSWORD` applies again.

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

The tape list on the left (☰ to fold it, drag its edge to resize it) switches tapes. On the first start, choose the folder of your tapes and the output folder. The **Tapes**
page then shows each tape as a film strip of its days, with its next step; tick several of them to detect or export them in one go. Detection of several tapes
uses each tape's camcorder, or the one selected next to the buttons.

## 2. Calibrate the camcorder (once)
1. Open a tape and go to a moment where the date is clearly visible.
2. **Calibrate camcorder**: draw a box around the date with a little margin (**10 s earlier**
   and **10 s later** change the picture).
3. Type the date shown, then **Validate and detect dates**.

The profile is reused for every tape recorded with the same camcorder and stamp position.
A blinking stamp can be missed. If calibration fails, pick a moment with a calmer background or enlarge the box.
The **Camcorder** menu calibrates another one, forgets one, or runs the detection again.

## 3. Check
Detection reads the whole tape; this takes a while (the time remaining is shown) and
resumes if you close tapecut. Each day is a row beside the picture and a piece of the film
strip below it. Then:
- click a row or the strip to jump there;
- drag a boundary on the strip to move it (or select it and use the arrow keys, with Shift
  for bigger steps);
- in the open row, add a title and a place, correct the date (`YYYY`, `YYYY-MM` or
  `YYYY-MM-DD`), or tick **Skip** for a part you do not want;
- orange marks on the strip are **suggested cuts** (the picture changes there): jump with
  **N** / **P**, then cut, or **Cut at all of them**; they are looked up the first time you open a tape;
- hover the strip to see the picture at that moment; drag or use the wheel to move through the tape;
- **Cut here** splits at the current position, **Merge** joins a row with the one before;
- **Undo** and **Redo** apply to what you changed since you opened the tape.

| Key | Action |
|---|---|
| Space | play or pause |
| ← → (with Shift) | move 5 s (30 s) |
| ↑ ↓ | previous or next segment |
| N / P | next or previous suggested cut |
| C | cut here |
| Ctrl/⌘ Z, Ctrl/⌘ Shift Z | undo, redo |

| Mark | Meaning |
|---|---|
| no date | nothing readable there: type the date if you know it |
| clock probably unset | 1 January is often a camcorder whose clock was never set |

## 4. Export
**Export** lists the files about to be written, then writes one per segment. Running it
again only makes the missing ones. After changing a date, title or place, **Apply edits to
exports** (Camcorder menu) updates the metadata and file names without encoding again.
Changing start or end times needs a new export; the older file stays.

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
