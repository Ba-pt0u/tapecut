# Code audit (version 1.0.0)

Scope: the Python package, web UI, packaging and CI. Method: manual review of the
request, file and process paths, `ruff` (bugbear and security rules), `pip-audit`, and the
automated tests. This is a self-review by the authors, not an independent audit. The
detection rules are judged by their figures, see DATE-DETECTION.md.

## Protections in place
| Risk | Measure |
|---|---|
| Web page calling the local server | per-launch token in a `SameSite=Strict` cookie, `Host` check, `Origin` and JSON checks on writes |
| Exposure on a network | refuses to listen beyond loopback without a password; constant-time comparison; wrong guesses delayed one at a time; a password changed from the interface is stored as a salted scrypt hash |
| Path traversal | videos addressed by content hash; folders limited to allowed roots; names built from a template are cleaned |
| Script injection | UI never uses `innerHTML`; restrictive Content-Security-Policy |
| Command injection | ffmpeg always run with an argument list, never a shell |
| Losing footage | sources opened read-only; exports never overwrite; partial files removed |
| Hostile media file | probing restricted to local files |
| Docker | runs as `PUID:PGID`; sources can be mounted read-only |
| Privacy | no telemetry; place lookup off by default |

## Fixed during this review
- Unread request bodies were parsed as the next request on kept-alive connections.
- A conversion pipe was left open after playback.
- GPS metadata was not ISO 6709.
- A video ffmpeg could not decode produced empty results instead of an error.
- Two desktop instances could run the same job queue.

## Accepted or open
| Severity | Finding |
|---|---|
| Medium | Build inputs are not pinned (except the OCR package): Python packages, FFmpeg "latest" builds, actions by tag, appimagetool without checksum. |
| Medium | No TLS; the Docker server needs a reverse proxy when exposed. |
| Low | Any authenticated user can change folders within the allowed roots; there is a single role. |
| Low | No global limit on request threads or frame extractions. |
| Low | A tape stays readable through the API after its folder is removed from the settings. |
| Low | Cancelling an export waits for the current segment to finish. |
| Low | The command line does not take the desktop lock. |

## Not tested
NVENC, Quick Sync, VideoToolbox and AMF on real devices; the desktop window on real
Windows and macOS sessions (CI runs the packaged program without a display); the online
place lookup; the arm64 image on real hardware.
