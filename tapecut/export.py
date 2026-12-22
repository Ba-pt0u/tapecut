import os
import re
import subprocess
from pathlib import Path

from . import encode, naming
from .media import probe, run as media_run, tool


def metadata_args(segment: dict):
    meta = {}
    day, _ = naming.parse_date(segment.get("date", ""))
    if day:
        meta["creation_time"] = f"{day.isoformat()}T12:00:00Z"
    if segment.get("title"):
        meta["title"] = segment["title"]
    if segment.get("lat") is not None and segment.get("lon") is not None:
        meta["location"] = meta["location-eng"] = f"{segment['lat']:+08.4f}{segment['lon']:+09.4f}/"  # ISO 6709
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


def target_path(source: Path, segment: dict, settings, index: int) -> Path:
    relative = naming.render(
        settings.name_template, settings.date_format, date=segment.get("date", ""),
        title=segment.get("title", ""), source=Path(source).stem, index=index,
    )
    return Path(settings.output) / relative.parent / f"{relative.name}.mp4"


def rename(clip: Path, source: Path, segment: dict, settings, index: int) -> Path:
    """Move an exported clip to the name its segment now asks for, never over another file."""
    wanted = target_path(source, segment, settings, index)
    numbered = re.fullmatch(re.escape(wanted.stem) + r"( \(\d+\))?", clip.stem)
    if clip.parent == wanted.parent and numbered:
        return clip
    wanted.parent.mkdir(parents=True, exist_ok=True)
    final = naming.unique(wanted)
    os.replace(clip, final)
    return final


def export_segment(source: Path, segment: dict, settings, index: int = 1) -> Path:
    source = Path(source)
    info = probe(source)
    if not 0 <= segment["start"] < segment["end"] <= info["duration"] + 1:
        raise ValueError(f"segment outside of video: {segment['start']}-{segment['end']}")
    if not settings.output:
        raise ValueError("no output folder configured")
    wanted = target_path(source, segment, settings, index)
    folder = wanted.parent
    folder.mkdir(parents=True, exist_ok=True)
    final = naming.unique(wanted)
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
            run = media_run(command(source, partial, segment, inputs, output),
                                 capture_output=True, text=True, errors="replace")
            if run.returncode == 0:
                final = naming.unique(final)
                os.replace(partial, final)
                return final
        raise RuntimeError(run.stderr.strip()[-2000:])
    finally:
        partial.unlink(missing_ok=True)


def retag(clip: Path, segment: dict) -> None:
    """Remux an exported clip with new metadata, without re-encoding."""
    partial = clip.with_name(f".{clip.stem}.part")
    try:
        run = media_run(
            [tool("ffmpeg"), "-v", "error", "-nostdin", "-y", "-i", str(clip), "-map", "0",
             "-map_metadata", "-1", "-c", "copy", *metadata_args(segment),
             "-movflags", "+faststart", "-f", "mp4", str(partial)],
            capture_output=True, text=True, errors="replace")
        if run.returncode:
            raise RuntimeError(run.stderr.strip()[-2000:])
        os.replace(partial, clip)
    finally:
        partial.unlink(missing_ok=True)
