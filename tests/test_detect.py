import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tapecut import detect, evaluate, frames, media, profiles, segment, stamp

HAS_OCR = all(importlib.util.find_spec(m) for m in ("cv2", "numpy")) and bool(
    importlib.util.find_spec("rapidocr_onnxruntime") or importlib.util.find_spec("rapidocr"))


def reads(*parts):
    out, clock = [], 0
    for seconds, date in parts:
        out += [(clock + i, date) for i in range(seconds)]
        clock += seconds
    return out


class Parse(unittest.TestCase):
    def test_layouts(self):
        for text in ("31  7 1999", "31.07.1999", "12:04 31. 7.1999", "31/7/1999"):
            self.assertEqual(stamp.parse(text), "1999-07-31", text)
        self.assertEqual(stamp.parse("7 31 1999", "mdy"), "1999-07-31")
        self.assertEqual(stamp.parse("1999-07-31", "ymd"), "1999-07-31")

    def test_clock_and_nonsense(self):
        for text in ("12:34:56", "31.02.1999", "1999", "99 99 1999"):
            self.assertIsNone(stamp.parse(text), text)


class Segments(unittest.TestCase):
    def test_two_dates_snapped_to_cut(self):
        got = segment.build(reads((200, "1998-07-14"), (200, "1998-08-02")), 400,
                            lambda a, b: [201.5])
        self.assertEqual([(s["start"], s["date"]) for s in got],
                         [(0.0, "1998-07-14"), (201.5, "1998-08-02")])

    def test_misreads_are_ignored(self):
        noisy = reads((100, "1998-07-14"), (1, "1998-07-19"), (30, "1998-07-14"),
                      (40, "1998-07-24"), (100, "1998-07-14"))
        self.assertEqual([s["date"] for s in segment.build(noisy, 271)], ["1998-07-14"])

    def test_undated_head_and_unset_clock(self):
        got = segment.build(reads((90, None), (100, "2000-01-01")), 190)
        self.assertEqual([s["flags"] for s in got], [["undated"], ["unset-clock"]])

    def test_unstamped_stretches_are_not_dated(self):
        tape = reads((100, "1998-07-14"), (300, None), (100, "1998-07-14"), (300, None))
        got = segment.build(tape, 800)
        self.assertEqual([s["date"] for s in got], ["1998-07-14", "", "1998-07-14", ""])

    def test_two_misread_dates_in_a_row_are_absorbed(self):
        tape = reads((100, "1998-07-14"), (15, "1998-07-04"), (15, "1998-01-14"), (100, "1998-07-14"))
        self.assertEqual(len(segment.build(tape, 230)), 1)

    def test_a_cut_does_not_erase_a_short_date(self):
        tape = reads((100, "1998-07-14"), (11, "1998-07-18"), (300, None))
        got = segment.build(tape, 411, lambda a, b: [112.0])
        self.assertEqual([s["date"] for s in got], ["1998-07-14", "1998-07-18", ""])

    def test_nothing_read(self):
        self.assertEqual(segment.build([], 12)[0]["end"], 12)


class Sampling(unittest.TestCase):
    def test_reads_every_second_with_few_ocr_calls(self):
        # a "region" is the date it shows; None is a sample the gate rejects
        tape = ["a"] * 47 + [None] * 30 + ["b"] * 43
        calls = []

        def read(region, *_):
            calls.append(region)
            return region

        def medians(*_, **__):
            return ((float(t), date or "") for t, date in enumerate(tape))

        profile = {"box": [0, 0, 1, 1], "reader": "full", "order": "dmy", "gate": 1}
        with mock.patch.object(detect.frames, "medians", medians), \
                mock.patch.object(stamp, "presence", lambda region, box: bool(region)), \
                mock.patch.object(stamp, "read", read):
            got = detect.scan("tape", {"duration": len(tape)}, profile)
        self.assertEqual([date for _, date in got], tape)
        self.assertLess(len(calls), len(tape) / 5)


@unittest.skipUnless(HAS_OCR, "OCR extra not installed")
class Pipeline(unittest.TestCase):
    def test_analysis_frames_have_one_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            tape = Path(tmp) / "hd.avi"
            subprocess.run([media.tool("ffmpeg"), "-v", "error", "-f", "lavfi", "-i",
                            "testsrc=size=1920x1080:rate=5:duration=3", str(tape)], check=True)
            _, frame = next(frames.medians(tape, media.probe(tape)))
        self.assertEqual(frame.shape, (576, 720))

    def test_calibrate_then_segment(self):
        sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
        import make_synthetic

        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, TAPECUT_DATA=tmp):
            tape = Path(tmp) / "tape.avi"
            truth = make_synthetic.make(tape, [(30, "1998-07-14"), (30, "1998-08-02")])
            info = media.probe(tape)
            profile = profiles.calibrate(tape, info, 10, make_synthetic.BOX, "1998-07-14")
            saved = []
            seen = detect.scan(tape, info, profile, checkpoint=lambda r: saved.append(len(r)))
            found = detect.segments(tape, info, seen)
            score = evaluate.compare(truth, found, tolerance=2)
            self.assertGreater(score["time_correct"], 0.95)
            self.assertEqual((score["boundary_recall"], score["false_boundaries"]), (1.0, 0))
            resumed = detect.scan(tape, info, profile, reads=seen[:20])
            self.assertAlmostEqual(len(resumed), len(seen), delta=1)
            self.assertIn(profile["id"], profiles.load())


if __name__ == "__main__":
    unittest.main()
