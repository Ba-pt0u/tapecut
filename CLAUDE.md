# tapecut — notes for Claude Code sessions

Read `docs/ROADMAP.md` first (state, next steps, requirements), then
`docs/DATE-DETECTION.md` before touching detection.

## Working rules
- The maintainer writes in French: reply in French. Code, comments and docs are in English.
- Commit identity: `ba-pt0u <ba-pt0u@users.noreply.github.com>`. Never use a personal email.
- Push progressively, in small coherent commits.
- This is a public-grade repository: no real footage, no frames or glyphs cut from real
  footage, no family names, places or server details in code, fixtures, docs or CI logs.
- Source videos are never modified or overwritten.

## Commands
- Tests (need ffmpeg): `python -m unittest discover -s tests -v`
- Reader benchmark (Python 3.11 or 3.12, not 3.13+): `pip install -e ".[ocr]" && python tools/bench_readers.py`

## Evaluation data
The real-footage ground truth is private and stays on the maintainer's server; a cloud
session cannot reach it. Develop against synthetic data (`tools/make_synthetic.py`); work
that needs real footage is listed in `docs/DATA-TASKS.md`, done on the machine that has it
and contributed through `data/<topic>` branches.
