"""Per-tape state, keyed by content hash so that moving or renaming a file keeps it."""

import hashlib
import json
import os
import re
import threading
from pathlib import Path

from . import config, export, media, naming

SCHEMA = 1
_ID = re.compile(r"[0-9a-f]{24}")
lock = threading.RLock()  # the API and the worker both write projects


def _path(tape_id: str) -> Path:
    if not _ID.fullmatch(tape_id):
        raise KeyError(tape_id)
    return config.data_dir() / "projects" / f"{tape_id}.json"


def load(tape_id: str) -> dict:
    project = config.read_json(_path(tape_id), None)
    if project is None:
        raise KeyError(tape_id)
    return project


def save(project: dict) -> dict:
    with lock:
        config.write_json(_path(project["id"]), project)
    return project


def update(tape_id: str, **changes) -> dict:
    with lock:
        return save({**load(tape_id), **changes})


def register(path: Path) -> dict:
    """Create the project of a source file, or refresh its location."""
    tape_id = media.fingerprint(path)
    with lock:
        try:
            project = load(tape_id)
        except KeyError:
            project = {"schema": SCHEMA, "id": tape_id, "info": media.probe(path), "profile": "",
                       "reads": [], "analysed": False, "segments": [], "exports": {}}
        project.update(source=str(path), name=path.name)
        return save(project)


def exported(project: dict, segment: dict, settings) -> bool:
    """Whether the clip of a segment was written and is still there."""
    target = project["exports"].get(export_key(segment, settings))
    return bool(target) and Path(target).is_file()


def summary(project: dict, settings) -> dict:
    kept = [s for s in project["segments"] if not s.get("skip")]
    return {"id": project["id"], "name": project["name"], "source": project["source"],
            "info": project["info"], "analysed": project["analysed"], "profile": project["profile"],
            "segments": len(project["segments"]), "kept": len(kept),
            "clips": [{k: s.get(k) for k in ("start", "end", "date", "skip")} for s in project["segments"]],
            "done": sum(exported(project, s, settings) for s in kept)}


def scan(settings) -> list:
    found = []
    exported = Path(settings.output).resolve() if settings.output else None
    for path in media.scan(settings.sources):
        if exported and path.resolve().is_relative_to(exported):
            continue  # exported clips are not tapes, even with the output inside a source
        try:
            found.append(summary(register(path), settings))
        except Exception as error:  # a broken file must not hide the others
            found.append({"id": "", "name": path.name, "source": str(path), "error": str(error)[-300:]})
    return found


def source_of(project: dict) -> Path:
    path = Path(project["source"])
    if not path.is_file():
        raise ValueError("source file not found: scan again")
    return path


def clean_segments(segments, duration: float) -> list:
    """Validate client-supplied segments."""
    out = []
    for s in segments:
        start, end = float(s["start"]), float(s["end"])
        if not 0 <= start < end <= duration + 1:
            raise ValueError(f"segment outside of video: {start}-{end}")
        item = {"start": round(start, 2), "end": round(end, 2), "date": str(s.get("date") or ""),
                "title": str(s.get("title") or "")[:200], "place": str(s.get("place") or "")[:300],
                "flags": [str(f) for f in s.get("flags", [])], "skip": bool(s.get("skip"))}
        naming.parse_date(item["date"])
        if s.get("lat") is not None and s.get("lon") is not None:
            item["lat"], item["lon"] = float(s["lat"]), float(s["lon"])
            if not (-90 <= item["lat"] <= 90 and -180 <= item["lon"] <= 180):
                raise ValueError("invalid coordinates")
        out.append(item)
    out.sort(key=lambda s: s["start"])
    return out


def export_key(segment: dict, settings) -> str:
    """Changes to times or encoding need a new file; metadata alone is retagged."""
    what = [segment["start"], segment["end"], settings.output, settings.profile, settings.deinterlace]
    return hashlib.sha256(json.dumps(what).encode()).hexdigest()[:16]


def plan_version(project: dict, settings) -> str:
    """Changes whenever an export would no longer write what was shown to the user."""
    what = [[s for s in project["segments"] if not s.get("skip")], settings.output, settings.profile,
            settings.deinterlace, settings.name_template, settings.date_format]
    return hashlib.sha256(json.dumps(what, sort_keys=True).encode()).hexdigest()[:16]


def plan(project: dict, settings) -> list:
    """The file of each segment kept, as export_all would write or reuse it."""
    source = source_of(project)
    clips, taken = [], set()
    for index, segment in enumerate((s for s in project["segments"] if not s.get("skip")), 1):
        done = exported(project, segment, settings)
        if done:
            target = Path(project["exports"][export_key(segment, settings)])
        else:
            target = naming.unique(export.target_path(source, segment, settings, index), taken)
        taken.add(target)
        clips.append({"name": os.path.relpath(target, settings.output), "done": done,
                      "seconds": segment["end"] - segment["start"]})
    return clips


def export_all(tape_id: str, settings, progress=None, cancelled=None, version=None) -> list:
    """Export every segment not skipped; already exported ones are kept (resume)."""
    project = load(tape_id)
    if version and version != plan_version(project, settings):
        raise ValueError("the tape or the settings changed after the export was confirmed: export again")
    source = source_of(project)
    wanted = [s for s in project["segments"] if not s.get("skip")]
    done = []
    for index, segment in enumerate(wanted, 1):
        if cancelled and cancelled():
            break
        key = export_key(segment, settings)
        target = load(tape_id)["exports"].get(key)
        if not (target and Path(target).is_file()):
            target = str(export.export_segment(source, segment, settings, index))
            with lock:
                update(tape_id, exports={**load(tape_id)["exports"], key: target})
        done.append(target)
        if progress:
            progress(index / len(wanted))
    return done


def retag(tape_id: str, settings) -> int:
    """Apply the current date, title and place to exported clips: metadata and file name."""
    with lock:
        project = load(tape_id)
        source = source_of(project).resolve()
        count = 0
        wanted = [s for s in project["segments"] if not s.get("skip")]
        for index, segment in enumerate(wanted, 1):
            key = export_key(segment, settings)
            clip = Path(project["exports"].get(key) or "")
            if not clip.is_file() or clip.resolve() == source:
                continue
            export.retag(clip, segment)
            project["exports"][key] = str(export.rename(clip, source, segment, settings, index))
            save(project)
            count += 1
    return count
