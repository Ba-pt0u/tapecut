"""Write a synthetic tape with burned-in date stamps, and its ground truth.

    python tools/make_synthetic.py out.avi [--seconds 40]

Nothing here comes from real footage: moving shapes on gradients, OpenCV fonts.
"""

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from tapecut.media import tool  # noqa: E402

WIDTH, HEIGHT, FPS = 720, 576, 25
BOX = (330 / WIDTH, 455 / HEIGHT, 380 / WIDTH, 65 / HEIGHT)


def make(target, parts, fmt="{d:02d}.{m:02d}.{y}"):
    """parts: [(seconds, ISO date or "")]; each part gets its own background (a scene cut)."""
    rng = np.random.default_rng(1)
    process = subprocess.Popen(
        [tool("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray",
         "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "sine",
         "-shortest", "-c:v", "mpeg4", "-q:v", "3", "-c:a", "pcm_s16le", str(target)],
        stdin=subprocess.PIPE)
    truth, clock = [], 0.0
    for number, (seconds, date) in enumerate(parts):
        low, high = (20, 90) if number % 2 else (120, 210)
        background = np.tile(np.linspace(low, high, WIDTH), (HEIGHT, 1)).astype(np.uint8)
        text = ""
        if date:
            day = dt.date.fromisoformat(date)
            text = fmt.format(d=day.day, m=day.month, y=day.year)
        for i in range(round(seconds * FPS)):
            image = background.copy()
            for k in range(4):
                centre = (int((i * (9 + 3 * k) + 170 * k) % WIDTH), 90 + 85 * k)
                cv2.circle(image, centre, 45, 230 if number % 2 else 30, -1)
            image = cv2.add(image, rng.integers(0, 12, image.shape, np.uint8))
            if text:
                for colour, thickness in ((0, 6), (235, 2)):
                    cv2.putText(image, text, (430, 500), cv2.FONT_HERSHEY_SIMPLEX, 1.1, colour,
                                thickness, cv2.LINE_AA)
            process.stdin.write(image.tobytes())
        truth.append({"start": clock, "end": clock + seconds, "date": date})
        clock += seconds
    process.stdin.close()
    if process.wait():
        raise RuntimeError("ffmpeg failed")
    return truth


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("target", type=Path)
    parser.add_argument("--seconds", type=float, default=40)
    args = parser.parse_args()
    dates = ("1998-07-14", "1998-08-02", "1999-12-25")
    truth = make(args.target, [(args.seconds, d) for d in dates])
    args.target.with_suffix(".truth.json").write_text(json.dumps(truth, indent=1))
