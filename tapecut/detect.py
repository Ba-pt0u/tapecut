"""Detect the dated segments of one video.

`progress(fraction, stage)` is called during the work; raising from it cancels.
"""

import json
from pathlib import Path

from . import config, segment, stamp
from .media import fingerprint, probe
from .profiles import Profile


def reads_path(source: Path) -> Path:
    return config.data_dir() / "reads" / f"{fingerprint(source)}.json"


def raw_reads(source: Path, profile: Profile, progress=None, fresh: bool = False) -> dict:
    """OCR results, kept so that segmentation rules can be changed without reading again."""
    key = {"box": list(profile.box), "order": profile.order, "scale": profile.scale,
           "every": stamp.SAMPLE_EVERY}
    cache = reads_path(source)
    if not fresh and cache.exists():
        saved = json.loads(cache.read_text(encoding="utf-8"))
        if saved["key"] == key:
            return saved
    samples, cuts = stamp.scan(source, profile.box, progress)
    reads = []
    for i, (time, crop) in enumerate(samples):
        date = stamp.read(crop, profile.order, profile.scale) if stamp.has_text(crop) else None
        reads.append((time, date))
        if progress:
            progress((i + 1) / len(samples), "reading")
    result = {"key": key, "reads": reads, "cuts": cuts}
    config.write_json(cache, result)
    return result


def detect(source: Path, profile: Profile, progress=None, fresh: bool = False) -> dict:
    """{"segments": [...], "read_rate": share of samples with a date, "warnings": [...]}"""
    source = Path(source)
    raw = raw_reads(source, profile, progress, fresh)
    reads = raw["reads"]
    segments = segment.segments(reads, raw["cuts"], probe(source)["duration"], stamp.WINDOW)
    rate = sum(bool(d) for _, d in reads) / len(reads) if reads else 0.0
    warnings = ["few_dates_check_profile"] if rate < 0.05 else []
    return {"segments": segments, "read_rate": round(rate, 3), "warnings": warnings}
