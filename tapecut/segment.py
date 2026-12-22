"""Turn independent stamp reads into dated segments. Pure functions, no video access."""

MIN_READS = 2  # a date seen once is taken for a misread
ABSORB_READS = 3  # a run this short between two runs of one date belongs to it
HEAD_MIN = 60.0  # an unstamped head or tail this long becomes its own segment


def runs(reads):
    """reads: [(time, iso date or None)] sorted by time."""
    found = []
    for time, date in reads:
        if not date:
            continue
        if found and found[-1]["date"] == date:
            found[-1].update(last=time, count=found[-1]["count"] + 1)
        else:
            found.append({"date": date, "first": time, "last": time, "count": 1})
    found = _merge([r for r in found if r["count"] >= MIN_READS])
    i = 1
    while i < len(found) - 1:
        if found[i - 1]["date"] == found[i + 1]["date"] and found[i]["count"] <= ABSORB_READS:
            del found[i]
            found = _merge(found)
            i = 1
        else:
            i += 1
    return found


def _merge(items):
    merged = []
    for run in items:
        if merged and merged[-1]["date"] == run["date"]:
            merged[-1].update(last=run["last"], count=merged[-1]["count"] + run["count"])
        else:
            merged.append(dict(run))
    return merged


def boundary(low: float, high: float, cuts) -> float:
    """Strongest scene cut between two reads, else the middle."""
    inside = [(score, time) for time, score in cuts if low <= time <= high]
    return max(inside)[1] if inside else (low + high) / 2


def segments(reads, cuts, duration: float, window: float = 2.0):
    """Segments covering the whole video, directly usable by `tapecut export`."""
    found = runs(reads)

    def make(start, end, date, count, flags):
        return {"start": round(start, 2), "end": round(end, 2), "date": date, "title": "",
                "reads": count, "flags": flags}

    if not found:
        return [make(0.0, duration, "", 0, ["no_date"])] if duration > 0 else []
    result, start = [], 0.0
    if found[0]["first"] >= HEAD_MIN:
        start = boundary(found[0]["first"] - 30, found[0]["first"] + window, cuts)
        result.append(make(0.0, start, "", 0, ["no_date"]))
    previous = ""
    for i, run in enumerate(found):
        tail = 0.0
        if i + 1 < len(found):
            end = boundary(run["last"] + window, max(run["last"] + window, found[i + 1]["first"] + window), cuts)
        elif duration - run["last"] - window >= HEAD_MIN:
            end = tail = boundary(run["last"] + window, run["last"] + window + 30, cuts)
        else:
            end = duration
        flags = []
        if run["date"].endswith("-01-01"):
            flags.append("maybe_unset_clock")
        if run["date"] < previous:
            flags.append("out_of_order")
        if run["count"] <= ABSORB_READS:
            flags.append("few_reads")
        result.append(make(start, end, run["date"], run["count"], flags))
        previous, start = run["date"], end
        if tail:
            result.append(make(tail, duration, "", 0, ["no_date"]))
    return result
