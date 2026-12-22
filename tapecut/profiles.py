"""Camcorder profiles: where the stamp is and how to read it, reusable across tapes."""

import uuid

from . import config, frames, stamp

SCHEMA = 1
AROUND = 6.0  # seconds searched on each side of the frame the user typed


def path():
    return config.data_dir() / "profiles.json"


def load() -> dict:
    return config.read_json(path(), {}).get("profiles", {})


def save(profile: dict) -> dict:
    profiles = load()
    profiles[profile["id"]] = profile
    config.write_json(path(), {"schema": SCHEMA, "profiles": profiles})
    return profile


def delete(profile_id: str) -> None:
    profiles = load()
    profiles.pop(profile_id, None)
    config.write_json(path(), {"schema": SCHEMA, "profiles": profiles})


def check_box(box):
    x, y, w, h = (float(v) for v in box)
    if not (0 <= x < 1 and 0 <= y < 1 and 0.01 <= w <= 1 - x + 1e-6 and 0.01 <= h <= 1 - y + 1e-6):
        raise ValueError("box outside of the frame")
    return [x, y, w, h]


def calibrate(source, info, at: float, box, date: str, name: str = "", engine=None) -> dict:
    """Try every reader and day/month order around `at`; keep what returns `date` most."""
    box = check_box(box)
    sample = [f for _, f in frames.medians(source, info, max(0.0, at - AROUND), 2 * AROUND)]
    if not sample:
        raise ValueError("no frame at this time")
    best = None
    for reader in stamp.READERS:
        # one OCR pass per frame: the three orders only differ in parsing
        texts = [stamp.read_lines(f, box, reader, engine) for f in sample]
        for order in stamp.ORDERS:
            found = [stamp.first_date(t, order) for t in texts]
            score = found.count(date)
            wrong = sum(d is not None and d != date for d in found)
            if score and (best is None or (score, -wrong) > best[:2]):
                best = (score, -wrong, reader, order)
        if best and best[0] >= 0.8 * len(sample) and best[1] == 0:
            break
    if best is None:
        raise ValueError("the typed date could not be read in this box")
    score, wrong, reader, order = best
    strength = max(stamp.presence(f, box) for f in sample)
    return save({"id": uuid.uuid4().hex[:12], "name": name or f"camcorder {len(load()) + 1}",
                 "box": box, "reader": reader, "order": order, "gate": strength * 0.3,
                 "score": [score, -wrong, len(sample)]})
