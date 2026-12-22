"""Camcorder profiles: where the stamp is and how to read it, calibrated once."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from . import config, naming, stamp
from .media import probe

VERSION = 1
SCALES = (2.0, 1.5, 1.0)


@dataclass
class Profile:
    name: str
    box: list  # [x0, y0, x1, y1] on the 720x576 reference frame
    order: str = "dmy"
    scale: float = 2.0


def path(name: str) -> Path:
    clean = naming.clean_component(name)
    if not clean:
        raise ValueError(f"invalid profile name: {name!r}")
    return config.data_dir() / "profiles" / f"{clean}.json"


def save(profile: Profile) -> None:
    config.write_json(path(profile.name), {"version": VERSION, **asdict(profile)})


def load(name: str) -> Profile:
    raw = json.loads(path(name).read_text(encoding="utf-8"))
    raw.pop("version", None)
    return Profile(**raw)


def check_box(box) -> list:
    x0, y0, x1, y1 = (int(v) for v in box)
    if not (0 <= x0 < x1 <= stamp.WIDTH and 0 <= y0 < y1 <= stamp.HEIGHT):
        raise ValueError(f"box outside the {stamp.WIDTH}x{stamp.HEIGHT} frame: {box}")
    return [x0, y0, x1, y1]


def calibrate(name: str, source: Path, time: float, box, date: str) -> tuple[Profile, dict]:
    """Keep the day/month order and scale that best return the date the user typed."""
    box = check_box(box)
    wanted, precision = naming.parse_date(date)
    if precision != "day":
        raise ValueError("calibration needs a full date: YYYY-MM-DD")
    crops = [c for offset in range(-6, 7, 2)
             if (c := stamp.median_at(source, time + offset, box)) is not None]
    scores = {}
    for order in ("dmy", "mdy"):
        for scale in SCALES:
            scores[order, scale] = sum(stamp.read(c, order, scale) == wanted.isoformat() for c in crops)
    order, scale = max(scores, key=scores.get)  # ties keep dmy and the larger scale
    if not scores[order, scale]:
        raise ValueError("the typed date was never read: adjust the box or pick a clearer moment")
    profile = Profile(name, box, order, scale)
    save(profile)
    ambiguous = wanted.day <= 12 and wanted.day != wanted.month
    return profile, {"matches": scores[order, scale], "tries": len(crops), "order_ambiguous": ambiguous}


# areas where camcorders print the date, most frequent first
REGIONS = [[x, y, x + 400, y + 100] for y in (440, 30, 370, 100) for x in (320, 0)]
ENOUGH_HITS = 4


def propose_box(source: Path, samples: int = 40, progress=None):
    """Box around the places where enlarged regions repeatedly show a date, or None."""
    import cv2

    duration = probe(source)["duration"]
    frames = []
    for i in range(samples):
        frame = stamp.median_at(source, duration * (i + 0.5) / samples)
        if frame is not None:
            frames.append(frame)
        if progress:
            progress((i + 1) / samples / 2, "sampling")
    for number, (x0, y0, x1, y1) in enumerate(REGIONS):
        hits = []
        for frame in frames:
            crop = frame[y0:y1, x0:x1]
            if not stamp.has_text(crop):
                continue
            large = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
            hits += [[b[0] / 2 + x0, b[1] / 2 + y0, b[2] / 2 + x0, b[3] / 2 + y0]
                     for text, b in stamp.text_lines(large)
                     if stamp.parse(text) or stamp.parse(text, "mdy")]
            if len(hits) >= ENOUGH_HITS:
                return _around(hits)
        if progress:
            progress(0.5 + (number + 1) / len(REGIONS) / 2, "searching")
    return None


def _around(hits) -> list:
    middle = sorted((b[1] + b[3]) / 2 for b in hits)[len(hits) // 2]
    near = [b for b in hits if abs((b[1] + b[3]) / 2 - middle) < 30]
    return check_box([
        max(0, min(b[0] for b in near) - 50), max(0, min(b[1] for b in near) - 15),
        min(stamp.WIDTH, max(b[2] for b in near) + 50), min(stamp.HEIGHT, max(b[3] for b in near) + 15),
    ])
