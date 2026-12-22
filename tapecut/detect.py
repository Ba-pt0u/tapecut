"""The detection pipeline: median frames -> gate -> OCR -> segments."""

from . import frames, segment, stamp

OCR_EVERY = 1.0        # seconds between OCR calls while the box keeps changing
UNCHANGED = 6.0        # mean absolute difference below which the box is the same
CHECKPOINT = 60.0      # seconds of tape between two saves of the reads


def scan(source, info, profile, reads=None, checkpoint=None, progress=None, cancelled=None,
         engine=None):
    """Return [(time, date or None)], resuming after `reads` when given."""
    import numpy as np

    reads = [tuple(r) for r in reads or []]
    start = reads[-1][0] if reads else 0.0
    previous, previous_date, last_ocr, saved = None, None, -1e9, start
    for time, frame in frames.medians(source, info, max(0.0, start - 1)):
        if reads and time <= start + 0.5:
            continue
        if cancelled and cancelled():
            break
        date = None
        if stamp.presence(frame, profile["box"]) >= profile["gate"]:
            region = stamp.crop(frame, profile["box"]).astype(np.int16)
            same = (previous is not None and previous_date is not None
                    and np.abs(region - previous).mean() < UNCHANGED)
            # an identical box repeats the last read; re-check it from time to time
            if same and time - last_ocr < 5 * OCR_EVERY:
                date = previous_date
            else:
                date = stamp.read(frame, profile["box"], profile["reader"], profile["order"], engine)
                previous, previous_date, last_ocr = region, date, time
        reads.append((round(time, 2), date))
        if progress:
            progress(min(1.0, time / info["duration"]) if info["duration"] else 0.0)
        if checkpoint and time - saved >= CHECKPOINT:
            checkpoint(reads)
            saved = time
    if checkpoint:
        checkpoint(reads)
    return reads


def segments(source, info, reads):
    return segment.build(reads, info["duration"],
                         lambda start, length: frames.scene_cuts(source, start, length))
