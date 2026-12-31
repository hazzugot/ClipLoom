import argparse
import datetime as dt
import os
from pathlib import Path

from studio import channel
from studio import workshop as w
from studio.common import ROOT, STATE


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description="Cliploom gameplay editor")
    sub = parser.add_subparsers(dest="action", required=True)
    p = sub.add_parser("desk")
    p.add_argument("--no-browser", action="store_true")
    sub.add_parser("check")
    sub.add_parser("buffer")
    for cmd in ("batch", "sample"):
        sub.add_parser(cmd).add_argument("--voice", action="store_true")
    sub.add_parser("voice-setup")
    p = sub.add_parser("demo")
    p.add_argument("--voice", action="store_true")
    p = sub.add_parser("render")
    p.add_argument("project", type=Path)
    p.add_argument("filename")
    p = sub.add_parser("preview")
    p.add_argument("week", type=dt.date.fromisoformat)
    p.add_argument("names", nargs="+")
    p = sub.add_parser("track")
    for arg in ("cut", "video", "channel"):
        p.add_argument(arg)
    sub.add_parser("sync")
    sub.add_parser("weekly").add_argument("--week")
    p = sub.add_parser("schedule")
    for arg in ("week", "channel", "time", "client"):
        p.add_argument(arg)
    for arg in ("kids", "synthetic"):
        p.add_argument("--" + arg, required=True, choices=["yes", "no"])
    args = parser.parse_args()
    if args.action == "desk":
        from studio.desk import serve

        serve(not args.no_browser)
    elif args.action == "buffer":
        from studio.buffer import wizard

        wizard()
    elif args.action == "batch":
        from studio.autocut import batch

        batch(args.voice)
    elif args.action == "sample":
        from studio.showcase import demo

        demo(args.voice)
    elif args.action == "check":
        import subprocess

        subprocess.run([w.engine.FF, "-version"], check=True, stdout=subprocess.DEVNULL)
        for p in (ROOT / "examples").glob("*.json"):
            w.project(w.read(p))
        w.weekly.banner("play", dt.date.today(), "Gameplay highlights", 0, 2)
        print("FFmpeg, templates and fonts OK. Data folder", STATE)
    elif args.action == "voice-setup":
        from studio.voice_setup import install

        install()
    elif args.action == "demo":
        w.demo(args.voice)
    elif args.action == "render":
        w.render(w.read(args.project), args.filename)
    elif args.action == "preview":
        w.edition("play", args.week, args.names, preview=True)
    elif args.action == "track":
        channel.track(args.cut, args.video, args.channel)
    elif args.action == "sync":
        channel.sync()
    elif args.action == "weekly":
        channel.sync(True, args.week)
    elif args.action == "schedule":
        channel.schedule(args)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as e:
        raise SystemExit(str(e)) from None
