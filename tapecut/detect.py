"""The detection pipeline: median frames -> gate -> OCR -> segments."""

from . import frames, segment, stamp

EVERY = 10             # samples (seconds) between two OCR calls while the date holds
CHECKPOINT = 60.0      # seconds of tape between two saves of the reads


def pixels(info, box):
    """The box in pixels, rounded like stamp.crop."""
    width, height = frames.frame_size(info)
    x, y, w, h = box
    left, top = round(x * width), round(y * height)
    return (left, top, min(width, round((x + w) * width)) - left,
            min(height, round((y + h) * height)) - top)


def fill(dates, regions, low, high, read):
    """Date the samples between two read ones, reading more only where they disagree."""
    if high - low < 2:
        return
    inside = range(low + 1, high)
    middle = (low + high) // 2
    if dates[low] == dates[high]:
        if dates[low] is not None:
            for i in inside:
                dates[i] = dates[low] if regions[i] is not None else None
            return
        # nothing at either end: try once in between before giving the stretch up
        if (found := read(regions[middle])) is None:
            return
        dates[middle] = found
    else:
        dates[middle] = read(regions[middle])
    fill(dates, regions, low, middle, read)
    fill(dates, regions, middle, high, read)


def scan(source, info, profile, reads=None, checkpoint=None, progress=None, cancelled=None,
         engine=None):
    """Return [(time, date or None)], resuming after `reads` when given."""
    reads = [tuple(r) for r in reads or []]
    start = reads[-1][0] if reads else 0.0
    area, box, saved = None, profile["box"], start
    if not stamp.READERS[profile["reader"]]["full"]:
        area, box = pixels(info, box), [0.0, 0.0, 1.0, 1.0]

    def read(region):
        if region is None:  # the gate saw no text
            return None
        return stamp.read(region, box, profile["reader"], profile["order"], engine)

    pending = []  # (time, region or None) waiting for the next OCR call

    def flush():
        regions = [None] + [region for _, region in pending]
        dates = [None] * len(regions)
        low = 0
        if reads:
            dates[0] = reads[-1][1]
        else:
            low, dates[1] = 1, read(regions[1])
        high = len(regions) - 1
        if high > low:
            dates[high] = read(regions[high])
            fill(dates, regions, low, high, read)
        reads.extend((round(time, 2), date) for (time, _), date in zip(pending, dates[1:]))
        pending.clear()

    stopped = False
    for time, frame in frames.medians(source, info, max(0.0, start - 1), area=area):
        if start and time <= start + 0.5:
            continue
        if stopped := bool(cancelled and cancelled()):
            break
        has_text = stamp.presence(frame, box) >= profile["gate"]
        pending.append((time, frame if has_text else None))
        if progress:
            progress(min(1.0, time / info["duration"]) if info["duration"] else 0.0)
        if len(pending) >= EVERY:
            flush()
            if checkpoint and time - saved >= CHECKPOINT:
                checkpoint(reads)
                saved = time
    if pending and not stopped:
        flush()
    if checkpoint:
        checkpoint(reads)
    return reads


def segments(source, info, reads):
    return segment.build(reads, info["duration"],
                         lambda start, length: frames.scene_cuts(source, start, length))
