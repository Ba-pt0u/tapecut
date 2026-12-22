import json
import os
import tempfile
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

SCHEMA = 1


def data_dir() -> Path:
    if env := os.environ.get("TAPECUT_DATA"):
        return Path(env)
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home()))
    elif os.uname().sysname == "Darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    return base / "tapecut"


@dataclass
class Settings:
    sources: list = field(default_factory=list)
    output: str = ""
    name_template: str = "{date} - {title}"
    date_format: str = "%Y-%m-%d"
    profile: str = "compact"
    hardware: str = "auto"
    deinterlace: str = "auto"
    proxy_height: int = 480
    geocoding: bool = False  # sends the typed place to a third party
    language: str = ""


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def read_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def load(path: Path | None = None) -> Settings:
    path = path or data_dir() / "settings.json"
    raw = read_json(path, {})
    known = {f.name for f in fields(Settings)}
    return Settings(**{k: v for k, v in raw.items() if k in known})


def save(settings: Settings, path: Path | None = None) -> None:
    write_json(path or data_dir() / "settings.json", {"schema": SCHEMA, **asdict(settings)})
