"""Generate an original, synthetic mailbox sequence for the Auto Cut tutorial."""

import math
import subprocess

from PIL import Image, ImageDraw

from studio import autocut, engine
from studio.common import ROOT, font
from studio.workshop import INBOX, read, render, require


def draw(t):
    n = int(t // 8)
    u = min(1, max(0, (t % 8 - 2) / 4))
    ease = u * u * (3 - 2 * u)
    sky = ["#75d9ee", "#ffbc80", "#9891da", "#70c5ea", "#ec9089", "#65cfbe"][n]
    im = Image.new("RGB", (768, 432), sky)
    d = ImageDraw.Draw(im)
    ink = "#19213f"
    d.ellipse((568, 38, 652, 122), fill="#fff3ae")
    for x, y in [(20, 72), (240, 24), (596, 106)]:
        x += int(108 * ease)
        for a, b, r in [(0, 0, 20), (24, -10, 29), (56, 0, 18)]:
            d.ellipse((x + a - r, y + b - r, x + a + r, y + b + r), fill="#fff8df")
    for i in range(5):
        x = i * 220 - 160
        d.ellipse(
            (x, 184 + (i % 2) * 34, x + 400, 480),
            fill="#379980" if i % 2 else "#5fb682",
        )
    d.rectangle((0, 292, 768, 432), fill="#a3d76b")
    for i in range(12):
        x = i * 71 - 20
        d.rounded_rectangle(
            (x, 222, x + 46, 310), 8, fill="#fff1c8", outline=ink, width=3
        )
    d.rectangle((0, 256, 768, 273), fill="#edc185", outline=ink, width=3)
    d.ellipse((204, 348, 565, 390), fill="#6eaf5c")
    d.rectangle((369, 190, 415, 366), fill="#d89154", outline=ink, width=6)
    d.rounded_rectangle((252, 99, 517, 255), 54, fill="#3265be", outline=ink, width=7)
    d.rounded_rectangle((247, 99, 412, 259), 54, fill="#418aed", outline=ink, width=7)
    d.rounded_rectangle((264, 157, 395, 184), 9, fill=ink)
    y = 143 - round(95 * ease)
    d.line((463, 184, 463, y), fill=ink, width=10)
    d.rectangle((460, y, 531, y + 42), fill="#ff6254", outline=ink, width=5)
    d.ellipse((449, 169, 477, 197), fill="#ffdd67", outline=ink, width=5)
    x = round(36 + 292 * ease)
    y = round(312 - 139 * ease - 104 * math.sin(math.pi * u))
    if u < 0.96:
        d.rounded_rectangle(
            (x - 61, y - 36, x + 61, y + 36),
            7,
            fill="#ffda63" if n == 3 else "#fff8e6",
            outline=ink,
            width=5,
        )
        d.line((x - 59, y - 29, x, y + 7, x + 59, y - 29), fill=ink, width=4)
        d.ellipse((x - 10, y - 4, x + 10, y + 16), fill="#fc6446", outline=ink, width=3)
    for i in range(9):
        a = i * math.tau / 9
        r = round(36 + 140 * u)
        x = 330 + round(r * math.cos(a))
        y = 180 + round(r * math.sin(a))
        if 0.62 < u < 0.99:
            d.ellipse(
                (x - 6, y - 6, x + 6, y + 6), fill="#ffed6a", outline=ink, width=2
            )
    d.rounded_rectangle((18, 16, 209, 62), 20, fill=ink)
    d.text(
        (114, 38),
        f"SAMPLE   /   0{n + 1}",
        anchor="mm",
        font=font("dmsans", 21),
        fill="white",
    )
    return im


def demo(voice=False):
    INBOX.mkdir(parents=True, exist_ok=True)
    path = INBOX / "cliploom-mailbox-sample.mp4"
    require(
        not path.exists(),
        "Sample already exists. Go to Create and choose existing footage, or open Library.",
    )
    with subprocess.Popen(
        [
            engine.FF,
            "-v",
            "error",
            "-nostdin",
            "-n",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "768x432",
            "-r",
            "24",
            "-i",
            "pipe:0",
            "-threads",
            "2",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        stdin=subprocess.PIPE,
    ) as proc:
        with proc.stdin:
            for i in range(48 * 24):
                proc.stdin.write(draw(i / 24).tobytes())
        require(proc.wait() == 0, "Could not prepare demo")
    p = read(ROOT / "examples/mailbox.json")
    p.update(id="demo-mailbox", voice=voice, width=720)
    return render(autocut.apply(p, path.name), path.name)
