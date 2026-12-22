import argparse
import json
from dataclasses import asdict
from pathlib import Path

from . import __version__, config, detect, encode, export, media, profiles


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="tapecut")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    cfg = sub.add_parser("config", help="show or change settings")
    cfg.add_argument("--source", action="append")
    for name in ("output", "name-template", "date-format", "hardware"):
        cfg.add_argument(f"--{name}")
    cfg.add_argument("--profile", choices=encode.PROFILES)
    cfg.add_argument("--deinterlace", choices=("auto", "always", "never"))
    cfg.add_argument("--proxy-height", type=int)
    sub.add_parser("scan", help="list source videos")
    sub.add_parser("encoders", help="show working hardware encoders")
    exp = sub.add_parser("export", help="export segments described in a JSON file")
    exp.add_argument("video", type=Path)
    exp.add_argument("segments", type=Path, help='[{"start":0,"end":10,"date":"1998-05-30","title":""}]')
    pro = sub.add_parser("propose", help="suggest the date-stamp box of a video")
    pro.add_argument("video", type=Path)
    cal = sub.add_parser("calibrate", help="create a camcorder profile from one known date")
    cal.add_argument("profile_name")
    cal.add_argument("video", type=Path)
    cal.add_argument("--time", type=float, required=True, help="seconds, where the date is visible")
    cal.add_argument("--box", required=True, help="x0,y0,x1,y1 on a 720x576 frame")
    cal.add_argument("--date", required=True, help="the date shown there, YYYY-MM-DD")
    det = sub.add_parser("detect", help="find the dated segments of a video")
    det.add_argument("profile_name")
    det.add_argument("video", type=Path)
    det.add_argument("-o", "--out", type=Path, help="segments file usable by export")
    det.add_argument("--fresh", action="store_true", help="ignore saved reads")
    args = parser.parse_args(argv)
    settings = config.load()

    if args.cmd == "config":
        changes = {k: v for k, v in vars(args).items() if k != "cmd" and v is not None}
        if "source" in changes:
            changes["sources"] = changes.pop("source")
        for key, value in changes.items():
            setattr(settings, key, value)
        if changes:
            config.save(settings)
        print(json.dumps(asdict(settings), indent=1))
    elif args.cmd == "scan":
        for path in media.scan(settings.sources):
            print(path)
    elif args.cmd == "encoders":
        for name, spec in encode.PROFILES.items():
            print(f"{name} ({spec['codec']}): {', '.join(encode.available(spec['codec'])) or 'CPU only'}")
    elif args.cmd == "propose":
        box = profiles.propose_box(args.video)
        print(",".join(str(int(v)) for v in box) if box else "no date found")
        return 0 if box else 1
    elif args.cmd == "calibrate":
        profile, report = profiles.calibrate(
            args.profile_name, args.video, args.time, args.box.split(","), args.date)
        print(json.dumps({**asdict(profile), **report}))
    elif args.cmd == "detect":
        result = detect.detect(args.video, profiles.load(args.profile_name), fresh=args.fresh)
        if args.out:
            config.write_json(args.out, result["segments"])
        print(json.dumps(result, indent=1))
    elif args.cmd == "export":
        for i, segment in enumerate(json.loads(args.segments.read_text(encoding="utf-8")), 1):
            print(export.export_segment(args.video, segment, settings, i))
    return 0
