# Interface redesign

The mock-ups agreed before implementation; `docs/screenshots/` shows the result.

## Journey
1. **First start** — two folders, then the tapes.
2. **Tapes** — each tape shows its days as a film strip, and one next action.
3. **Calibration** — a focused screen; validating starts the detection.
4. **Editor** — dark viewing room: picture, days at the side, film strip below,
   one main button (export).
5. **Export** — names of the clips to be written, confirmed once.

## Choices
| What | Choice | Why |
|---|---|---|
| Logo | film strip split in two | says video, not music (chosen by the maintainer) |
| Signature | dates set like a camcorder stamp, amber | it is what tapecut reads |
| Ink / blue / amber / red | `#16203A` `#2440D8` `#FFB000` `#E5484D` | text / action / dates / playhead |
| Fonts | Figtree and VT323, served by the application (OFL) | no network access needed |

## Differences in the application
Batch selection stays in the tape list; the editor is always dark, other pages follow the system.
