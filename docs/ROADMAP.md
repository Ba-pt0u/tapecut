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
| M2 | Detection pipeline, calibration, HTTP API, UI, job queue, state | built, tested on synthetic data only; see DATA-TASKS.md |
| M3 | Docker image published on GHCR | next |
| M4 | Desktop apps from a CI matrix (Windows, macOS arm64 + x86_64, Linux) | |
| M5 | Docs, synthetic fixtures, first release | |

## M2 layout
| Module | Role |
|---|---|
| `tapecut/frames.py` | ffmpeg decoding: median frames, scene cuts, stills |
| `tapecut/stamp.py` | presence gate, OCR readers, date parsing |
| `tapecut/segment.py` | reads to segments (pure functions) |
| `tapecut/profiles.py` | camcorder calibration |
| `tapecut/detect.py` | pipeline, resumable |
| `tapecut/project.py`, `jobs.py` | state per content hash, persisted queue |
| `tapecut/server.py`, `tapecut/web/` | HTTP API (standard library) and UI |

## M3 notes
- Install the `ocr` extra in the image; `opencv-python` (pulled by the OCR package) needs
  system libraries that the slim base lacks.
- Run `serve --host 0.0.0.0 --port 8000`, with `TAPECUT_PASSWORD` mandatory and
  `TAPECUT_ROOTS=/videos:/output`.
- Basic auth has no rate limit and no TLS: document a reverse proxy.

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
- A live-converted stream cannot be sought with the video element's own bar: use the timeline.
- Calibration is manual; there is no automatic box proposal.
