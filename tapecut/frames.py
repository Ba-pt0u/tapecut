"""Decode grayscale analysis frames with ffmpeg."""

import re
import subprocess
from collections import deque

from .media import popen as media_popen, run as media_run, tool

FPS, WINDOW, STEP = 5, 10, 5  # median over 2 s, sliding by 1 s


# every video is analysed at this size: the OCR misses most stamps at 1080p
SIZE = 720, 576
STILL_TIMEOUT = 30  # seconds


def medians(source, info, start: float = 0.0, duration: float | None = None, area=None):
    """Yield (time of the window centre, median frame): motion blurs out, the stamp stays."""
    import numpy as np

    width, height = SIZE
    filters = f"fps={FPS},format=gray,scale={width}:{height}"
    if area:  # (x, y, width, height) in pixels, cut before the costly median
        x, y, width, height = area
        filters += f",crop={width}:{height}:{x}:{y}"
    cmd = [tool("ffmpeg"), "-v", "error", "-nostdin", "-ss", f"{start:.3f}", "-i", str(source)]
    if duration is not None:
        cmd += ["-t", f"{duration:.3f}"]
    cmd += ["-map", "0:v:0", "-vf", filters, "-f", "rawvideo", "-"]
    size = width * height
    window, index, emitted = deque(maxlen=WINDOW), 0, False
    with media_popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        try:
            while len(data := process.stdout.read(size)) == size:
                window.append(np.frombuffer(data, np.uint8).reshape(height, width))
                index += 1
                if len(window) == WINDOW and (index - WINDOW) % STEP == 0:
                    emitted = True
                    yield start + (index - WINDOW / 2) / FPS, np.median(window, axis=0).astype(np.uint8)
            if not emitted and window:  # shorter than one window
                yield start + index / FPS / 2, np.median(window, axis=0).astype(np.uint8)
            if not index and not start:
                raise RuntimeError("ffmpeg could not decode this video")
        finally:
            process.kill()


def scene_cuts(source, start: float, duration: float):
    """Times of hard cuts inside [start, start + duration]."""
    start = max(0.0, start)
    run = media_run(
        [tool("ffmpeg"), "-v", "info", "-nostdin", "-ss", f"{start:.3f}", "-t", f"{duration:.3f}",
         "-i", str(source), "-map", "0:v:0", "-vf", "scale=160:120,select='gt(scene,0.3)',showinfo",
         "-f", "null", "-"],
        capture_output=True, text=True, errors="replace")
    return [start + float(t) for t in re.findall(r"pts_time:\s*([\d.]+)", run.stderr)]


CUTS_CHUNK = 300.0  # seconds of tape per ffmpeg call: progress and cancellation between two


def all_scene_cuts(source, duration: float, done=(0.0, ()), checkpoint=None, progress=None, cancelled=None):
    """Every hard cut of the tape, resuming after `done` (position, cuts). None when stopped."""
    start, found = done[0], list(done[1])
    while start < duration:
        if cancelled and cancelled():
            return None
        found += [round(t, 2) for t in scene_cuts(source, start, min(CUTS_CHUNK, duration - start))]
        start += CUTS_CHUNK
        if checkpoint:
            checkpoint((start, found))
        if progress:
            progress(min(1.0, start / duration))
    return found


def thumbnail(source, at: float, info: dict, width: int = 160) -> bytes:
    """A small picture for the segment list, with the shape of the displayed picture."""
    aspect = info.get("aspect") or info["width"] / info["height"]
    height = round(width / min(4.0, max(0.25, aspect)) / 2) * 2
    return _still(
        [tool("ffmpeg"), "-v", "error", "-nostdin", "-ss", f"{max(0.0, at):.3f}", "-i", str(source),
         "-frames:v", "1", "-vf", f"scale={width}:{height}", "-f", "image2", "-c:v", "mjpeg", "-q:v", "5", "-"], at)


def _still(cmd, at: float) -> bytes:
    """Output of an ffmpeg call producing one picture, which must not hang a request."""
    try:
        data = media_run(cmd, capture_output=True, timeout=STILL_TIMEOUT).stdout
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"no frame at {at:.1f} s: decoding took too long") from error
    if not data:
        raise ValueError(f"no frame at {at:.1f} s")
    return data


def jpeg(source, at: float, median: bool = False, info: dict | None = None) -> bytes:
    """One frame as JPEG; with median, what the date reader sees (grayscale)."""
    at = max(0.0, at)
    if median:
        import cv2

        for _, frame in medians(source, info, max(0.0, at - 1), 2):
            return cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes()
    return _still([tool("ffmpeg"), "-v", "error", "-nostdin", "-ss", f"{at:.3f}", "-i", str(source),
                   "-frames:v", "1", "-f", "image2", "-c:v", "mjpeg", "-q:v", "3", "-"], at)
