"""Score the whole pipeline on private footage; prints aggregate figures only.

    python tools/eval_segments.py TAPE TRUTH.json --at SECONDS --box X,Y,W,H --date YYYY-MM-DD

TRUTH.json: [{"start": 0, "end": 90, "date": "YYYY-MM-DD"}] ("" for undated parts).
--at is a time where the stamp shows --date; --box is in fractions of the frame.
Nothing is written to your tapecut data directory.
"""

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from tapecut import detect, evaluate, media, profiles  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("truth", type=Path)
    parser.add_argument("--at", type=float, required=True)
    parser.add_argument("--box", required=True)
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    truth = json.loads(args.truth.read_text(encoding="utf-8"))
    info = media.probe(args.video)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["TAPECUT_DATA"] = tmp
        profile = profiles.calibrate(args.video, info, args.at, args.box.split(","), args.date)
        started = time.time()
        reads = detect.scan(args.video, info, profile)
        found = detect.segments(args.video, info, reads)
    print(f"reader {profile['reader']}  order {profile['order']}  calibration {profile['score']}")
    print(f"tape {info['duration']:.0f} s  analysed in {time.time() - started:.0f} s")
    print(f"segments: {len(truth)} expected, {len(found)} found")
    for key, value in evaluate.compare(truth, found).items():
        print(f"{key}: {value:.3f}" if isinstance(value, float) else f"{key}: {value}")


if __name__ == "__main__":
    main()
