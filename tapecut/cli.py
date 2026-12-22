import argparse
import json
from dataclasses import asdict
from pathlib import Path

from . import __version__, config, encode, export, media, server


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="tapecut")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    cfg = sub.add_parser("config", help="show or change settings")
    cfg.add_argument("--source", action="append")
    for name in ("output", "name-template", "date-format", "hardware", "language"):
        cfg.add_argument(f"--{name}")
    cfg.add_argument("--profile", choices=encode.PROFILES)
    cfg.add_argument("--deinterlace", choices=("auto", "always", "never"))
    cfg.add_argument("--proxy-height", type=int)
    sub.add_parser("scan", help="list source videos")
    sub.add_parser("encoders", help="show working hardware encoders")
    exp = sub.add_parser("export", help="export segments described in a JSON file")
    exp.add_argument("video", type=Path)
    exp.add_argument("segments", type=Path, help='[{"start":0,"end":10,"date":"1998-05-30","title":""}]')
    srv = sub.add_parser("serve", help="start the web interface")
    srv.add_argument("--host", default="127.0.0.1")
    srv.add_argument("--port", type=int, default=0, help="0 picks a free port")
    srv.add_argument("--no-browser", action="store_true")
    sub.add_parser("selftest", help="check the installation on a generated tape")
    args = parser.parse_args(argv)
    if args.cmd == "selftest":
        from . import selftest
        return selftest.run()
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
    elif args.cmd == "serve":
        server.serve(args.host, args.port, not args.no_browser)
    elif args.cmd == "export":
        for i, segment in enumerate(json.loads(args.segments.read_text(encoding="utf-8")), 1):
            print(export.export_segment(args.video, segment, settings, i))
    return 0
