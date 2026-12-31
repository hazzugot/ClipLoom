"""Each render runs in a child process rooted at the chosen channel."""

import datetime as dt
import json
import secrets
import sys

from studio import autocut, showcase
from studio.common import OUT, ROOT, STATE, key
from studio.workshop import edition, read, render, require

STORIES = {
    "gameplay": (
        "How would you play this?",
        "What would you do differently?",
        ["Gameplay", "Gaming"],
        [
            ("Your move", "How would you play this?"),
            ("The setup", "Look at the route ahead."),
            ("Think fast", "Where would you go next?"),
            ("My move", "Here is how I played it."),
            ("Watch closely", "Would you try the same move?"),
            ("Your turn", "What should I try next?"),
        ],
    ),
    "build": (
        "Behind the scenes",
        "Which detail should I work on next?",
        ["BehindTheScenes", "WorkInProgress"],
        [
            ("In progress", "Here is what I’m working on."),
            ("The idea", "It started with a simple idea."),
            ("A closer look", "Take a closer look at this part."),
            ("The details", "What would you change here?"),
            ("So far", "This is how it looks so far."),
            ("What’s next?", "Which detail should I work on next?"),
        ],
    ),
    "highlights": (
        "In a few moments",
        "Which moment would you replay?",
        ["Highlights"],
        [
            ("Take a look", "Here’s a moment I wanted to share."),
            ("First up", "What catches your eye first?"),
            ("Zoom in", "Watch the details here."),
            ("A new angle", "What do you notice this time?"),
            ("One more", "Here’s one more moment."),
            ("Your pick", "Which part would you replay?"),
        ],
    ),
}


def generate(filename, style, voice, topic="", width=1080):
    profile = (
        read(STATE / "profile.json")
        if (STATE / "profile.json").exists()
        else {"name": "Highlights"}
    )
    starts = autocut.analyse(filename, short=True)
    n = len(starts)
    if style in STORIES:
        title, caption, tags, lines = STORIES[style]
        base = read(ROOT / "examples/tip.json")
        base.update(
            title=f"{topic or profile['name']} · {title}",
            description=caption,
            tags=tags,
        )
        for c, (head, words) in zip(base["clips"], lines, strict=True):
            c.update(heading=head, text=words)
    else:
        require(
            style in (*autocut.CAMPAIGN, "obby", "challenge", "tip"),
            "Choose a story style.",
        )
        base = read(ROOT / f"examples/{style}.json")
        if topic:
            base["title"] = f"{topic} · {base['title']}"[:95]
    if topic:
        base["description"] = topic + "\n\n" + base["description"]
    if n < 6:
        base["clips"] = [base["clips"][round(i * 5 / max(n - 1, 1))] for i in range(n)]
    for start, clip in zip(starts, base["clips"], strict=True):
        clip["start"] = start
    return dict(
        base,
        id="cut-" + secrets.token_hex(6),
        width=width,
        voice=voice,
        source=filename,
        episode=len(list(OUT.glob("*/project.json"))) % 999 + 1,
    )


def process(req):
    action = req["action"]
    if action == "weekly":
        return edition(
            "play", dt.date.fromisoformat(req["week"]), req["names"], preview=True
        ).name
    if action == "sample":
        if (OUT / "demo-mailbox-r1/project.json").exists():
            return "demo-mailbox-r1"
        return showcase.demo(req.get("voice", False))
    if action == "batch":
        for filename in req["files"]:
            print("Analysing recording", flush=True)
            topic = " ".join(req.get("topic", "").split())
            require(len(topic) <= 50, "Shorten the topic to 50 characters")
            p = generate(filename, req["style"], req["voice"], topic)
            print("Rendering selected moments", flush=True)
            result = render(p, filename)
        return result
    if action == "revise":
        old = read(OUT / key(req["name"]) / "project.json")
        p = {
            k: req["project"][k]
            for k in ("title", "description", "tags", "voice", "clips", "width")
        }
        revision = old["revision"] + 1
        while (OUT / key(f"{old['id']}-r{revision}")).exists():
            revision += 1
        p.update(id=old["id"], episode=old["episode"], revision=revision)
        return render(p, old["source"])
    raise ValueError("Unknown action")


if __name__ == "__main__":
    try:
        data = json.loads(sys.stdin.buffer.read())
        result = process(data)
        print("RESULT", result, flush=True)
    except (ValueError, FileExistsError) as err:
        print("ERROR", str(err).splitlines()[0][:180], flush=True)
        sys.exit(1)
    except (OSError, KeyError, IndexError, TypeError, RuntimeError):
        print(
            "ERROR Could not finish the video. Check your source MP4, voice setup and available disk space.",
            flush=True,
        )
        sys.exit(1)
