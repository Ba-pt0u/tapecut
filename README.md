# <img src="packaging/tapecut.svg" alt="" width="40" align="top"> tapecut

Split digitised camcorder and VHS tapes into one video per recording date, using the date
stamp burned into the picture. Everything runs on your machine.

![Editor: player, timeline and dated segments](docs/screenshots/editor.png)

## Features
- Show tapecut once where your camcorder prints the date; it finds the recording days.
- Check and fix the segments on a timeline, add titles and places.
- Export to H.264, HEVC or AV1, with hardware encoding when available.
- File names from a template, date and place written into the video metadata.
- Source videos are never modified.
- Desktop app (Windows, macOS, Linux) and Docker image. English and French interface.

On five real tapes from two camcorders, 99.4 to 99.9 % of the running time got the right
date ([details](docs/DATE-DETECTION.md#evaluation-on-real-footage); three of them served to
tune the rules). Other camcorders may do worse: check the segments before deleting
anything. The screenshots show a generated test tape.

## Install
| System | Get it |
|---|---|
| Windows | `tapecut-windows-x86_64.zip` from the [releases](../../releases), unzip, run `tapecut.exe` |
| macOS | `tapecut-macos-arm64.zip` (Apple Silicon) or `-x86_64.zip` (Intel), unzip, open `tapecut.app` |
| Linux | `tapecut-linux-x86_64.AppImage`, `chmod +x`, run |
| Docker | `TAPECUT_PASSWORD=... docker compose up -d` with [compose.yaml](compose.yaml) |

The desktop builds are not signed: see [first start](docs/USER-GUIDE.md#first-start).

## Use
1. Choose the folder of your tapes and the output folder.
2. Open a tape, go where the date shows, **Calibrate camcorder**: the detection starts.
3. Check the days, **Export**.

Full instructions: [user guide](docs/USER-GUIDE.md).

| Tape list | Calibration | Settings |
|---|---|---|
| ![Tape list](docs/screenshots/tapes.png) | ![Boxing the date](docs/screenshots/calibrate.png) | ![Settings](docs/screenshots/settings.png) |

## Project
- [Contributing](CONTRIBUTING.md) · [Roadmap](docs/ROADMAP.md) · [Code audit](docs/AUDIT.md)
- License: GPL-3.0-or-later. Packages include [FFmpeg](https://ffmpeg.org) (GPL).
