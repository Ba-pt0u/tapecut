# Interfaces for the API and UI

Build on these; `tapecut/stamp.py` and `tapecut/segment.py` were tuned on real footage, so
change their thresholds or rules only if the maintainer can re-measure.

## Python
```python
profiles.propose_box(video, progress=None)            # -> [x0, y0, x1, y1] or None
profiles.calibrate(name, video, time, box, date)      # -> (Profile, {"matches", "tries", "order_ambiguous"})
profiles.load(name); profiles.save(profile)
detect.detect(video, profile, progress=None, fresh=False)
export.export_segment(video, segment, settings, index)
```

`progress(fraction, stage)` receives 0..1 per stage (`sampling`, `searching`, `decoding`,
`reading`). Raising an exception from it cancels the work and stops ffmpeg.

Run one detection or export at a time: both already use every core.

## Profile (`<data>/profiles/<name>.json`)
```json
{"version": 1, "name": "cam1", "box": [330, 455, 710, 520], "order": "dmy", "scale": 2.0}
```
`box` is on a 720x576 reference frame (the picture is stretched to it, whatever its size),
so the UI must map its own coordinates to that frame. When `order_ambiguous` is true, ask
the user whether the camcorder writes day/month or month/day.

## Detection result
```json
{"segments": [{"start": 0.0, "end": 1678.4, "date": "2000-07-09", "title": "",
               "reads": 15, "flags": []}],
 "read_rate": 0.45, "warnings": []}
```
`date` is `""` when no stamp was found. Segments cover the whole video and go straight to
`export_segment`, which ignores `reads` and `flags`.

| Flag / warning | Meaning, suggested UI |
|---|---|
| `no_date` | unstamped part: let the user type a date |
| `maybe_unset_clock` | 1 January: probably the camcorder default |
| `out_of_order` | earlier than the previous segment: ask to check |
| `few_reads` | weak evidence |
| `few_dates_check_profile` | the profile is probably wrong for this tape |

## Saved reads (`<data>/reads/<video fingerprint>.json`)
Raw OCR results and scene cuts. Segmentation is recomputed from them in milliseconds; they
are dropped when the profile box, order or scale changes. They derive from private footage:
never commit them.
