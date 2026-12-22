import subprocess
import sys
from functools import lru_cache

from .media import run as media_run, tool

# quality numbers are per encoder family: their scales are not comparable
PROFILES = {
    "compatible": {"codec": "h264", "software": ("libx264", ["-crf", "19", "-preset", "slow"]), "quality": 21},
    "compact": {"codec": "hevc", "software": ("libx265", ["-crf", "22", "-preset", "medium"]), "quality": 24},
    "maximum": {"codec": "av1", "software": ("libsvtav1", ["-crf", "30", "-preset", "6"]), "quality": 32},
}
BACKENDS = ("nvenc", "qsv", "vaapi", "videotoolbox", "amf")
VAAPI_DEVICE = "/dev/dri/renderD128"


def _candidates():
    if sys.platform == "darwin":
        return ("videotoolbox",)
    if sys.platform == "win32":
        return ("nvenc", "qsv", "amf")
    return ("nvenc", "qsv", "vaapi")


def video_args(codec: str, backend: str, quality: int):
    """Return (input args, extra filters, output args) for a hardware encoder."""
    enc, q = f"{codec}_{backend}", str(quality)
    if backend == "vaapi":
        return (["-vaapi_device", VAAPI_DEVICE], ["format=nv12", "hwupload"],
                ["-c:v", enc, "-rc_mode", "CQP", "-qp", q])
    options = {
        "nvenc": ["-preset", "p6", "-rc", "vbr", "-cq", q, "-b:v", "0"],
        "qsv": ["-global_quality", q, "-preset", "slower"],
        "videotoolbox": ["-q:v", str(max(1, 100 - 2 * quality + 10))],
        "amf": ["-rc", "cqp", "-qp_i", q, "-qp_p", q],
    }[backend]
    return [], ["format=yuv420p"], ["-c:v", enc, *options]


@lru_cache(maxsize=None)
def works(codec: str, backend: str) -> bool:
    """An encoder listed by ffmpeg may still fail on this machine, so really encode."""
    inputs, filters, output = video_args(codec, backend, 28)
    cmd = [tool("ffmpeg"), "-v", "error", "-nostdin", *inputs,
           "-f", "lavfi", "-i", "color=size=640x480:rate=25",
           "-frames:v", "5", "-vf", ",".join(filters), *output, "-f", "null", "-"]
    try:
        return media_run(cmd, capture_output=True, timeout=30).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def available(codec: str):
    return [b for b in _candidates() if works(codec, b)]


def choose(profile: str, hardware: str = "auto") -> str:
    codec = PROFILES[profile]["codec"]
    if hardware == "none":
        return "software"
    wanted = _candidates() if hardware == "auto" else (hardware,)
    return next((b for b in wanted if works(codec, b)), "software")


def plan(profile: str, backend: str, deinterlace: bool):
    spec = PROFILES[profile]
    filters = ["bwdif=mode=send_frame"] if deinterlace else []
    if backend == "software":
        name, options = spec["software"]
        inputs, output = [], ["-c:v", name, *options, "-pix_fmt", "yuv420p"]
    else:
        inputs, extra, output = video_args(spec["codec"], backend, spec["quality"])
        filters += extra
    if spec["codec"] == "hevc":
        output += ["-tag:v", "hvc1"]  # required by Apple players
    if filters:
        output = ["-vf", ",".join(filters), *output]
    return inputs, output
