import subprocess
import tempfile
import unittest
from pathlib import Path

from tapecut import config, evaluate, export, jobs, media, naming


class Naming(unittest.TestCase):
    def test_default(self):
        got = naming.render("{date} - {title}", "%d-%m-%Y", date="1998-05-30", title="Plage")
        self.assertEqual(got, Path("30-05-1998 - Plage"))

    def test_partial_date_and_empty_title(self):
        self.assertEqual(naming.render("{date} - {title}", "%d-%m-%Y", date="1998-05"), Path("1998-05"))

    def test_title_cannot_escape(self):
        got = naming.render("{year}/{title}", "%Y", date="1998", title="../../etc/passwd")
        self.assertEqual(len(got.parts), 2)
        self.assertNotIn("..", got.parts)

    def test_bad_date(self):
        with self.assertRaises(ValueError):
            naming.parse_date("1998-02-30")


class Aspect(unittest.TestCase):
    def test_non_square_pixels(self):
        video = {"width": 720, "height": 576, "sample_aspect_ratio": "64:45"}
        self.assertAlmostEqual(media._aspect(video), 16 / 9)
        self.assertEqual(media._aspect({"width": 640, "height": 480, "sample_aspect_ratio": "0:1"}), 4 / 3)
        self.assertEqual(media._aspect({**video, "sample_aspect_ratio": "1:100000"}), 0.25)


class Evaluate(unittest.TestCase):
    def test_perfect(self):
        s = [{"start": 0, "end": 60, "date": "a"}, {"start": 60, "end": 90, "date": "b"}]
        r = evaluate.compare(s, s)
        self.assertEqual((r["time_correct"], r["boundary_recall"], r["false_boundaries"]), (1.0, 1.0, 0))


class Export(unittest.TestCase):
    def test_every_profile_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "tape.avi"
            subprocess.run(
                [media.tool("ffmpeg"), "-v", "error", "-f", "lavfi", "-i", "testsrc=size=720x576:rate=25",
                 "-f", "lavfi", "-i", "sine", "-t", "3", "-c:v", "mpeg4", "-c:a", "pcm_s16le", str(source)],
                check=True,
            )
            before = media.fingerprint(source)
            segment = {"start": 0.5, "end": 2.5, "date": "1998-05-30", "title": "Test", "lat": 48.85, "lon": 2.35}
            for profile, codec in (("compatible", "h264"), ("compact", "hevc"), ("maximum", "av1")):
                s = config.Settings(output=f"{tmp}/out", profile=profile, hardware="none")
                out = export.export_segment(source, segment, s)
                info = media.probe(out)
                self.assertEqual(info["video_codec"], codec)
                self.assertAlmostEqual(info["duration"], 2, delta=0.3)
            self.assertEqual(len(list(Path(tmp, "out").iterdir())), 3)
            self.assertEqual(media.fingerprint(source), before)


class EstimateTest(unittest.TestCase):
    def test_time_remaining(self):
        now = [100.0]
        remaining = jobs.estimator(lambda: now[0])
        self.assertIsNone(remaining(0.5))  # resumed midway
        now[0] += 2
        self.assertIsNone(remaining(0.55))  # too early to tell
        now[0] += 8
        self.assertEqual(remaining(0.6), 40)


if __name__ == "__main__":
    unittest.main()
