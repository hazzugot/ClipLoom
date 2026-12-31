"""Private review builds only. No uploads, decisions, slot edits or credentials."""

import datetime as dt
import json
import subprocess

from PIL import Image, ImageDraw

from studio.common import OUT, brand, digest, font, key


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def window(day):
    today = dt.date.fromisoformat(day)
    monday = today - dt.timedelta(days=today.weekday() + 7)
    return monday, monday + dt.timedelta(days=7)


def banner(b, start, title, index, count):
    cfg = brand(b)
    ink, paper, mint, sun = [cfg[k] for k in ("ink", "paper", "accent", "secondary")]
    image = Image.new("RGB", (1920, 1080), ink)
    d = ImageDraw.Draw(image)
    face = cfg["font"]
    line = "#394362"
    for x, y in [(0, 1080), (1920, 0)]:
        for radius in (235, 304, 398, 512):
            d.ellipse(
                (x - radius, y - radius, x + radius, y + radius), outline=line, width=2
            )
    for x, y, r in [
        (246, 901, 11),
        (1620, 120, 7),
        (1750, 360, 15),
        (86, 800, 5),
        (1500, 450, 3),
    ]:
        d.ellipse((x - r, y - r, x + r, y + r), fill=sun)

    def write(x, y, t, size, colour, style="dmsans", weight=650):
        d.text((x, y), t, font=font(style, size, weight), fill=colour, anchor="lt")

    def block(x, y, lines, size, colour):
        for i, t in enumerate(lines):
            require(d.textlength(t, font=font(face, size, 700)) <= 540, "Text too wide")
            write(x, y + i * int(size * 1.12), t, size, colour, face, 700)

    write(
        68,
        96,
        cfg["name"],
        min(48, int(535 / font(face, 48, 700).getlength(cfg["name"]) * 48)),
        paper,
        face,
        700,
    )
    write(70, 175, "WEEK OF  " + start.strftime("%d %b %Y").upper(), 24, mint)
    write(70, 328, f"CHAPTER  {index + 1:02d}  /  {count:02d}", 25, sun)
    for size in range(60, 29, -2):
        lines = []
        for w in title.split():
            if (
                lines
                and d.textlength(lines[-1] + " " + w, font=font(face, size, 700)) <= 516
            ):
                lines[-1] += " " + w
            else:
                lines.append(w)
        if len(lines) * int(size * 1.12) <= 380:
            break
    require(len(lines) * int(size * 1.12) <= 380, "Chapter title too long")
    block(68, 396, lines, size, paper)
    d.rounded_rectangle((68, 860, 430, 956), 48, fill=mint)
    write(119, 886, "Subscribe", 43, ink, face, 700)
    d.polygon([(366, 887), (366, 930), (401, 908)], fill=ink)
    x = 1344
    write(x, 330, "YOUR TURN", 26, mint)
    block(x, 396, ["What should", "we try", "next?"], 70, paper)
    write(x, 858, "Tell us in the comments.", 34, mint)
    for j in range(count):
        step = 490 / count
        d.rounded_rectangle(
            (x + j * step, 951, x + (j + 1) * step - 5, 961),
            5,
            fill=mint if j <= index else line,
        )
    return image


def encode(b, start, rows, work):
    import av

    from studio.engine import FF

    def ff(args):
        subprocess.run(
            [FF, "-v", "error", "-nostdin", "-n", *args],
            cwd=work,
            check=True,
            timeout=360,
        )

    chapters = []
    for i, row in enumerate(rows):
        banner(b, start, row["title"], i, len(rows)).save(work / "side.png")
        src = OUT / key(row["film"]) / "film.mp4"
        require(digest(src) == row["hash"], "Source changed")
        ff(
            [
                "-threads",
                "2",
                "-i",
                str(src),
                "-loop",
                "1",
                "-framerate",
                "24",
                "-i",
                "side.png",
                "-filter_complex_threads",
                "2",
                "-filter_complex",
                "[0:v]scale=608:1080:flags=lanczos,setsar=1[clip];[1:v][clip]overlay=656:0:shortest=1[v]",
                "-map",
                "[v]",
                "-map",
                "0:a:0",
                "-c:v",
                "libx264",
                "-threads",
                "3",
                "-preset",
                "veryfast",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "pcm_s16le",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-t",
                "24",
                f"part{i}.mkv",
            ]
        )
        (work / "side.png").unlink()
        minutes, seconds = divmod(i * 24, 60)
        chapters.append(f"{minutes:02d}:{seconds:02d} {row['title']}")
    (work / "parts.txt").write_text(
        "".join(f"file part{i}.mkv\n" for i in range(len(rows)))
    )
    output = work / "weekly.mp4"
    ff(
        [
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            "parts.txt",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-t",
            str(24 * len(rows)),
            output.name,
        ]
    )
    with av.open(str(output)) as batch:
        v = batch.streams.video[0]
        require(
            (v.width, v.height) == (1920, 1080) and len(batch.streams.audio) == 1,
            "Check streams",
        )
        require(
            abs(batch.duration / av.time_base - 24 * len(rows)) < 0.15, "Check duration"
        )
        v.thread_count = 2
        require(
            sum(1 for f in batch.decode(video=0)) == 576 * len(rows), "Check frames"
        )
    ff(["-i", output.name, "-map", "0:a", "-f", "null", "-"])
    for p in [work / "parts.txt", *work.glob("part*.mkv")]:
        p.unlink()
    name = brand(b)["name"]
    title = f"{len(rows)} Highlights | {name} · {start:%d %b %Y}"
    desc = (
        "Which moment stood out this week?\n\n"
        + "\n".join(chapters)
        + "\n\nWhat should we try next?"
    )
    info = {
        "brand": b,
        "week": str(start),
        "title": title,
        "description": desc,
        "sha256": digest(output),
        "films": [{"id": r["film"], "hash": r["hash"]} for r in rows],
        "seconds": len(rows) * 24,
    }
    (work / "details.json").write_text(
        json.dumps(info, ensure_ascii=False), encoding="utf-8"
    )
