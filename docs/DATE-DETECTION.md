# Date-stamp detection

## M1 comparison
Real set: 96 frames (2 s median, grayscale) from one camcorder, 40 with a date, labelled
by eye. Synthetic set: 60 stamps in other fonts and formats. CPU only.

| Reader | Real: correct / 40 | wrong | false positives / 56 | Synthetic / 60 | Time per frame |
|---|---|---|---|---|---|
| Glyph templates (hand-built for this camcorder) | 36 | 1 | 0 | 0 | 2 ms |
| RapidOCR, full frame | 11 | 0 | 0 | 40 (1 wrong) | 0.4 s |
| Tesseract, thresholded lower half | 5 | 1 | 0 | 11 | 0.17 s |
| **RapidOCR, known box, upscaled x2, with detection** | **39** | **0** | **0** | not measured | 1.3 s |
| RapidOCR, known box x1, with detection | 37 | 0 | 0 | not measured | 1.2 s |
| RapidOCR, known box x2, recognition only | 24 | 0 | 0 | not measured | 0.03 s |

Timings come from an old desktop CPU limited to 7 threads.

Caveats: most dated frames were selected by the template method's own presence gate, which
favours it; a single real camcorder; the box used for the "known box" rows was chosen by
hand for that camcorder (x 330-710, y 455-520 on a 720x576 frame).

## Decision
Calibrate the box once per camcorder, then run generic OCR (with its text detector) on
that box. No per-camcorder templates, no model training needed for now.

The best preprocessing is **not** universal. `tools/bench_readers.py` (synthetic stamps,
different from the M1 synthetic set above) gives:

| `tools/bench_readers.py` | full frame | known box x2 |
|---|---|---|
| Real set (40 dated) | 11 correct, 0 wrong | 39 correct, 0 wrong |
| Synthetic (60) | 46 correct, 0 wrong | 37 correct, 5 wrong |

So calibration should try several readers (scales, padding, full frame) on the frames
around the one the user typed, and keep the one that returns the typed date most often.
Requiring repeated identical reads (below) filters isolated misreads.

To keep it fast, only call OCR when the cheap presence gate fires, and about once per
second or when the box content changes.

Open: automatic box proposal (full-frame OCR is weak; try upscaled corners and bands over
many frames and keep the position that repeatedly parses as a date), and whether
recognition-only can work on a tighter box.

`rapidocr-onnxruntime` does not support Python 3.13+; see "OCR package" below.

## Implementation status
The pipeline applies the rules below. Its thresholds were checked on synthetic tapes and on
five real ones: presence gate at 30 % of the calibration frame's score (`profiles.py`), OCR every 10 s with
bisection where two reads disagree (`EVERY` in `detect.py`), constants in `segment.py`.

## OCR package
Desktop builds and Docker (Python 3.12) use `rapidocr-onnxruntime` 1.4.4. Its successor
`rapidocr` 3.10.1 (PP-OCRv6 small) is only the fallback for Python 3.13+.

| | `rapidocr-onnxruntime` | `rapidocr` |
|---|---|---|
| 40 stamped frames, best boxed reader | 39, 0 wrong | 40, 0 wrong |
| 40 stamped frames, full frame | 11 | 38 |
| Tape D, 46 instants, box x1: right / wrong | 37 / 0 | 34 / 5 |
| Tape D end to end: time correct / false boundaries | 99.4 % / 1 | 88.4 % / 6 |
| Tapes A, B, C, E end to end: time correct | 99.7 to 99.9 % | 99.7 to 99.97 % |

`rapidocr` is better on most frames, and reads stamps without a known box, but on one camcorder
font it drops or changes digits (25 read as 05). A wrong date is worse than a missed one.
Compare again with `OCR=rapidocr python tools/bench_readers.py` when its models change.

## What the earlier prototype taught
- Median of 5 fps over 2 s, sliding by 1 s: the moving picture blurs out, the stamp stays.
- Presence gate: horizontal Sobel on the box, count pixels with |gradient| > 200.
- A read counts only when identical reads repeat (gap <= 3 s); years with very few reads
  compared with the dominant one are misreads.
- Aggregate in 10 s buckets; drop runs seen fewer than 3 times; runs of one date no more than
  150 s apart are joined, absorbing whatever short runs lie between.
- No date read for more than 180 s: the stretch is left undated, mid-tape or at the tail
  (a shorter unstamped tail keeps the previous date).
- Boundaries: midpoint between two date runs, snapped to a scene cut within 15 s
  (ffmpeg `select='gt(scene,0.3)'` at 160x120).
- Tapes can start without a stamp: keep that head as its own segment (threshold 60 s).
- The same screen position may show a clock only (HH:MM:SS): that is not a date.
- Layouts seen: `31  7 1999` (spaced, no separators), `25.12.1996` with the time on the
  line above, `1. 1.2000`. Default camcorder dates such as 1 January usually mean an
  unset clock: flag them for review.

## Speed on real footage (7 cores of a 2012 desktop CPU)
| Video | Reading every second | Every 10 s with bisection |
|---|---|---|
| 576p, 64 min | 2118 s | 530 s |
| 576p, 98 min | not measured | 467 s |
| 1080p, 64 min | not measured | 1354 s (474 s once scaled to 720x576) |

Segments on the first video are identical before and after.

## Analysis frame size
On a 1080p transfer of a standard-definition tape, 9 to 11 of 56 stamped frames were read at
native resolution and 11 at 960x576; all 56 were read once the frame was scaled to 720x576.
Every video is therefore analysed at 720x576 (`SIZE` in `frames.py`).

## Evaluation on real footage
Three tapes (two 576p, one 1080p) with truth read by eye to about 2 s; they include unstamped
stretches of up to 50 minutes. `boundary` is the share found within 15 s.

| | Tape A | Tape B | Tape C (1080p) |
|---|---|---|---|
| M2: time correct / boundaries / false | 50 % / 50 % / 0 | 69 % / 71 % / 1 | 54 % / 33 % / 6 |
| Now: time correct / boundaries / false | 99.9 % / 100 % / 0 | 99.8 % / 100 % / 0 | 99.7 % / 100 % / 0 |
| Now: analysis time (7 cores, 2012 CPU) | 526 s / 64 min | 466 s / 98 min | 474 s / 64 min |

The rules above were tuned on these three tapes. Two more tapes, evaluated afterwards with no
change to the code:

| | Tape D (132 min) | Tape E (69 min, other camcorder) |
|---|---|---|
| time correct / boundaries / false | 99.4 % / 92 % / 1 | 99.7 % / 100 % / 0 |
| analysis time | 1357 s | 300 s |

Known limit: where the stamp blinks, the 2 s median can erase it. On tape D this placed one
boundary 41 s late. Build the truth from medians or full-rate frames: isolated frames miss a
blinking stamp.
