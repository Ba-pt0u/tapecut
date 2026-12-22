"""Read the date stamp burned into a frame: presence gate, OCR, date parsing.

Boxes are (x, y, width, height) as fractions of the coded frame, so that a profile
works whatever the capture resolution. numpy, OpenCV and the OCR engine are imported
lazily: the rest of the application runs without them.
"""

import datetime as dt
import logging
import re
from functools import lru_cache

ORDERS = ("dmy", "mdy", "ymd")
# calibration keeps whichever of these reads the typed date most often
READERS = {
    "box-x2": {"scale": 2, "pad": 20, "full": False},
    "box-x1": {"scale": 1, "pad": 20, "full": False},
    "box-x3": {"scale": 3, "pad": 20, "full": False},
    "box-x2-tight": {"scale": 2, "pad": 0, "full": False},
    "full": {"scale": 1, "pad": 0, "full": True},
}

_SEP = r"[\s./\-]+"
_EDGE_BEFORE, _EDGE_AFTER = r"(?<![\d:])", r"(?![\d:])"
_PATTERNS = {
    order: re.compile(_EDGE_BEFORE + _SEP.join(
        r"((?:19|20)\d\d)" if part == "y" else r"(\d{1,2})" for part in order) + _EDGE_AFTER)
    for order in ORDERS
}


def parse(text: str, order: str = "dmy"):
    """Return the first valid ISO date written in this order, or None."""
    for match in _PATTERNS[order].finditer(text):
        values = dict(zip(order, map(int, match.groups())))
        try:
            return dt.date(values["y"], values["m"], values["d"]).isoformat()
        except ValueError:
            continue
    return None


@lru_cache(maxsize=None)
def _engine():
    try:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError:  # successor package, for Python 3.13+
            from rapidocr import RapidOCR
    except ImportError as error:
        raise RuntimeError("date detection needs the OCR extra: pip install 'tapecut[ocr]'") from error
    engine = RapidOCR()
    logging.getLogger("RapidOCR").setLevel(logging.ERROR)  # it warns on every frame without text
    return engine


def ocr(gray):
    """Return [(four points, text)] for a grayscale image."""
    import cv2

    result = _engine()(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR), use_cls=False)
    if isinstance(result, tuple):  # rapidocr_onnxruntime
        return [(box, text) for box, text, _ in result[0] or []]
    if result.boxes is None:
        return []
    return list(zip(result.boxes, result.txts))


def lines(results):
    """Join the boxes of each text line, left to right."""
    boxes = sorted((sum(p[1] for p in b) / len(b), min(p[0] for p in b), max(p[1] for p in b)
                    - min(p[1] for p in b), t) for b, t in results)
    rows = []
    for y, x, height, text in boxes:
        if rows and abs(y - rows[-1][0]) < height / 2:
            rows[-1][1].append((x, text))
        else:
            rows.append((y, [(x, text)]))
    return [" ".join(t for _, t in sorted(row)) for _, row in rows]


def crop(frame, box):
    height, width = frame.shape[:2]
    x, y, w, h = box
    return frame[round(y * height):round((y + h) * height), round(x * width):round((x + w) * width)]


def presence(frame, box) -> float:
    """Share of the box with a strong horizontal gradient: burned-in text has many."""
    import cv2
    import numpy as np

    region = crop(frame, box)
    return float((np.abs(cv2.Sobel(region, cv2.CV_32F, 1, 0)) > 200).mean()) if region.size else 0.0


def read_lines(frame, box, reader="box-x2", engine=None):
    """Text lines seen by one reader on a grayscale frame."""
    import cv2

    spec, engine = READERS[reader], engine or ocr
    image = frame
    if not spec["full"]:
        image = crop(frame, box)
        if spec["scale"] != 1:
            image = cv2.resize(image, None, fx=spec["scale"], fy=spec["scale"],
                               interpolation=cv2.INTER_CUBIC)
        if pad := spec["pad"]:
            image = cv2.copyMakeBorder(image, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
    return lines(engine(image))


def first_date(text_lines, order="dmy"):
    return next((d for line in text_lines if (d := parse(line, order))), None)


def read(frame, box, reader="box-x2", order="dmy", engine=None):
    """Read the date on a grayscale frame, or None."""
    return first_date(read_lines(frame, box, reader, engine), order)
