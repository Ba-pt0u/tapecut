"""Turn per-second date reads into dated segments. Pure functions, no I/O."""

from collections import Counter

REPEAT_GAP = 3.0       # a read counts only when an identical one is this close
RARE_YEAR = 0.02       # years below this share of the dominant one are misreads
BUCKET = 10.0
MIN_RUN_READS = 3
ABSORB = 150.0         # short runs surrounded by the same date on both sides
UNDATED_GAP = 180.0    # no date read for this long: the stamp was off
UNDATED_HEAD = 60.0    # longer than this, the unstamped head is its own segment
SNAP = 15.0            # distance to a scene cut
SLACK = 2.0            # a read is the centre of a 2 s window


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
        for i, j in ((a, b) for a in range(len(merged)) for b in range(len(merged) - 1, a + 1, -1)):
            before, after = merged[i], merged[j]
            if before["date"] == after["date"] and after["first"] - before["last"] <= ABSORB:
                before["last"] = after["last"]
                before["count"] += after["count"]
                del merged[i + 1:j + 1]
                break
        else:
            return merged


def chunks(reads):
    """Dated reads split wherever nothing was read for UNDATED_GAP."""
    out = []
    for t, date in reads:
        if not out or t - out[-1][-1][0] > UNDATED_GAP:
            out.append([])
        out[-1].append((t, date))
    return out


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
    groups = [g for chunk in chunks(confirmed(reads)) if (g := runs(chunk))]
    if not groups:
        return [_segment(0.0, duration, "")]
    bounds, dates = [0.0], []
    if groups[0][0]["first"] > UNDATED_HEAD:
        dates.append("")
        bounds.append(_snap(groups[0][0]["first"], cuts, high=groups[0][0]["first"]))
    previous = None
    for found in groups:
        if previous:  # an unstamped stretch separates the two groups
            bounds.append(_snap(previous["last"], cuts, low=previous["last"]))
            dates.append("")
            bounds.append(_snap(found[0]["first"], cuts, high=found[0]["first"]))
        dates.append(found[0]["date"])
        for before, after in zip(found, found[1:]):
            bounds.append(_snap((before["last"] + after["first"]) / 2, cuts,
                                before["last"], after["first"]))
            dates.append(after["date"])
        previous = found[-1]
    if duration - previous["last"] > UNDATED_GAP:
        bounds.append(_snap(previous["last"], cuts, low=previous["last"]))
        dates.append("")
    bounds.append(duration)
    return [_segment(a, b, d) for a, b, d in zip(bounds, bounds[1:], dates) if b > a]


def _snap(time, cuts, low=0.0, high=float("inf")):
    """The nearest scene cut that does not cross the reads [low, high] around the boundary."""
    near = [c for c in cuts(time - SNAP, 2 * SNAP)
            if abs(c - time) <= SNAP and low - SLACK <= c <= high + SLACK] if cuts else []
    return min(near, key=lambda c: abs(c - time)) if near else time


def _segment(start, end, date):
    return {"start": round(start, 2), "end": round(end, 2), "date": date,
            "title": "", "place": "", "flags": flags(date)}
