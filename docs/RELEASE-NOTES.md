First release.

- Detects the recording date burned into the picture, after a one-off camcorder calibration.
- Timeline editor, export to H.264 / HEVC / AV1 with metadata, English and French.
- Desktop packages for Windows, macOS (Apple Silicon and Intel) and Linux; Docker image
  (amd64, arm64) on ghcr.io.

The desktop packages are not signed: see the user guide for the first start. Check the
segments before relying on them.

They include unmodified GPL builds of FFmpeg 8.1 or later, from
https://github.com/BtbN/FFmpeg-Builds (Windows, Linux) and https://ffmpeg.martin-riedl.de
(macOS). `FFMPEG.txt` inside each package gives the exact version and download address;
sources are at https://ffmpeg.org/releases/.
