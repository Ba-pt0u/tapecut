import importlib.util
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tapecut import detect, media, profiles, segment, stamp


def reads(*spans):
    """spans of (count, date): one read every 10 s."""
    dates = [d for count, d in spans for _ in range(count)]
    return [(i * 10.0, d) for i, d in enumerate(dates)]


class Segments(unittest.TestCase):
    def test_two_dates_split_on_the_strongest_cut(self):
        got = segment.segments(reads((6, "1998-05-30"), (6, "1998-07-14")), [(53.0, 0.2), (57.0, 0.9)], 120)
        self.assertEqual([(s["start"], s["end"], s["date"]) for s in got],
                         [(0.0, 57.0, "1998-05-30"), (57.0, 120, "1998-07-14")])

    def test_misread_is_ignored(self):
        got = segment.segments(reads((5, "1998-05-30"), (1, "1998-05-80"), (5, "1998-05-30")), [], 110)
        self.assertEqual(len(got), 1)

    def test_short_run_is_absorbed(self):
        got = segment.segments(reads((5, "1998-05-30"), (2, "1998-05-20"), (5, "1998-05-30")), [], 120)
        self.assertEqual(len(got), 1)

    def test_unstamped_head_and_tail(self):
        got = segment.segments(reads((10, None), (5, "1998-01-01"), (10, None)), [], 250)
        self.assertEqual([s["date"] for s in got], ["", "1998-01-01", ""])
        self.assertIn("maybe_unset_clock", got[1]["flags"])
        self.assertEqual((got[0]["start"], got[-1]["end"]), (0.0, 250))

    def test_nothing_read(self):
        self.assertEqual(segment.segments(reads((3, None)), [], 30)[0]["flags"], ["no_date"])


class Parse(unittest.TestCase):
    def test_orders_and_clock(self):
        self.assertEqual(stamp.parse("31  7 1999"), "1999-07-31")
        self.assertEqual(stamp.parse("7/31/1999", "mdy"), "1999-07-31")
        self.assertIsNone(stamp.parse("18:02:54"))


@unittest.skipUnless(importlib.util.find_spec("rapidocr_onnxruntime"), "ocr extra not installed")
class Video(unittest.TestCase):
    def test_calibrate_then_detect(self):
        import cv2
        import numpy as np

        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"TAPECUT_DATA": tmp}):
            source = Path(tmp) / "tape.avi"
            process = subprocess.Popen(
                [media.tool("ffmpeg"), "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "720x576",
                 "-r", "5", "-i", "-", "-c:v", "mpeg4", "-q:v", "2", str(source)],
                stdin=subprocess.PIPE,
            )
            for text, shade in (("14/07/1998", 60), ("25/12/1998", 190)):
                frame = np.full((576, 720), shade, np.uint8)
                cv2.putText(frame, text, (420, 500), cv2.FONT_HERSHEY_SIMPLEX, 1.2, 0, 8, cv2.LINE_AA)
                cv2.putText(frame, text, (420, 500), cv2.FONT_HERSHEY_SIMPLEX, 1.2, 255, 2, cv2.LINE_AA)
                process.stdin.write(frame.tobytes() * 300)  # 60 s
            process.stdin.close()
            self.assertEqual(process.wait(), 0)
            profile, _ = profiles.calibrate("test", source, 20, [390, 450, 700, 520], "1998-07-14")
            got = detect.detect(source, profiles.load("test"))["segments"]
            self.assertEqual([s["date"] for s in got], ["1998-07-14", "1998-12-25"])
            self.assertAlmostEqual(got[0]["end"], 60, delta=1)
            self.assertIsNotNone(profiles.propose_box(source, samples=4))


if __name__ == "__main__":
    unittest.main()
