"""Choose an active four-second window in each sixth of a local recording."""

import av
import numpy as np

from studio.common import OUT, ROOT, digest
from studio.workshop import INBOX, read, recording, render, require, save

CAMPAIGN = ("mailbox", "mailroute", "mailbuild")


def choose(duration, samples, count=6):
    require(4 * count <= duration <= 7200, "Use a longer recording up to two hours.")
    times = np.array([s[0] for s in samples])
    values = np.array([s[1] for s in samples])
    require(len(times) > 1, "No usable video frames")
    starts = []
    for part in range(count):
        left = part * duration / count
        right = (part + 1) * duration / count - 4

        def score(start):
            a, b = np.searchsorted(times, [start, start + 4])
            v = values[a:b]
            return float(v.mean()) if len(v) else -1

        candidates = [*np.arange(left, right, 0.25), right]
        starts.append(round(float(max(candidates, key=score)), 3))
    return starts


def analyse(filename, *, short=False):
    path = recording(filename)
    samples = []
    prev = None
    with av.open(str(path), format="mov") as src:
        stream = src.streams.video[0]
        require(
            stream.duration is not None,
            "Re-export the recording as constant frame rate MP4.",
        )
        duration = float(stream.duration * stream.time_base)
        count = max(1, min(6, int(duration / 4))) if short else 6
        require(
            4 * count <= duration <= 7200, "Use a longer recording up to two hours."
        )
        stream.thread_count = 2
        origin = float((stream.start_time or 0) * stream.time_base)
        for f in src.decode(stream):
            if f.time is None:
                continue
            t = f.time - origin
            if samples and t < samples[-1][0] + 0.24:
                continue
            small = (
                f.reformat(width=80, height=46, format="gray")
                .to_ndarray()
                .astype("float32")[4:-4, 6:-6]
            )
            diff = float(np.mean(np.abs(small - prev))) if prev is not None else 0
            # Reward sustained motion. Limit flashes and suppress dark/blank frames.
            score = min(diff, 36) if small.std() > 10 and small.mean() > 14 else 0
            samples.append((t, score))
            prev = small
    return choose(duration, samples, count)


def apply(p, filename):
    for clip, start in zip(p["clips"], analyse(filename), strict=True):
        clip["start"] = start
    return p


def batch(voice=False):
    INBOX.mkdir(parents=True, exist_ok=True)
    for f in sorted(INBOX.glob("mail-*.mp4")):
        recording(f.name)
        sha = digest(f)
        name = "mail-" + sha[:16]
        target = OUT / (name + "-r1")
        if target.exists():
            print("Existing or incomplete cut, skipping", target.name)
            continue
        template = next(
            (k for k in CAMPAIGN if f.name.startswith("mail-" + k + "-")),
            CAMPAIGN[int(sha[:4], 16) % 3],
        )
        p = read(ROOT / f"examples/{template}.json")
        # Keep filenames private. A local issue number distinguishes automatic drafts.
        issue = 1 + len(list(OUT.glob("mail-*-r1/selection.json")))
        p.update(id=name, voice=voice, width=1080, episode=(issue - 1) % 999 + 1)
        p["description"] = f"Mailbox devlog {issue:02d} · " + p["description"]
        render(apply(p, f.name), f.name)
        save(target / "selection.json", {"template": template, "source_sha256": sha})
