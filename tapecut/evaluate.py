"""Compare detected segments with a private ground truth; only aggregates are printed."""


def compare(truth, found, tolerance: float = 15.0) -> dict:
    """Segments are dicts with start, end, date (ISO)."""
    total = sum(s["end"] - s["start"] for s in truth)
    agree = 0.0
    for t in truth:
        for f in found:
            if f["date"] == t["date"]:
                agree += max(0.0, min(t["end"], f["end"]) - max(t["start"], f["start"]))
    expected = [s["start"] for s in truth[1:]]
    got = [s["start"] for s in found[1:]]
    hits = sum(any(abs(e - g) <= tolerance for g in got) for e in expected)
    dates = {s["date"] for s in truth}
    return {
        "time_correct": agree / total if total else 0.0,
        "dates_found": len(dates & {s["date"] for s in found}) / len(dates) if dates else 0.0,
        "boundary_recall": hits / len(expected) if expected else 1.0,
        "false_boundaries": sum(all(abs(g - e) > tolerance for e in expected) for g in got),
    }
