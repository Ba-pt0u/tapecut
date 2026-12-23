"""One background worker and a persisted queue: an interrupted job resumes at start-up."""

import threading
import time
import traceback
import uuid

from . import config, detect, frames, profiles, project, proxy

SCHEMA = 1
KINDS = ("detect", "export", "proxy", "cuts")
KEEP = 50  # finished jobs remembered
SETTLE = 5  # seconds of work before the time remaining is worth showing


def estimator(clock=time.monotonic):
    """Seconds remaining, from the speed seen since the first report (a resumed job starts midway)."""
    first = []

    def remaining(value):
        now = clock()
        if not first:
            first.extend((now, value))
        elapsed, gained = now - first[0], value - first[1]
        return round((1 - value) * elapsed / gained) if elapsed >= SETTLE and gained > 0 else None

    return remaining


class Queue:
    def __init__(self, run=True):
        self.path = config.data_dir() / "jobs.json"
        self.changed = threading.Condition()
        self.cancelling = set()
        self.stopping = False
        self.jobs = config.read_json(self.path, {}).get("jobs", [])
        for job in self.jobs:
            if job["status"] == "running":
                job["status"] = "queued"
        if run:
            self.worker = threading.Thread(target=self._work, daemon=True)
            self.worker.start()

    def _save(self):
        finished = [j for j in self.jobs if j["status"] not in ("queued", "running")]
        for job in finished[:-KEEP]:
            self.jobs.remove(job)
        config.write_json(self.path, {"schema": SCHEMA, "jobs": self.jobs})

    def add(self, kind: str, tape_id: str, **options) -> dict:
        if kind not in KINDS:
            raise ValueError(f"unknown job: {kind}")
        project.load(tape_id)
        with self.changed:
            for job in self.jobs:
                if (job["kind"], job["tape"]) == (kind, tape_id) and job["status"] in ("queued", "running"):
                    if job["options"] != options:
                        raise ValueError("this tape is already queued with other choices")
                    return job
            job = {"id": uuid.uuid4().hex[:12], "kind": kind, "tape": tape_id, "options": options,
                   "status": "queued", "progress": 0.0, "error": ""}
            self.jobs.append(job)
            self._save()
            self.changed.notify_all()
            return job

    def cancel(self, job_id: str):
        with self.changed:
            for job in self.jobs:
                if job["id"] != job_id:
                    continue
                if job["status"] == "queued":
                    job["status"] = "cancelled"
                    self._save()
                elif job["status"] == "running":
                    self.cancelling.add(job_id)

    def list(self):
        with self.changed:
            return [dict(j) for j in self.jobs]

    def stop(self):
        with self.changed:
            self.stopping = True
            self.changed.notify_all()

    def _next(self):
        queued = [j for j in self.jobs if j["status"] == "queued"]
        return min(queued, key=lambda j: j["kind"] == "cuts", default=None)

    def _waiting(self) -> bool:
        with self.changed:
            return any(j["status"] == "queued" and j["kind"] != "cuts" for j in self.jobs)

    def _work(self):
        while True:
            with self.changed:
                self.changed.wait_for(lambda: self.stopping or self._next())
                if self.stopping:
                    return
                job = self._next()
                job["status"] = "running"
                self._save()
            try:
                self.run(job)
                status, error = ("cancelled" if job["id"] in self.cancelling else "done"), ""
                if job["kind"] == "cuts" and status == "done" and "cuts" not in project.load(job["tape"]):
                    status = "queued"  # it stepped aside
            except Exception as failure:
                traceback.print_exc()
                status, error = "failed", str(failure)[-500:]
            with self.changed:
                if not self.stopping:
                    job.update(status=status, error=error)
                    job.pop("remaining", None)
                    self.cancelling.discard(job["id"])
                    self._save()

    def run(self, job):
        settings = config.load()
        tape_id = job["tape"]

        remaining = estimator()

        def progress(value):
            with self.changed:  # the API copies and saves jobs meanwhile
                job["progress"] = round(value, 3)
                job["remaining"] = remaining(value)

        def cancelled():
            return self.stopping or job["id"] in self.cancelling

        tape = project.load(tape_id)
        source = project.source_of(tape)
        if job["kind"] == "export":
            project.export_all(tape_id, settings, progress, cancelled, job["options"].get("plan"))
        elif job["kind"] == "cuts":
            # only a convenience: it steps aside as soon as anything else is asked for
            found = frames.all_scene_cuts(
                source, tape["info"]["duration"], tape.get("cut_scan", (0.0, [])),
                lambda done: project.update(tape_id, cut_scan=done), progress,
                lambda: cancelled() or self._waiting())
            if found is not None:
                project.update(tape_id, cuts=found, cut_scan=(0.0, []))
        elif job["kind"] == "proxy":
            proxy.build(tape_id, source, tape["info"], settings.proxy_height, settings.hardware,
                        progress, cancelled)
        else:
            self._detect(tape, source, job["options"]["profile"], progress, cancelled)

    def _detect(self, tape, source, profile_id, progress, cancelled):
        profile = profiles.load()[profile_id]
        tape_id, info = tape["id"], tape["info"]
        if tape["profile"] != profile_id or tape["analysed"]:
            tape = project.update(tape_id, profile=profile_id, reads=[], analysed=False)
        reads = detect.scan(source, info, profile, tape["reads"],
                            lambda r: project.update(tape_id, reads=r), progress, cancelled)
        if not cancelled():
            segments = detect.segments(source, info, reads)
            project.update(tape_id, segments=segments, analysed=True, revision=tape.get("revision", 0) + 1)
