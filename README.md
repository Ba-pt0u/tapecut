# tapecut

Split digitised camcorder and VHS captures into one video per recording date, using
the date stamp burned into the picture.

**Status: early development.** What works today: the engine and command line
(settings, source scanning, camcorder calibration, date detection, naming templates,
metadata, H.264 / HEVC / AV1 export with hardware detection). Not there yet: web
interface, Docker image publication and desktop builds. See [docs/ROADMAP.md](docs/ROADMAP.md).

## Try it

Needs Python 3.11 or 3.12 and `ffmpeg`/`ffprobe` on the PATH.

```sh
pip install ".[ocr]"
python -m tapecut config --source ~/Videos/tapes --output ~/Videos/clips
python -m tapecut scan
python -m tapecut encoders
python -m tapecut propose tape.avi            # where is the date stamp?
python -m tapecut calibrate mycam tape.avi --time 120 --box 330,455,710,520 --date 1998-05-30
python -m tapecut detect mycam tape.avi -o segments.json
python -m tapecut export tape.avi segments.json
```

`segments.json` holds times in seconds and ISO dates (`YYYY`, `YYYY-MM` or `YYYY-MM-DD`):

```json
[{"start": 0, "end": 90, "date": "1998-05-30", "title": "Beach"}]
```

Or with Docker (local build):

```sh
docker build -t tapecut .
docker run --rm -v "$PWD/data:/data" -v "$PWD/videos:/videos" tapecut scan
```

## Development

```sh
python -m unittest discover -s tests -v
```

Source files are never modified. License: GPL-3.0-or-later.
