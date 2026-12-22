"""Turn per-second date reads into dated segments. Pure functions, no I/O."""

from collections import Counter

REPEAT_GAP = 3.0       # a read counts only when an identical one is this close
RARE_YEAR = 0.02       # years below this share of the dominant one are misreads
BUCKET = 10.0
MIN_RUN_READS = 3
ABSORB = 150.0         # short run surrounded by the same date on both sides
UNDATED_HEAD = 60.0    # longer than this, the unstamped head is its own segment
SNAP = 15.0            # distance to a scene cut


def confirmed(reads):
    """Keep dated reads that repeat and whose year is plausible."""
    dated = sorted((t, d) for t, d in reads if d)
    last, keep = {}, set()
    for i, (t, date) in enumerate(dated):
        if date in last and t - dated[last[date]][0] <= REPEAT_GAP:
            keep.update((i, last[date]))
        last[date] = i
    kept = [dated[i] for i in sorted(keep)]
    years = Counter(d[:4] for _, d in kept)
    if not years:
        return []
    floor = max(years.values()) * RARE_YEAR
    return [(t, d) for t, d in kept if years[d[:4]] >= floor]


def runs(reads):
    """[{date, first, last, count}] in time order, from the majority of 10 s buckets."""
    buckets = {}
    for t, date in reads:
        buckets.setdefault(int(t // BUCKET), []).append((t, date))
    out = []
    for key in sorted(buckets):
        date = Counter(d for _, d in buckets[key]).most_common(1)[0][0]
        times = [t for t, d in buckets[key] if d == date]
        _extend(out, {"date": date, "first": min(times), "last": max(times), "count": len(times)})
    merged = []
    for run in out:
        if run["count"] >= MIN_RUN_READS:
            _extend(merged, run)
    while True:
        for i in range(1, len(merged) - 1):
            before, run, after = merged[i - 1:i + 2]
            if before["date"] == after["date"] and run["last"] - run["first"] <= ABSORB:
                before["last"], before["count"] = after["last"], before["count"] + after["count"]
                del merged[i:i + 2]
                break
        else:
            return merged


def _extend(out, run):
    if out and out[-1]["date"] == run["date"]:
        out[-1]["last"] = run["last"]
        out[-1]["count"] += run["count"]
    else:
        out.append(run)


def flags(date: str):
    if not date:
        return ["undated"]
    return ["unset-clock"] if date.endswith("-01-01") else []


def build(reads, duration: float, cuts=None):
    """Segments covering the whole tape. `cuts(start, length)` returns scene-cut times."""
    found = runs(confirmed(reads))
    if not found:
        return [_segment(0.0, duration, "")]
    bounds = [0.0]
    dates = []
    if found[0]["first"] > UNDATED_HEAD:
        dates.append("")
        bounds.append(_snap(found[0]["first"], cuts))
    dates.append(found[0]["date"])
    for before, after in zip(found, found[1:]):
        bounds.append(_snap((before["last"] + after["first"]) / 2, cuts))
        dates.append(after["date"])
    bounds.append(duration)
    return [_segment(a, b, d) for a, b, d in zip(bounds, bounds[1:], dates) if b > a]


def _snap(time, cuts):
    near = [c for c in cuts(time - SNAP, 2 * SNAP) if abs(c - time) <= SNAP] if cuts else []
    return min(near, key=lambda c: abs(c - time)) if near else time


def _segment(start, end, date):
    return {"start": round(start, 2), "end": round(end, 2), "date": date,
            "title": "", "place": "", "flags": flags(date)}
