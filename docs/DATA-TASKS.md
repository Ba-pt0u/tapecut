# Tasks that need real footage

For the machine that holds the private data (a person or a Claude Code session).

## Workflow
- Start from the latest branch that contains M2 (`main` once merged, until then
  `claude/wizardly-davinci-nc22wz`).
- One branch per task, named `data/<topic>`, pushed to this repository.
- Commit identity: `ba-pt0u <ba-pt0u@users.noreply.github.com>`.
- Commit only code, docs and **aggregate figures**. Never footage, frames, crops, glyphs,
  labels, truth files, file names, family names, places or server details.
- Keep private data outside the clone, so that it cannot be added by mistake.
- Source videos are read-only.

## Setup
```sh
python3.12 -m venv .venv && . .venv/bin/activate
pip install -e ".[ocr]"
python -m unittest discover -s tests -v
```

## Tasks, by priority
| Branch | Task | Done when |
|---|---|---|
| `data/eval-segments` | Run `tools/eval_segments.py` on real tapes with a hand-made truth file | time_correct, boundary recall, false boundaries and analysis time reported in DATE-DETECTION.md |
| `data/thresholds` | Tune the gate, `UNCHANGED` and the constants of `segment.py` on those tapes | better or equal figures, with a synthetic test for each changed rule |
| `data/reader-bench` | `GT_DIR=... python tools/bench_readers.py`; compare `rapidocr` with `rapidocr-onnxruntime` | the OCR package to freeze for desktop builds is chosen |
| `data/ui-check` | Use `python -m tapecut serve` on an interlaced capture: calibration, playback, export, players reading the metadata | problems fixed or listed |
| `data/box-proposal` | Automatic box proposal (see "Open" in DATE-DETECTION.md) | proposes the right box on the real set |
| `data/speed` | Profile a one-hour tape; consider recognition-only on a tight box and hardware decoding | figures before and after |
| `data/hardware` | Run `python -m tapecut encoders` and an export on NVENC, Quick Sync, VideoToolbox, AMF | each backend marked tested or fixed |

## Truth file
```json
[{"start": 0, "end": 754, "date": "1998-07-14"}, {"start": 754, "end": 1300, "date": ""}]
```
Times in seconds, `""` for parts without a stamp.
