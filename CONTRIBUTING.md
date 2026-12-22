# Contributing

tapecut is meant to stay **small and simple**: one job (split tapes by date), few
dependencies, no framework in the web interface, no cloud service. A change that adds a
dependency or a setting needs a good reason.

## Setup
Python 3.11+ and `ffmpeg`/`ffprobe` on the PATH.

```sh
python -m venv .venv && . .venv/bin/activate
pip install -e ".[ocr]" ruff
python -m unittest discover -s tests -v
ruff check .
```

```sh
python -m tapecut serve
```

Test tape without private footage: `python tools/make_synthetic.py /tmp/tape.avi`.

## Layout
| Path | Role |
|---|---|
| `tapecut/frames.py`, `stamp.py`, `segment.py`, `profiles.py`, `detect.py` | detection |
| `tapecut/export.py`, `encode.py`, `naming.py`, `proxy.py` | output |
| `tapecut/project.py`, `jobs.py`, `config.py` | state |
| `tapecut/server.py`, `web/` | HTTP API and interface |
| `tapecut/desktop.py`, `packaging/`, `Dockerfile` | distribution |

## Rules
- **Never commit real footage**, frames or glyphs cut from it, family names, places or
  server details. Use generated data.
- Source videos are never modified or overwritten.
- The web UI builds elements with `h()` (no `innerHTML`); add every text in both languages
  in `web/i18n.js`.
- Code, comments and docs in English.
- Add a test with each behaviour change. Small, focused pull requests.
- Detection changes: read [DATE-DETECTION.md](docs/DATE-DETECTION.md); figures measured on
  private footage are reported as aggregates only ([DATA-TASKS.md](docs/DATA-TASKS.md)).

## Reporting a problem
Give the system, the tapecut version and `tapecut.log`, after removing file names and
paths. Describe the date stamp (position, format) rather than attaching a family video.

## Releasing
1. Set the version in `tapecut/__init__.py` and write `docs/RELEASE-NOTES.md`.
2. Merge, then push a tag `vX.Y.Z`: CI builds the desktop packages, creates the release and
   publishes the Docker image.
