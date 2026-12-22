"""Benchmark OCR date reading on synthetic stamps, or on a private set given by GT_DIR.

GT_DIR holds frames/NNN.png (grayscale) and labels.json {"<index>": "YYYY-MM-DD"};
frames without a label have no date. Only aggregate figures are printed.
"""

import datetime as dt
import importlib
import json
import os
import random
import re
import time
from pathlib import Path

import cv2
import numpy as np

# x0, y0, x1, y1 on a 720x576 frame
BOX = tuple(int(v) for v in os.environ.get("BOX", "330,455,710,520").split(","))
DATE = re.compile(r"(?<![\d:])(\d{1,2})[\s./\-]+(\d{1,2})[\s./\-]+((?:19|20)\d\d)(?![\d:])")
# OCR=rapidocr benchmarks the successor package
ocr = importlib.import_module(os.environ.get("OCR", "rapidocr_onnxruntime")).RapidOCR()


def parse(text):
    if m := DATE.search(text):
        try:
            return dt.date(int(m[3]), int(m[2]), int(m[1])).isoformat()
        except ValueError:
            pass
    return None


def read(image):
    """Join the boxes of each text line, left to right, and return the first date."""
    found = ocr(cv2.cvtColor(image, cv2.COLOR_GRAY2BGR), use_cls=False)
    if isinstance(found, tuple):  # rapidocr_onnxruntime
        result = found[0]
    else:
        result = None if found.boxes is None else list(zip(found.boxes, found.txts, found.scores))
    boxes = sorted((float(np.mean([p[1] for p in b])), min(p[0] for p in b), t) for b, t, _ in result or [])
    lines = []
    for y, x, text in boxes:
        if lines and abs(y - lines[-1][0]) < 18:
            lines[-1][1].append((x, text))
        else:
            lines.append((y, [(x, text)]))
    return next((d for _, row in lines if (d := parse(" ".join(t for _, t in sorted(row))))), None)


def full_frame(frame):
    return read(frame)


def known_box(frame):
    x0, y0, x1, y1 = BOX
    crop = cv2.resize(frame[y0:y1, x0:x1], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    return read(cv2.copyMakeBorder(crop, 20, 20, 20, 20, cv2.BORDER_REPLICATE))


def synthetic(count=60):
    """Stamps drawn inside BOX on noisy gradients."""
    rng, noise = random.Random(3), np.random.default_rng(3)
    fonts = (cv2.FONT_HERSHEY_SIMPLEX, cv2.FONT_HERSHEY_DUPLEX, cv2.FONT_HERSHEY_PLAIN, cv2.FONT_HERSHEY_COMPLEX)
    for k in range(count):
        ramp = np.linspace(rng.randint(20, 120), rng.randint(100, 220), 720)
        image = np.clip(ramp + noise.normal(0, 18, (576, 720)), 0, 255).astype(np.uint8)
        day, month, year = rng.randint(13, 28), rng.randint(1, 12), rng.randint(1990, 2008)
        text = rng.choice([f"{day:02d}/{month:02d}/{year}", f"{day}.{month:>2}.{year}",
                           f"{day:02d}-{month:02d}-{year}", f"{day} {month} {year}"])
        font = fonts[k % len(fonts)]
        scale = 2.2 if font == cv2.FONT_HERSHEY_PLAIN else 1.0
        (width, _), _ = cv2.getTextSize(text, font, scale, 2)
        origin = (max(BOX[0], BOX[2] - width - 20), BOX[3] - 20)
        cv2.putText(image, text, origin, font, scale, 0, 6, cv2.LINE_AA)
        cv2.putText(image, text, origin, font, scale, 235, 2, cv2.LINE_AA)
        yield cv2.GaussianBlur(image, (3, 3), 0.7), f"{year}-{month:02d}-{day:02d}"


def private(folder):
    labels = json.loads((folder / "labels.json").read_text())
    for path in sorted((folder / "frames").glob("*.png")):
        frame = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        yield cv2.resize(frame, (720, 576)), labels.get(str(int(path.stem)))


def main():
    folder = os.environ.get("GT_DIR")
    data = list(private(Path(folder)) if folder else synthetic())
    for reader in (full_frame, known_box):
        start = time.time()
        results = [(reader(frame), truth) for frame, truth in data]
        elapsed = (time.time() - start) / len(data)
        dated = sum(t is not None for _, t in results)
        correct = sum(f == t for f, t in results if t)
        wrong = sum(f is not None and f != t for f, t in results if t)
        false_positive = sum(f is not None for f, t in results if t is None)
        print(f"{reader.__name__:11} correct {correct}/{dated}  wrong {wrong}  "
              f"false positives {false_positive}/{len(data) - dated}  {elapsed:.2f} s/frame")


if __name__ == "__main__":
    main()
