import os
import subprocess
from pathlib import Path

from . import encode, naming
from .media import probe, tool


def metadata_args(segment: dict):
    meta = {}
    day, _ = naming.parse_date(segment.get("date", ""))
    if day:
        meta["creation_time"] = f"{day.isoformat()}T12:00:00Z"
    if segment.get("title"):
        meta["title"] = segment["title"]
    if segment.get("lat") is not None and segment.get("lon") is not None:
        meta["location"] = meta["location-eng"] = f"{segment['lat']:+.4f}{segment['lon']:+.4f}/"
    if segment.get("place"):
        meta["comment"] = segment["place"]
    return [a for k, v in meta.items() for a in ("-metadata", f"{k}={v}")]


def command(source, target, segment, inputs, output):
    return [
        tool("ffmpeg"), "-v", "error", "-nostdin", "-y", *inputs,
        "-ss", f"{segment['start']:.3f}", "-i", str(source),
        "-t", f"{segment['end'] - segment['start']:.3f}",
        "-map", "0:v:0", "-map", "0:a:0?", *output,
        "-c:a", "aac", "-b:a", "160k", *metadata_args(segment),
        "-movflags", "+faststart", "-f", "mp4", str(target),
    ]


def export_segment(source: Path, segment: dict, settings, index: int = 1) -> Path:
    source = Path(source)
    info = probe(source)
    if not 0 <= segment["start"] < segment["end"] <= info["duration"] + 1:
        raise ValueError(f"segment outside of video: {segment['start']}-{segment['end']}")
    if not settings.output:
        raise ValueError("no output folder configured")
    relative = naming.render(
        settings.name_template, settings.date_format, date=segment.get("date", ""),
        title=segment.get("title", ""), source=source.stem, index=index,
    )
    folder = Path(settings.output) / relative.parent
    folder.mkdir(parents=True, exist_ok=True)
    final = naming.unique(folder / f"{relative.name}.mp4")
    partial = folder / f".{final.stem}.part"

    deinterlace = settings.deinterlace == "always" or (
        settings.deinterlace == "auto" and info["interlaced"]
    )
    backend = encode.choose(settings.profile, settings.hardware)
    # a hardware encoder can still fail on a particular file: retry on the CPU
    attempts = [backend] if backend == "software" else [backend, "software"]
    try:
        for attempt in attempts:
            inputs, output = encode.plan(settings.profile, attempt, deinterlace)
            run = subprocess.run(command(source, partial, segment, inputs, output),
                                 capture_output=True, text=True, errors="replace")
            if run.returncode == 0:
                final = naming.unique(final)
                os.replace(partial, final)
                return final
        raise RuntimeError(run.stderr.strip()[-2000:])
    finally:
        partial.unlink(missing_ok=True)
