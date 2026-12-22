# tapecut

Split digitised camcorder and VHS captures into one video per recording date, using
the date stamp burned into the picture.

**Status: early development.** Date detection, the web interface and export work and
are tested on synthetic tapes; accuracy on real footage is still being measured. Not there
yet: published Docker image and desktop builds. See [docs/ROADMAP.md](docs/ROADMAP.md).

## Try it

Needs Python 3.11+ and `ffmpeg`/`ffprobe` on the PATH.

```sh
pip install -e ".[ocr]"
python -m tapecut serve
```

In the interface: choose the folders, open a tape, calibrate the camcorder once (box the
date and type it), detect, check the segments, export.

The command line also works:

```sh
python -m tapecut config --source ~/Videos/tapes --output ~/Videos/clips
python -m tapecut scan
python -m tapecut encoders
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
