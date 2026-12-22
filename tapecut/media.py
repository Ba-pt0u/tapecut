import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

EXTENSIONS = {
    ".avi", ".mp4", ".m4v", ".mov", ".mkv", ".mpg", ".mpeg", ".vob",
    ".ts", ".m2ts", ".mts", ".dv", ".wmv", ".3gp", ".webm",
}


def tool(name: str) -> str:
    """Bundled binary first (frozen app), then env override, then PATH."""
    if env := os.environ.get(f"TAPECUT_{name.upper()}"):
        return env
    exe = name + (".exe" if os.name == "nt" else "")
    bundled = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "bin" / exe
    if bundled.exists():
        return str(bundled)
    if found := shutil.which(name):
        return found
    raise RuntimeError(f"{name} not found")


# a windowed application on Windows would otherwise flash a console per ffmpeg call
_HIDDEN = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if os.name == "nt" else {}


def run(cmd, **options):
    return subprocess.run(cmd, **_HIDDEN, **options)


def popen(cmd, **options):
    return subprocess.Popen(cmd, **_HIDDEN, **options)


def scan(folders):
    for folder in folders:
        for root, dirs, files in os.walk(folder):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for name in sorted(files):
                if Path(name).suffix.lower() in EXTENSIONS and not name.startswith("."):
                    yield Path(root) / name


def fingerprint(path: Path, chunk: int = 1 << 20) -> str:
    """Identity that survives a move or rename: size plus first and last MiB."""
    size = path.stat().st_size
    h = hashlib.sha256(str(size).encode())
    with open(path, "rb") as f:
        h.update(f.read(chunk))
        f.seek(max(0, size - chunk))
        h.update(f.read(chunk))
    return h.hexdigest()[:24]


def probe(path: Path) -> dict:
    out = run(
        # a playlist disguised as a video must not make ffmpeg open other locations
        [tool("ffprobe"), "-v", "error", "-protocol_whitelist", "file", "-of", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    raw = json.loads(out)
    video = next((s for s in raw["streams"] if s["codec_type"] == "video"), None)
    if not video:
        raise ValueError(f"no video stream in {path}")
    audio = next((s for s in raw["streams"] if s["codec_type"] == "audio"), None)
    return {
        "duration": float(raw["format"].get("duration", 0)),
        "width": video["width"],
        "height": video["height"],
        "video_codec": video["codec_name"],
        "audio_codec": audio["codec_name"] if audio else None,
        "aspect": _aspect(video),
        "interlaced": video.get("field_order") in ("tt", "bb", "tb", "bt"),
        "container": Path(path).suffix.lower().lstrip("."),
    }


def _aspect(video: dict) -> float:
    """Shape of the displayed picture: camcorder pixels are not square."""
    num, _, den = video.get("sample_aspect_ratio", "").partition(":")
    pixel = int(num) / int(den) if num.isdigit() and den.isdigit() and int(num) and int(den) else 1.0
    # bounded: a crafted file must not make us scale pictures to enormous sizes
    return min(4.0, max(0.25, video["width"] * pixel / video["height"]))


def plays_in_browser(info: dict) -> bool:
    return (
        info["container"] in ("mp4", "m4v", "webm", "mov")
        and info["video_codec"] in ("h264", "vp8", "vp9", "av1")
        and info["audio_codec"] in (None, "aac", "mp3", "opus", "vorbis")
    )
