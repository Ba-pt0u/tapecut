"""Playback of files the browser cannot read: live conversion, or an optional proxy."""

import os
import subprocess
from pathlib import Path

from . import config, encode
from .media import popen as media_popen, tool


def path(tape_id: str, height: int) -> Path:
    return config.data_dir() / "proxies" / f"{tape_id}-{int(height)}.mp4"


def _command(source, info, height, start=0.0, hardware="auto"):
    backend = "software" if hardware == "none" else encode.choose("compatible", hardware)
    filters = ["bwdif=mode=send_frame"] if info["interlaced"] else []
    filters.append(f"scale=-2:'min({int(height)},ih)'")
    if backend == "software":
        inputs, output = [], ["-c:v", "libx264", "-preset", "veryfast", "-crf", "25", "-pix_fmt", "yuv420p"]
    else:
        inputs, extra, output = encode.video_args("h264", backend, 28)
        filters += extra
    return [tool("ffmpeg"), "-v", "error", "-nostdin", "-y", *inputs, "-ss", f"{start:.3f}",
            "-i", str(source), "-map", "0:v:0", "-map", "0:a:0?", "-vf", ",".join(filters),
            *output, "-g", "50", "-c:a", "aac", "-b:a", "128k"]


def stream(source, info, height, start=0.0, hardware="auto"):
    """A running ffmpeg whose stdout is a fragmented MP4 starting at `start`."""
    cmd = _command(source, info, height, start, hardware)
    cmd += ["-movflags", "frag_keyframe+empty_moov+default_base_moof", "-f", "mp4", "-"]
    return media_popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


def build(tape_id, source, info, height, hardware="auto", progress=None, cancelled=None) -> Path:
    final = path(tape_id, height)
    final.parent.mkdir(parents=True, exist_ok=True)
    partial = final.with_suffix(".part")
    attempts = [hardware] if hardware == "none" else [hardware, "none"]
    try:
        for attempt in attempts:  # a hardware encoder can fail on a particular file
            cmd = _command(source, info, height, hardware=attempt)
            cmd += ["-movflags", "+faststart", "-progress", "-", "-f", "mp4", str(partial)]
            with media_popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  text=True) as process:
                for line in process.stdout:
                    if cancelled and cancelled():
                        process.kill()
                        return final
                    key, _, value = line.partition("=")
                    if progress and key == "out_time_us" and value.strip().isdigit() and info["duration"]:
                        progress(min(1.0, int(value) / 1e6 / info["duration"]))
            if process.returncode == 0:
                os.replace(partial, final)
                return final
        raise RuntimeError("proxy encoding failed")
    finally:
        partial.unlink(missing_ok=True)
