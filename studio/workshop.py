"""Immutable cuts, local previews and calendar weeks."""

import datetime as dt
import json
import os
import tempfile
from pathlib import Path

from studio import engine, weekly
from studio.common import OUT, STATE, digest, key
from studio.weekly import require

EDITIONS = STATE / "editions"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data, *, replace=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", dir=path.parent, delete=False, encoding="utf-8"
    ) as handle:
        temp = Path(handle.name)
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    try:
        if replace:
            os.replace(temp, path)
        else:
            os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def cut(name, *, out=None):
    path = (out or OUT) / key(name)
    receipt = read(path / "receipt.json")
    for file in ["film.mp4", "spec.json", "captions.srt"]:
        require(
            digest(path / file) == receipt["hashes"][file],
            "A cut changed. Make a new revision.",
        )
    s = read(path / "spec.json")
    require(name == f"{s['id']}-r{s['revision']}", "Cut ID mismatch")
    return {
        "film": name,
        "brand": s["brand"],
        "title": s["title"],
        "hash": receipt["hashes"]["film.mp4"],
    }


def edition(brand, start, names, *, preview=False):
    require(start.weekday() == 0, "Choose a Monday")
    require(2 <= len(names) <= 31, "Select 2–31 Shorts")
    rows = [cut(n) for n in names]
    require(all(r["brand"] == brand for r in rows), "Keep each brand separate")
    require(len({r["hash"] for r in rows}) == len(rows), "Repeated film")
    require(
        len({n.rsplit("-r", 1)[0] for n in names}) == len(names),
        "Use one revision per story",
    )
    require(
        all(
            len(read(OUT / r["film"] / "spec.json").get("scenes", [])) == 6
            for r in rows
        ),
        "Choose full 24-second videos for a weekly edition",
    )
    dest = EDITIONS / key(
        ("preview-" if preview else "week-") + brand + "-" + str(start)
    )
    dest.mkdir(parents=True, exist_ok=False)
    weekly.encode(brand, start, rows, dest)
    print(dest / "weekly.mp4")
    return dest


INBOX = STATE / "inbox"


def recording(filename):
    path = INBOX / filename
    require(
        path.parent == INBOX
        and path.name == filename
        and path.suffix.lower() == ".mp4"
        and not path.is_symlink()
        and path.is_file(),
        "Choose a recording from the inbox",
    )
    return path


def project(p):
    from studio.editorial import PLATFORMS

    name = key(p["id"])
    require(len(name) <= 34, "Use a shorter project ID")
    revision = p["revision"]
    require(type(revision) is int and 1 <= revision <= 9999, "Check revision")
    require(
        type(p["voice"]) is bool and type(p["width"]) is int, "Check export options"
    )
    require(1 <= p["episode"] <= 999 and type(p["episode"]) is int, "Check episode")
    title = p["title"].strip()
    require(0 < len(title) <= 95, "Enter a title up to 95 characters")
    description = p["description"].strip()
    social = {
        k: {"title": title, "caption": description, "hashtags": p["tags"]}
        for k in PLATFORMS
    }
    scenes = []
    for i, clip in enumerate(p["clips"]):
        line = " ".join(clip["text"].split())
        heading = " ".join(clip["heading"].split())
        require(
            heading and line and clip["mode"] in ("fit", "crop"),
            "Add heading, caption and framing",
        )
        pages = engine.caption_pages(line)
        require(len(pages) == 1, f"Shorten caption {i + 1} to two lines")
        engine.fit(heading, "spacegrotesk", 112, 660, 825, 65)
        scenes.append(
            {
                "view": "asset",
                "asset": "recording",
                "seconds": 4,
                "headline": heading,
                "text": "\n".join(pages[0][1]),
                "offset": float(clip["start"]),
                "mode": clip["mode"],
                "focus": float(clip.get("focus", 0.5)),
                "sound": "chime" if i in (0, 5) else "tick",
            }
        )
    spec = {
        "id": name,
        "brand": "play",
        "episode": f"{p['episode']:02d}",
        "title": title,
        "caption": description,
        "revision": revision,
        "width": p["width"],
        "fps": 24,
        "seed": 42,
        "transition": "cut",
        "highlight": True,
        "social_copy": social,
        "sources": [],
        "factcheck": "Check rights, usernames, chat, tip accuracy, audience and disclosure.",
        "scenes": scenes,
    }
    if p["voice"]:
        spec["voice"] = "bm_george"
    engine.valid(spec)
    return spec


def render(p, filename):
    spec = project(p)
    spec["sample"] = filename in (
        "cliploom-mailbox-sample.mp4",
        "v2cc227e9d426fd1e45f3f36f3faf55c6.mp4",  # Imported release demo
        "cliploom-test-pattern.mp4",
    ) or p["id"].startswith("demo-")
    src = recording(filename)
    if p["voice"]:
        from studio.george import HOME

        require(
            (HOME / "timed.onnx").is_file(),
            "Run python -m studio voice-setup first",
        )
    p = dict(p, source=filename)
    name = key(f"{spec['id']}-r{spec['revision']}")
    folder = OUT / name
    require(not folder.exists(), "Cut already exists. Increase the revision number.")
    print("Rendering", name, flush=True)
    result = engine.render(spec, folder, {"recording": src})
    save(folder / "project.json", p)
    copy = (
        spec["title"]
        + "\n\n"
        + spec["caption"]
        + "\n\n"
        + " ".join("#" + t for t in p["tags"])
    )
    (folder / "copy.txt").write_text(copy, encoding="utf-8")
    print(folder / "film.mp4", result["qa"]["frames"], "frames", flush=True)
    return name


def demo(voice=False):
    import subprocess

    from studio.common import ROOT

    INBOX.mkdir(parents=True, exist_ok=True)
    sample = INBOX / "cliploom-test-pattern.mp4"
    require(not sample.exists(), "Use a fresh data directory for demo")
    subprocess.run(
        [
            engine.FF,
            "-nostdin",
            "-v",
            "error",
            "-n",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=960x540:rate=24:duration=25",
            "-threads",
            "2",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            str(sample),
        ],
        check=True,
    )
    names = []
    for k in ("obby", "tip"):
        p = read(ROOT / f"examples/{k}.json")
        p.update(id="demo-" + k, width=540, voice=voice)
        names.append(render(p, sample.name))
        print(cut(names[-1]))
    return edition("play", weekly.window(str(dt.date.today()))[0], names, preview=True)
