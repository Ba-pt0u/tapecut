# Roadmap

## Goal
A self-sufficient open-source application that splits digitised home tapes by the date
stamped in the picture: desktop apps (Windows, macOS, Linux) and a Docker image for
self-hosting.

## Requirements (from the maintainer)
- Automatic date-stamp detection, not tied to one camcorder.
- From the UI: choose source folder(s) and destination folder.
- Default naming convention (e.g. date in a chosen format, then title).
- Optimised compression: very little quality loss, good size reduction.
- Desktop apps need nothing pre-installed, are built by GitHub Actions and are easy to
  download from releases.
- Hardware-accelerated encode/decode wherever possible.
- Avoid proxy media if possible; if one is unavoidable, the user picks its resolution and
  it is encoded in hardware when available.

## Architecture
- One Python core + HTTP API, one web UI (split modules, French and English), one CLI.
- Desktop: PyInstaller bundle with static ffmpeg; pywebview window on Windows/macOS,
  default browser on Linux (AppImage).
- Docker: multi-arch (amd64, arm64), password protected.
- Playback: direct when the browser can play the file, otherwise on-the-fly conversion;
  optional proxy at a user-chosen height.
- License GPL-3.0-or-later. Expect 200 MB+ per desktop build; unsigned builds trigger
  warnings on Windows and macOS.

## State
| Milestone | Content | State |
|---|---|---|
| M0 | Engine, CLI, evaluation metrics, tests, CI | done |
| M1 | Choose how to read the stamp | done, see DATE-DETECTION.md |
| M2 | Detection pipeline, calibration, HTTP API, UI, job queue, state | next |
| M3 | Docker image published on GHCR | |
| M4 | Desktop apps from a CI matrix (Windows, macOS arm64 + x86_64, Linux) | |
| M5 | Docs, synthetic fixtures, first release | |

## M2, in suggested order
1. `tapecut/stamp.py`: presence gate + OCR reader on a calibrated box (see DATE-DETECTION.md).
2. Segmentation: reads to date segments, boundaries snapped to scene cuts. Score with
   `tapecut/evaluate.py`.
3. Camcorder profiles and assisted calibration: the user boxes the date and types it
   once; store box, day/month order and layout; reusable across tapes.
4. Project state: keyed by content hash (`media.fingerprint`), schema version, atomic
   writes; job queue; resume per segment.
5. HTTP API and UI: file list, player, timeline with editable segments (cut, merge,
   title, date, place with geocoding suggestions), export, retag metadata of exported
   clips, settings screen (folders, naming template, profile, hardware, proxy).

## Security and robustness checklist
- Desktop server: bind 127.0.0.1 on a random port, per-launch token, check the Host header.
- Guard every client-supplied path against traversal.
- Docker: run as non-root with PUID/PGID.
- Geocoding sends place text to a third party: make it explicit and optional.
- Check metadata retention for each output container.
- Releases: link the exact ffmpeg source (GPL); document how to open unsigned apps.

## Known limits
- Hardware encoding depends on the machine; old Intel iGPUs only do H.264, so HEVC and
  AV1 fall back to the CPU there.
- Hardware encode backends other than VAAPI H.264 have not been tested on real devices.
- Hardware decoding is not implemented yet.
- The settings `proxy_height` exists but nothing uses it yet.
