import datetime as dt
import re
from pathlib import Path

FIELDS = ("date", "title", "source", "index", "year", "month", "day")
_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)(\..*)?$", re.I)


def parse_date(text: str):
    """Return (date, precision) for YYYY, YYYY-MM or YYYY-MM-DD; (None, None) if empty."""
    if not text:
        return None, None
    m = re.fullmatch(r"(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?", text)
    if not m:
        raise ValueError(f"invalid date: {text!r}")
    y, mo, d = m.groups()
    precision = "day" if d else "month" if mo else "year"
    return dt.date(int(y), int(mo or 1), int(d or 1)), precision


def clean_component(text: str, limit: int = 150) -> str:
    text = _BAD.sub("_", text)
    text = re.sub(r"\s+", " ", text).strip(" .-_")
    text = text.encode("utf-8")[:limit].decode("utf-8", "ignore").rstrip(" .")
    return "_" + text if _RESERVED.match(text) else text


def render(template: str, date_format: str, *, date="", title="", source="", index=1) -> Path:
    """Relative path without extension; '/' in the template creates subfolders."""
    day, precision = parse_date(date)
    shown = ""
    if day:
        shown = {"year": f"{day.year}", "month": f"{day.year}-{day.month:02d}"}.get(
            precision
        ) or day.strftime(date_format)
    values = {
        "date": shown,
        "title": title,
        "source": source,
        "index": f"{index:02d}",
        "year": str(day.year) if day else "",
        "month": f"{day.month:02d}" if precision in ("month", "day") else "",
        "day": f"{day.day:02d}" if precision == "day" else "",
    }
    parts = []
    for piece in template.split("/"):
        # values are cleaned first so that a title can never add a path level
        filled = re.sub(
            r"\{(\w+)\}",
            lambda m: _BAD.sub("_", values[m[1]]) if m[1] in values else m[0],
            piece,
        )
        if cleaned := clean_component(filled):
            parts.append(cleaned)
    if not parts:
        parts = [clean_component(f"{source} {index:02d}") or "clip"]
    return Path(*parts)


def unique(path: Path, taken=()) -> Path:
    """The path, numbered if a file or a name in `taken` already uses it."""
    candidate, n = path, 2
    while candidate.exists() or candidate in taken:
        candidate = path.with_name(f"{path.stem} ({n}){path.suffix}")
        n += 1
    return candidate
