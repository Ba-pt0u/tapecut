"""End-to-end check on a generated tape: used to validate packaged builds."""

import os
import subprocess
import tempfile
import threading
import urllib.request
from pathlib import Path

from . import config, detect, export, media, profiles, server

DATES = ("1998-07-14", "1998-08-02")
BOX = (330 / 720, 455 / 576, 380 / 720, 65 / 576)


def _make(target):
    import cv2
    import numpy as np

    process = media.popen(
        [media.tool("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray",
         "-s", "720x576", "-r", "5", "-i", "-", "-c:v", "mpeg4", "-q:v", "3", str(target)],
        stdin=subprocess.PIPE)
    for number, date in enumerate(DATES):
        year, month, day = date.split("-")
        frame = np.full((576, 720), 60 + 120 * number, np.uint8)
        for colour, thickness in ((0, 6), (235, 2)):
            cv2.putText(frame, f"{day}.{month}.{year}", (430, 500), cv2.FONT_HERSHEY_SIMPLEX, 1.1,
                        colour, thickness, cv2.LINE_AA)
        process.stdin.write(frame.tobytes() * 100)  # 20 s
    process.stdin.close()
    if process.wait():
        raise RuntimeError("could not generate the test tape")


def run() -> int:
    previous = os.environ.get("TAPECUT_DATA")
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["TAPECUT_DATA"] = tmp
        try:
            tape = Path(tmp) / "tape.avi"
            _make(tape)
            info = media.probe(tape)
            profile = profiles.calibrate(tape, info, 8, BOX, DATES[0])
            found = detect.segments(tape, info, detect.scan(tape, info, profile))
            assert [s["date"] for s in found] == list(DATES), f"unexpected segments: {found}"
            print("detection: ok")
            for name in ("compatible", "compact", "maximum"):
                settings = config.Settings(output=f"{tmp}/out", profile=name)
                clip = export.export_segment(tape, found[0], settings)
                assert media.probe(clip)["duration"] > 15
                print(f"export {name}: ok")
            web = server.Server(run_jobs=False)
            threading.Thread(target=web.serve_forever, daemon=True).start()
            try:
                with urllib.request.urlopen(f"{web.url.split('?')[0]}static/app.js",
                                            timeout=10) as response:
                    raise AssertionError(f"unauthenticated access: {response.status}")
            except urllib.error.HTTPError as error:
                assert error.code == 403
            request = urllib.request.Request(f"{web.url.split('?')[0]}static/app.js",
                                             headers={"Authorization": f"Bearer {web.token}"})
            with urllib.request.urlopen(request, timeout=10) as response:
                assert b"route" in response.read()
            web.shutdown()
            web.server_close()
            print("web: ok")
        finally:
            if previous is None:
                del os.environ["TAPECUT_DATA"]
            else:
                os.environ["TAPECUT_DATA"] = previous
    print("selftest passed")
    return 0
