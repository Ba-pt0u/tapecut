"""Decode grayscale analysis frames with ffmpeg."""

import re
import subprocess
import tempfile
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


def scene_cuts(source, start: float, duration: float, check: bool = False, stop=None):
    """Times of hard cuts inside [start, start + duration]. None when `stop()` interrupted it."""
    start = max(0.0, start)
    cmd = [tool("ffmpeg"), "-v", "info", "-nostdin", "-protocol_whitelist", "file",
           "-ss", f"{start:.3f}", "-t", f"{duration:.3f}", "-i", str(source), "-map", "0:v:0",
           "-vf", "scale=160:120,select='gt(scene,0.3)',showinfo", "-f", "null", "-"]
    with tempfile.TemporaryFile("w+", errors="replace") as log:
        with media_popen(cmd, stdout=subprocess.DEVNULL, stderr=log) as process:
            while process.poll() is None:
                if stop and stop():
                    process.kill()
                    return None
                try:
                    process.wait(0.2)
                except subprocess.TimeoutExpired:
                    pass
        log.seek(0)
        text = log.read()
    if check and process.returncode:
        raise RuntimeError(text.strip()[-500:] or "ffmpeg failed while looking for cuts")
    return [start + float(t) for t in re.findall(r"pts_time:\s*([\d.]+)", text)]


CUTS_CHUNK = 300.0  # seconds of tape per ffmpeg call: progress and a checkpoint between two
CUTS_GAP, CUTS_MAX = 2.0, 2000  # a noisy tape must not bury the timeline under marks


def all_scene_cuts(source, duration: float, done=(0.0, ()), checkpoint=None, progress=None, cancelled=None):
    """Every hard cut of the tape, resuming after `done` (position, cuts). None when stopped."""
    start, found = done[0], list(done[1])
    while start < duration:
        if cancelled and cancelled():
            return None
        cuts = scene_cuts(source, start, min(CUTS_CHUNK, duration - start), check=True, stop=cancelled)
        if cuts is None:
            return None
        for at in cuts:
            if len(found) < CUTS_MAX and (not found or at - found[-1] >= CUTS_GAP):
                found.append(round(at, 2))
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
        [tool("ffmpeg"), "-v", "error", "-nostdin", "-protocol_whitelist", "file", "-ss", f"{max(0.0, at):.3f}",
         "-i", str(source), "-frames:v", "1", "-vf", f"scale={width}:{height}", "-f", "image2", "-c:v", "mjpeg", "-q:v", "5", "-"], at)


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
