"""Read the date stamp inside a calibrated box.

All coordinates are on a 720x576 reference frame: the picture is stretched to it.
"""

import datetime as dt
import os
import re
import subprocess
import tempfile
from pathlib import Path

from .media import probe, tool

WIDTH, HEIGHT = 720, 576
SAMPLE_EVERY = 10  # seconds between two reads
WINDOW = 2  # seconds of frames medianed: moving picture blurs out, the stamp stays
FPS = 5
# share of box pixels with a strong horizontal gradient below which there is no text
GATE = 0.04
CUT_THRESHOLD = 0.15

_DATE = re.compile(r"(?<![\d:])(\d{1,2})[\s./\-]+(\d{1,2})[\s./\-]+((?:19|20)\d\d)(?![\d:])")
_engine = None


def cpu_count() -> int:
    if hasattr(os, "sched_getaffinity"):
        return len(os.sched_getaffinity(0))
    return os.cpu_count() or 1


def engine():
    """The OCR engine; kept behind this function so it can be replaced."""
    global _engine
    if _engine is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError as error:
            raise RuntimeError("date detection needs: pip install 'tapecut[ocr]'") from error
        _engine = RapidOCR(intra_op_num_threads=cpu_count())
    return _engine


def parse(text: str, order: str = "dmy"):
    """First date in the text as ISO, or None. A clock (HH:MM:SS) is not a date."""
    if m := _DATE.search(text):
        day, month = (int(m[1]), int(m[2])) if order == "dmy" else (int(m[2]), int(m[1]))
        try:
            return dt.date(int(m[3]), month, day).isoformat()
        except ValueError:
            pass
    return None


def text_lines(image):
    """[(text, [x0, y0, x1, y1])] with the boxes of a line joined left to right."""
    import cv2

    result, _ = engine()(cv2.cvtColor(image, cv2.COLOR_GRAY2BGR), use_cls=False)
    lines = []
    for points, text, _ in sorted(result or [], key=lambda r: sum(p[1] for p in r[0])):
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        box, middle = [min(xs), min(ys), max(xs), max(ys)], sum(ys) / len(ys)
        if lines and abs(middle - lines[-1][0]) < 18:
            lines[-1][1].append((box, text))
        else:
            lines.append((middle, [(box, text)]))
    joined = []
    for _, parts in lines:
        parts.sort()
        boxes = [b for b, _ in parts]
        joined.append((" ".join(t for _, t in parts),
                       [min(b[0] for b in boxes), min(b[1] for b in boxes),
                        max(b[2] for b in boxes), max(b[3] for b in boxes)]))
    return joined


def has_text(crop) -> bool:
    import cv2
    import numpy as np

    gradient = np.abs(cv2.Sobel(crop, cv2.CV_16S, 1, 0, ksize=3))
    return float((gradient > 200).mean()) > GATE


def read(crop, order: str = "dmy", scale: float = 2.0):
    """Date stamped in a grayscale crop of the calibrated box, or None."""
    import cv2

    image = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    image = cv2.copyMakeBorder(image, 20, 20, 20, 20, cv2.BORDER_REPLICATE)
    return next((d for text, _ in text_lines(image) if (d := parse(text, order))), None)


def _filters(box):
    x0, y0, x1, y1 = box
    return f"scale={WIDTH}:{HEIGHT},crop={x1 - x0}:{y1 - y0}:{x0}:{y0},format=gray"


def median_at(source: Path, time: float, box=(0, 0, WIDTH, HEIGHT)):
    """Median of the window starting at `time`, or None past the end of the video."""
    import numpy as np

    w, h = box[2] - box[0], box[3] - box[1]
    raw = subprocess.run(
        [tool("ffmpeg"), "-v", "error", "-nostdin", "-ss", f"{max(0.0, time):.3f}", "-t", str(WINDOW),
         "-i", str(source), "-an", "-vf", f"fps={FPS},{_filters(box)}", "-f", "rawvideo", "-"],
        capture_output=True, check=True,
    ).stdout
    count = len(raw) // (w * h)
    if not count:
        return None
    frames = np.frombuffer(raw[: count * w * h], np.uint8).reshape(count, h, w)
    return np.median(frames, axis=0).astype(np.uint8)


def scan(source: Path, box, progress=None):
    """One decoding pass: ([(time, median crop)], [(time, scene score)])."""
    import numpy as np

    source = Path(source)
    duration = probe(source)["duration"]
    w, h = box[2] - box[0], box[3] - box[1]
    size, per_sample, per_window = w * h, SAMPLE_EVERY * FPS, WINDOW * FPS
    samples = []
    with tempfile.TemporaryDirectory() as tmp:
        graph = (
            f"[0:v:0]split[a][b];[a]fps={FPS},{_filters(box)}[stamp];"
            f"[b]scale=160:120,select='gt(scene,{CUT_THRESHOLD})',metadata=print:file=cuts.txt[cuts]"
        )
        with open(Path(tmp) / "errors.txt", "w+b") as errors:
            process = subprocess.Popen(
                [tool("ffmpeg"), "-v", "error", "-nostdin", "-i", str(source.resolve()), "-an",
                 "-filter_complex", graph, "-map", "[stamp]", "-f", "rawvideo", "-",
                 "-map", "[cuts]", "-f", "null", os.devnull],
                stdout=subprocess.PIPE, stderr=errors, cwd=tmp,
            )
            try:
                window, index = [], 0
                while len(raw := process.stdout.read(size)) == size:
                    if index % per_sample < per_window:
                        window.append(np.frombuffer(raw, np.uint8).reshape(h, w))
                    if len(window) == per_window:
                        time = (index - per_window + 1) / FPS
                        samples.append((time, np.median(window, axis=0).astype(np.uint8)))
                        window = []
                        if progress:
                            progress(min(1.0, time / duration) if duration else 0.0, "decoding")
                    index += 1
                if process.wait():
                    errors.seek(0)
                    raise RuntimeError(errors.read().decode(errors="replace")[-2000:])
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                process.stdout.close()
        cuts, time = [], None
        log = Path(tmp) / "cuts.txt"
        for line in log.read_text().splitlines() if log.exists() else []:
            if m := re.search(r"pts_time:([\d.]+)", line):
                time = float(m[1])
            elif (m := re.search(r"scene_score=([\d.]+)", line)) and time is not None:
                cuts.append((time, float(m[1])))
    return samples, cuts
