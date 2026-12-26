import base64
import http.client
import json
import os
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from tapecut import frames, media, server


class Cuts(unittest.TestCase):
    def test_finds_the_change_of_scene(self):
        with tempfile.TemporaryDirectory() as folder:
            tape = Path(folder) / "two.avi"
            subprocess.run([media.tool("ffmpeg"), "-v", "error", "-f", "lavfi", "-i", "color=red:s=320x240:d=6",
                            "-f", "lavfi", "-i", "testsrc=s=320x240:d=6", "-filter_complex", "concat=n=2",
                            "-c:v", "mpeg4", str(tape)], check=True)
            self.assertEqual([round(t) for t in frames.all_scene_cuts(tape, 12.0)], [6])
            self.assertIsNone(frames.all_scene_cuts(tape, 12.0, cancelled=lambda: True))
            with self.assertRaises(RuntimeError):
                frames.all_scene_cuts(Path(folder) / "missing.avi", 12.0)


class Password(unittest.TestCase):
    def test_can_be_changed_and_survives_a_restart(self):
        def call(web, password, method, path, body=None):
            connection = http.client.HTTPConnection(*web.server_address, timeout=30)
            login = base64.b64encode(f"me:{password}".encode()).decode()
            connection.request(method, path, body and json.dumps(body),
                               {"Authorization": f"Basic {login}", "Content-Type": "application/json"})
            status = connection.getresponse().status
            connection.close()
            return status

        def run():
            web = server.Server(password="from-the-env", run_jobs=False)
            threading.Thread(target=web.serve_forever, daemon=True).start()
            self.addCleanup(web.server_close)
            self.addCleanup(web.shutdown)
            return web

        with tempfile.TemporaryDirectory() as data, mock.patch.dict(os.environ, TAPECUT_DATA=data), \
                mock.patch.object(server, "AUTH_DELAY", 0):
            web = run()
            change = {"current": "from-the-env", "new": "chosen later"}
            self.assertEqual(call(web, "from-the-env", "PUT", "/api/password",
                                  {**change, "current": "guess"}), 403)
            self.assertEqual(call(web, "from-the-env", "PUT", "/api/password", {**change, "new": "short"}), 400)
            self.assertEqual(call(web, "from-the-env", "PUT", "/api/password", change), 200)
            for one in (web, run()):
                self.assertEqual(call(one, "chosen later", "GET", "/api/state"), 200)
                self.assertEqual(call(one, "from-the-env", "GET", "/api/state"), 401)
            self.assertNotIn("chosen later", (Path(data) / "password.json").read_text())


class Api(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name).resolve()
        self.env = mock.patch.dict(os.environ, TAPECUT_DATA=str(root / "data"))
        self.env.start()
        (root / "videos").mkdir()
        self.tape = root / "videos" / "tape.avi"
        subprocess.run([media.tool("ffmpeg"), "-v", "error", "-f", "lavfi", "-i",
                        "testsrc=size=320x240:rate=25", "-f", "lavfi", "-i", "sine", "-t", "4",
                        "-c:v", "mpeg4", "-c:a", "pcm_s16le", str(self.tape)], check=True)
        self.root = root
        self.server = server.Server(roots=[root])
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.server.queue.worker.join(10)
        self.env.stop()
        self.tmp.cleanup()

    def call(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=60)
        headers = {"Authorization": f"Bearer {self.server.token}", "Content-Type": "application/json",
                   **(headers or {})}
        connection.request(method, path, None if body is None else json.dumps(body), headers)
        response = connection.getresponse()
        data = response.read()
        connection.close()
        if response.headers.get_content_type() == "application/json":
            data = json.loads(data)
        return response.status, data

    def test_guards(self):
        self.assertEqual(self.call("GET", "/api/state", headers={"Authorization": ""})[0], 403)
        self.assertEqual(self.call("GET", "/api/state", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.call("PUT", "/api/settings", {}, {"Origin": "http://evil.example"})[0], 403)
        self.assertEqual(self.call("PUT", "/api/settings", {}, {"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.call("GET", "/api/browse?path=/")[0], 403)
        self.assertEqual(self.call("PUT", "/api/settings", {"output": f"{self.root}/.."})[0], 403)
        self.assertEqual(self.call("GET", "/static/..%2fserver.py")[0], 404)
        self.assertEqual(self.call("GET", "/api/files/..")[0], 404)
        self.assertEqual(self.call("GET", "/api/geocode?q=x")[0], 403)
        with self.assertRaises(ValueError):
            server.Server(host="0.0.0.0")

    def test_edit_export_retag(self):
        status, _ = self.call("PUT", "/api/settings", {
            "sources": [str(self.root / "videos")], "output": str(self.root / "out"),
            "hardware": "none", "profile": "compatible"})
        self.assertEqual(status, 200)
        found = self.call("POST", "/api/scan", {})[1]["files"][0]
        self.assertEqual((found["segments"], found["kept"], found["done"]), (0, 0, 0))
        tape_id = found["id"]
        base = f"/api/files/{tape_id}"
        segments = [{"start": 0, "end": 2, "date": "1998-05-30"}, {"start": 2, "end": 4, "date": ""}]
        self.assertEqual(self.call("PUT", f"{base}/segments", {"segments": segments})[0], 200)
        self.assertEqual(self.call("PUT", f"{base}/segments",
                                   {"segments": [{"start": 3, "end": 99}]})[0], 400)
        self.assertEqual(self.call("GET", f"{base}/frame?t=1")[1][:2], b"\xff\xd8")
        self.assertEqual(self.call("PUT", f"{base}/segments", {"segments": [], "revision": 7})[0], 409)
        status, planned = self.call("GET", f"{base}/plan")
        self.assertEqual((status, len(planned["clips"]), planned["clips"][0]["done"]), (200, 2, False))
        self.assertEqual(self.call("POST", "/api/jobs", {"kind": "cuts", "id": tape_id})[0], 200)
        for _ in range(200):
            found = self.call("GET", base)[1].get("cuts")
            if found is not None:
                break
            time.sleep(0.1)
        self.assertIsInstance(found, list)
        self.assertEqual(len({c["name"] for c in planned["clips"]}), 2)
        job = {"kind": "export", "id": base.rsplit("/", 1)[1], "plan": "outdated"}
        self.assertEqual(self.call("POST", "/api/jobs", job)[0], 409)
        self.assertEqual(self.call("GET", f"{base}/thumb?t=99")[1][:2], b"\xff\xd8")
        status, part = self.call("GET", f"{base}/video", headers={"Range": "bytes=0-9"})
        self.assertEqual((status, len(part)), (206, 10))
        self.assertIn(b"ftyp", self.call("GET", f"{base}/stream?t=1")[1][:64])

        self.call("POST", "/api/jobs", {"kind": "export", "id": tape_id})
        for _ in range(600):
            job = next(j for j in self.call("GET", "/api/jobs")[1]["jobs"] if j["kind"] == "export")
            if job["status"] not in ("queued", "running"):
                break
            time.sleep(0.1)
        self.assertEqual(job["status"], "done", job["error"])
        self.assertEqual(self.call("GET", base)[1]["exported"], [True, True])
        before = sorted(p.name for p in (self.root / "out").iterdir())
        self.assertEqual(self.call("POST", f"{base}/retag", {})[1]["retagged"], 2)
        self.assertEqual(sorted(p.name for p in (self.root / "out").iterdir()), before)

        segments[0].update(title="Beach", place="Somewhere", lat=1.5, lon=-2.5)
        self.call("PUT", f"{base}/segments", {"segments": segments})
        self.assertEqual(self.call("POST", f"{base}/retag", {})[1]["retagged"], 2)
        clip = self.root / "out" / "1998-05-30 - Beach.mp4"
        self.assertTrue(clip.is_file())
        out = subprocess.run([media.tool("ffprobe"), "-v", "error", "-of", "json", "-show_format",
                              str(clip)], capture_output=True, text=True, check=True).stdout
        tags = json.loads(out)["format"]["tags"]
        self.assertEqual((tags["title"], tags["comment"]), ("Beach", "Somewhere"))
        self.assertTrue(tags["creation_time"].startswith("1998-05-30"))
        self.assertIn("+01.5000-002.5000", tags["location"])


if __name__ == "__main__":
    unittest.main()
