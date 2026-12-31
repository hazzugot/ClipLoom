"""Workspace storage and render dispatch. Each render uses its own process and data folder."""

import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import av

from studio import social
from studio.common import ROOT, STATE, font
from studio.creator import STORIES
from studio.weekly import window
from studio.workshop import read, require, save

PALETTE = ["#b9f56a", "#78e5ff", "#ffc36a", "#c9adff", "#ff9ba6"]
STYLES = [*STORIES, "mailbox", "mailroute", "mailbuild", "obby", "tip", "challenge"]


def files_at(root, sub, filename):
    return sorted(
        (root / sub).glob("*/" + filename),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )


def profile(values):
    name = " ".join(values["name"].split())
    require(
        0 < len(name) <= 24 and font("spacegrotesk", 22).getlength(name) < 530,
        "Choose a channel name up to 24 characters.",
    )
    require(
        values["accent"] in PALETTE and values["style"] in STYLES,
        "Pick a colour and a format",
    )
    return {k: values[k] for k in ("accent", "style")} | {"name": name}


def create(values):
    ident = "c" + secrets.token_hex(8)
    root = STATE / "channels" / ident
    save(root / "profile.json", profile(values))
    return ident


def spaces():
    result = []
    for f in files_at(STATE, "channels", "profile.json"):
        if not f.parent.is_symlink():
            result.append({**read(f), "id": f.parent.name})
    if (
        (STATE / "profile.json").exists()
        or any((STATE / "outputs").glob("*/project.json"))
        or any((STATE / "inbox").glob("*.mp4"))
    ):
        previous = STATE / "profile.json"
        result.append(
            {
                **(
                    read(previous)
                    if previous.exists()
                    else {
                        "name": "Previous projects",
                        "style": "highlights",
                        "accent": PALETTE[0],
                    }
                ),
                "id": "legacy",
            }
        )
    return result


def folder(ident):
    require(
        ident == "legacy" or re.fullmatch("c[a-f0-9]{16}", ident), "Unknown channel"
    )
    root = STATE if ident == "legacy" else STATE / "channels" / ident
    require(
        not root.is_symlink() and any(x["id"] == ident for x in spaces()),
        "Channel not found",
    )
    return root


def inbox_file(root, name):
    inbox = root / "inbox"
    path = inbox / name
    require(
        path.name == name
        and path.parent == inbox
        and path.suffix.lower() == ".mp4"
        and path.is_file()
        and not path.is_symlink(),
        "Select an MP4 in this channel",
    )
    return path


def ingest(root, stream, size, label):
    require(0 < size <= 4 * 1024**3, "Choose an MP4 up to 4 GiB.")
    require(label.lower().endswith(".mp4"), "Choose an MP4 file.")
    inbox = root / "inbox"
    inbox.mkdir(exist_ok=True)
    require(
        shutil.disk_usage(inbox).free > size + 300 * 1024**2,
        "Free more disk space before importing.",
    )
    h = hashlib.sha256()
    with tempfile.NamedTemporaryFile(dir=inbox, delete=False) as handle:
        temp = Path(handle.name)
    try:
        with temp.open("wb") as out:
            while size:
                data = stream.read(min(size, 1024 * 1024))
                require(data, "Incomplete recording. Try again.")
                h.update(data)
                out.write(data)
                size -= len(data)
        try:
            with av.open(str(temp), format="mov") as media:
                video = media.streams.video[0]
                seconds = float((video.duration or 0) * video.time_base)
        except (IndexError, ValueError, OSError, TypeError):
            raise ValueError("This file could not be read. Try H.264 MP4.") from None
        require(4 <= seconds <= 7200, "Choose an MP4 from 4 seconds to 2 hours.")
        ident = "v" + h.hexdigest()[:32]
        dest = inbox / (ident + ".mp4")
        if not dest.exists():
            temp.replace(dest)
        save(
            root / "imports" / (ident + ".json"),
            {"name": label[:160], "duration": round(seconds, 2)},
            replace=True,
        )
        return {"file": dest.name, "duration": seconds}
    finally:
        temp.unlink(missing_ok=True)


def snapshot(ident, root, session):
    videos = []
    for p in files_at(root, "outputs", "project.json"):
        project = read(p)
        s = read(p.parent / "spec.json")
        videos.append(
            {
                "name": p.parent.name,
                "p": project,
                "sample": bool(s.get("sample") or p.parent.name.startswith("demo-")),
                "created": p.stat().st_mtime,
                "poster": (p.parent / "cover.jpg").is_file(),
            }
        )
    library = []
    for p in sorted(
        (root / "inbox").glob("*"), key=lambda p: p.stat().st_mtime, reverse=True
    ):
        if not p.is_file() or p.is_symlink() or p.suffix.lower() != ".mp4":
            continue
        info = root / "imports" / (p.stem + ".json")
        library.append(
            {"file": p.name, **(read(info) if info.exists() else {"name": p.name})}
        )
    views = []
    for p in sorted((root / "views").glob("*.json"))[-30:]:
        counts = read(p).values()
        views.append(
            [
                p.stem,
                sum(int(x) for x in counts) if counts and None not in counts else None,
                len(counts),
            ]
        )
    return {
        "profile": next(s for s in spaces() if s["id"] == ident),
        "videos": videos,
        "files": library,
        "views": views,
        "editions": [
            {**read(p), "name": p.parent.name}
            for p in files_at(root, "editions", "details.json")
        ],
        "monday": str(window(str(dt.datetime.now(dt.UTC).date()))[0]),
        "voice": (STATE / "voice/timed.onnx").is_file(),
        "connection": session.state(),
        "history": social.history(root),
        "job": status(ident),
    }


JOBS = {}
WORKER = threading.Lock()


def status(ident):
    return JOBS.get(ident, {"running": False})


def launch(ident, root, body):
    if body["action"] == "batch":
        files = body["files"]
        require(
            1 <= len(files) <= 10 and len(set(files)) == len(files),
            "Select 1–10 different recordings.",
        )
        for f in files:
            inbox_file(root, f)
        require(body["style"] in STYLES, "Select a format.")
    require(
        WORKER.acquire(False), "An export is already running. Wait for it to finish."
    )
    info = {
        "running": True,
        "stage": "Starting…",
        "action": body["action"],
        "id": secrets.token_hex(6),
    }
    JOBS[ident] = info

    def work():
        try:
            env = {
                **os.environ,
                "PYTHONUTF8": "1",
                "CLIPLOOM_STATE": str(root),
                "CLIPLOOM_VOICE_DIR": str(STATE / "voice"),
            }
            env.pop("CLIPLOOM_YOUTUBE_KEY", None)
            voice = body["action"] == "voice"
            cmd = [sys.executable, "-B", "-u", "-m"] + (
                ["studio", "voice-setup"] if voice else ["studio.creator"]
            )
            if voice:
                info["stage"] = "Installing offline narration…"
            with subprocess.Popen(
                cmd,
                cwd=ROOT,
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            ) as proc:
                with proc.stdin:
                    proc.stdin.write(json.dumps(body).encode())
                for line in proc.stdout:
                    text = line.decode("utf-8", errors="replace").strip()
                    if text.startswith("RESULT "):
                        info["result"] = text[7:]
                    elif text.startswith("ERROR "):
                        info["error"] = text[6:]
                    elif text.startswith(
                        ("Analysing", "Rendering selected", "Preparing ")
                    ):
                        info["stage"] = text
                if proc.wait() or (not voice and not info.get("result")):
                    info.setdefault(
                        "error",
                        "Could not complete this step. Check disk space, your connection for voice setup, and the source recording.",
                    )
        except (ValueError, OSError):
            info["error"] = "The worker stopped. Try again with a local MP4."
        finally:
            info["running"] = False
            WORKER.release()

    threading.Thread(target=work).start()
    return info
