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
| M2 | Detection pipeline, calibration, HTTP API, UI, job queue, state | done; figures on real footage in DATE-DETECTION.md |
| M3 | Docker image on GHCR | built in CI, published by a `v*` tag |
| M4 | Desktop apps from a CI matrix (Windows, macOS arm64 + x86_64, Linux) | done, unsigned |
| M5 | Docs, synthetic fixtures, first release | docs done; release pending |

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

## After 1.0
Guiding rule: stay a small tool that does one thing. Ideas are ordered by value for effort.

| Priority | Improvement | Why |
|---|---|---|
| 1 | Automatic box proposal (prototype exists on `data/detection-prototype`) | calibration without drawing |
| 1 | Faster analysis: hardware decoding, recognition-only on a tight box | still 5 to 20 min per tape on an old CPU |
| 2 | Handle blinking stamps (the 2 s median can erase them) | one late boundary seen on real footage |
| 1 | Detect and export several tapes in one click | the usual workflow |
| 2 | Pin build inputs with checksums | reproducible, safer releases |
| 2 | Run the UI flow in CI with a browser | catch interface regressions |
| 2 | Undo and keyboard shortcuts in the editor | comfort |
| 2 | Tape list with pictures and state, time remaining, first-run guidance | comfort |
| 3 | Clock-time stamps to order clips within a day | finer splitting |
| 3 | Signed and notarised desktop builds | no warning at first start (paid certificates) |

Out of scope: video restoration, a media library, cloud sync, user accounts.

## Known limits
- Hardware encoding depends on the machine; old Intel iGPUs only do H.264, so HEVC and
  AV1 fall back to the CPU there.
- Hardware encode backends other than VAAPI H.264 have not been tested on real devices.
- Hardware decoding is not implemented.
- A blinking stamp can be erased by the 2 s median.
- Analysis frames are not deinterlaced (export and proxy are); effect not measured.
- A live-converted stream cannot be sought with the video element's own bar: use the timeline.
- Calibration is manual; there is no automatic box proposal.
