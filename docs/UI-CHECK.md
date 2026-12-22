# UI check on real footage

Docker image, headless Chrome, one 8 min extract of a 720x576 (16:15 pixels) MPEG-4/MP3
capture, an old Intel iGPU (H.264 only) and CPU. Run on the image of
`data/reader-bench`, before the OCR package was pinned.

## Works
| Step | Result |
|---|---|
| Settings, scan, open a tape | OK |
| Playback of a non-browser format (live conversion), seek from the timeline | OK |
| Calibration by drawing the box | read on 11 of 11 frames, 18 s |
| Detection | 127 s |
| Title edit, export (2 clips) | 153 s, VAAPI H.264, pixel aspect kept, title and date written |
| Proxy creation, proxy playback and seek | OK |
| Apply edits to exports | OK |
| `tapecut encoders` | VAAPI for H.264; HEVC and AV1 on the CPU, as expected on this GPU |

One 404 appeared in the browser console; its URL was not recorded (probably the favicon:
`index.html` declares none).

## To fix
The first two points were fixed afterwards; the third is in the roadmap.

- A disabled `button.primary` (Detect, Export) looks the same as an enabled one
  (`web/style.css` has no `:disabled` rule for it).
- The calibration preview is shown at 720x576 without the pixel aspect ratio, so 4:3
  pictures look slightly narrow and 16:9 ones are squashed (`web/calibrate.js`). The box is
  stored as fractions of the frame, so detection is not affected.
- Calibration and OCR read frames that are not deinterlaced (`frames.py`), while export and
  proxy use `bwdif`. Effect on reading an interlaced capture: not measured.

## Interlaced export (synthetic clip)
None of the sampled captures is flagged as interlaced, so a 576i MPEG-2 clip with scrolling
colour bars was exported instead, on CPU and VAAPI: detected as interlaced, output flagged
progressive, sharp combing gone. Faint stripes remain on moving colour edges with both
encoders; cause not investigated.

## Not covered
Playback, calibration and detection on an interlaced capture, playback of the metadata in
third-party players, the desktop window.

## Note
By design (`UNDATED_GAP`), an unstamped stretch of 3 min or less at the end of a video stays
merged with the previous date.
