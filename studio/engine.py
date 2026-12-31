"""Vertical editor for a recording selected from the local inbox."""

import json
import math
import re
import subprocess
import time
from functools import lru_cache
from pathlib import Path

import av
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageOps

from studio.common import brand, digest, ease, font, key

from . import identity, sound

FF = imageio_ffmpeg.get_ffmpeg_exe()


def valid(s):
    from studio.editorial import validate

    validate(s.get("social_copy", {}))
    key(s["id"])
    brand(s["brand"])
    if not (type(s["revision"]) is int and 1 <= s["revision"] <= 9999):
        raise ValueError("Invalid revision")
    if s["width"] not in [540, 720, 1080] or s["fps"] not in (24, 25, 30):
        raise ValueError("Use a vertical preset")
    if not re.fullmatch("[0-9]{2,3}", s["episode"]):
        raise ValueError("Episode code")
    if (
        not 1 <= len(s["scenes"]) <= 20
        or not 2 <= sum(x["seconds"] for x in s["scenes"]) <= 60
    ):
        raise ValueError("Duration must be 2–60 seconds")
    if type(s["seed"]) is not int or not 0 <= s["seed"] < 2**31:
        raise ValueError("Invalid seed")
    if not s.get("title") or not s.get("caption") or not s.get("factcheck"):
        raise ValueError("Editorial notes missing")
    if not all(
        isinstance(s[k], str) and len(s[k]) <= 2500
        for k in ("title", "caption", "factcheck")
    ):
        raise ValueError("Short editorial text fields required")
    if (
        not isinstance(s.get("sources"), list)
        or len(s["sources"]) > 15
        or not all(
            isinstance(x, str) and x.startswith("https://") for x in s["sources"]
        )
    ):
        raise ValueError("Provide a source list containing HTTPS links")
    if not 1 <= len(s["scenes"]) <= 6 or any(sc["seconds"] != 4 for sc in s["scenes"]):
        raise ValueError("Use up to six 4 second clips")
    for sc in s["scenes"]:
        if (
            sc["view"] != "asset"
            or sc["asset"] != "recording"
            or not (0 <= sc["offset"] < 7200 and 0 <= sc["focus"] <= 1)
        ):
            raise ValueError("Check the clip range")
        if (
            not sc["text"].strip()
            or len(sc["text"].splitlines()) > 2
            or len(sc["headline"].splitlines()) > 2
        ):
            raise ValueError("Two lines maximum")
        if len(sc["text"].split()) > sc["seconds"] * 3.4:
            raise ValueError("Caption too fast")
    if "voice" in s and (
        s["voice"] != "bm_george" or s.get("narration") or not s.get("highlight")
    ):
        raise ValueError("Use verified George narration with timed word highlights")
    if s.get("narration") and s.get("highlight"):
        raise ValueError("Align spoken words before highlighting")


def stamp(sec):
    return f"00:{sec // 60:02}:{sec % 60:02},000"


def subtitles(s):
    sec = 0
    subs = []
    for j, sc in enumerate(s["scenes"]):
        text = sc["text"]
        if s.get("voice") and s.get("highlight"):
            from studio.george import words

            text = words(text)
        subs.append(f"{j + 1}\n{stamp(sec)} --> {stamp(sec + sc['seconds'])}\n{text}\n")
        sec += sc["seconds"]
    return "\n".join(subs)


@lru_cache(4)
def emblem(b):
    return identity.mark(b, 79)


def fit(line, face, size, weight, width, small):
    while size >= small:
        f = font(face, size, weight)
        if f.getlength(line) <= width:
            return f
        size -= 2
    raise ValueError("Text will not fit safely. Rewrite caption or heading.")


@lru_cache(512)
def caption_pages(text):
    """Balance complete spoken words within the original two-line safe area."""
    tokens = text.split()

    def split(words):
        for size in range(58, 45, -2):
            f = font("dmsans", size, 600)
            if f.getlength(" ".join(words)) <= 818:
                return [" ".join(words)]
            if len(words) < 2:
                continue
            candidates = [
                (" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))
            ]
            pair = min(candidates, key=lambda pair: max(f.getlength(x) for x in pair))
            if all(f.getlength(x) <= 818 for x in pair):
                return list(pair)

    pages = []

    def add(words, offset):
        lines = split(words)
        if lines:
            pages.append((offset, lines))
        elif len(words) > 1:
            mid = min(
                range(1, len(words)),
                key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))),
            )
            add(words[:mid], offset)
            add(words[mid:], offset + mid)
        else:
            raise ValueError("Caption word outside safe area")

    add(tokens, 0)
    return pages


def timed_caption(marks, sample):
    pages = caption_pages(" ".join(w for w, _, _ in marks))
    offset, lines = next(
        (i, lines) for i, lines in reversed(pages) if not i or sample >= marks[i][1]
    )
    active = next((i for i, (_, a, b) in enumerate(marks) if a <= sample < b), None)
    return lines, offset, active


def layout(im, s, j, t, marks=None):
    b = brand(s["brand"])
    sc = s["scenes"][j]
    paper = b["paper"]
    ink = b["ink"]
    accent = b["accent"]
    d = ImageDraw.Draw(im)
    logo = emblem(s["brand"])
    im.paste(logo, (90, 123), logo)
    d.text(
        (183, 163),
        b["name"],
        anchor="lm",
        font=fit(b["name"], b["font"], 43, 610, 535, 20),
        fill=paper,
    )
    d.text(
        (903, 164),
        "NO. " + s["episode"],
        font=font("dmsans", 26, 640),
        anchor="rm",
        fill=accent,
    )
    lines = sc["headline"].splitlines()
    for i, line in enumerate(lines):
        f = fit(line, b["font"], 112 if len(lines) == 1 else 91, 660, 825, 65)
        d.text(
            (512, 355 + i * 101 - (len(lines) - 1) * 37 + 12 * (1 - ease(t * 7))),
            line,
            font=f,
            anchor="mm",
            fill=paper,
            stroke_width=1,
            stroke_fill=ink,
        )
    if s.get("voice") and s.get("highlight"):
        from studio.george import RATE

        if not marks:
            raise ValueError("Missing speech timings")
        sample = round((t * sc["seconds"] + 0.5 / s["fps"]) * RATE)
        lines, pos, active = timed_caption(marks, sample)
    else:
        lines = sc["text"].splitlines()
        pos = 0
        active = math.floor(t * len(sc["text"].split()))
    cap = font("dmsans", 58, 600)
    for line in lines:
        cap = fit(line, "dmsans", cap.size, 600, 818, 46)
    for i, line in enumerate(lines):
        y = 1470 - (len(lines) - 1) * 36 + i * 73
        x = 514 - cap.getlength(line) / 2
        if x < 91 or x + cap.getlength(line) > 932:
            raise ValueError("Caption outside safe zone")
        d.text(
            (x, y),
            line,
            font=cap,
            anchor="lm",
            fill=paper,
            stroke_width=3,
            stroke_fill=ink,
        )
        if s.get("highlight"):
            for m in re.finditer(r"\S+", line):
                if pos == active:
                    d.text(
                        (x + cap.getlength(line[: m.start()]), y),
                        m.group(),
                        font=cap,
                        anchor="lm",
                        fill=accent,
                    )
                pos += 1
    for k in range(len(s["scenes"])):
        w = 802 / len(s["scenes"])
        left = 110 + k * w
        d.rounded_rectangle((left, 1626, left + w - 9, 1632), 3, "#45516a")
        if k <= j:
            d.rounded_rectangle(
                (left, 1626, left + (w - 9) * (t if k == j else 1), 1632), 3, accent
            )
    return im


class Media:
    def __init__(self, files):
        self.files = files
        self.last = None
        self.container = None

    def close(self):
        if self.container:
            self.container.close()
            self.container = None

    def get(self, j, sc, t):
        if self.last != j:
            self.close()
            f = self.files[sc["asset"]]
            self.last = j
            self.container = av.open(str(f), format="mov")
            stream = self.container.streams.video[0]
            stream.thread_count = 2
            self.origin = (stream.start_time or 0) * float(stream.time_base)
            off = sc["offset"]
            self.container.seek(
                int((off + self.origin) / float(stream.time_base)),
                stream=stream,
                backward=True,
            )
            self.it = self.container.decode(stream)
            self.now = next(self.it, None)
            if self.now is None or self.now.time - self.origin > off + 0.1:
                raise ValueError("Start outside recording. Check each clip.")
            self.nxt = next(self.it, None)
        need = self.origin + sc["offset"] + t * sc["seconds"]
        while self.nxt and self.nxt.time <= need:
            self.now = self.nxt
            self.nxt = next(self.it, None)
        if not self.nxt and self.now.time + 0.09 < need:
            raise ValueError(
                "Recording too short. Leave four seconds after each start."
            )
        pic = self.now.to_image()
        im = Image.new("RGB", (1080, 1920), "#10162c")
        d = ImageDraw.Draw(im)
        if sc["mode"] == "fit":
            pic = ImageOps.contain(pic, (1080, 876), Image.Resampling.BILINEAR)
            im.paste(pic, ((1080 - pic.width) // 2, (1920 - pic.height) // 2))
        else:
            pic = ImageOps.fit(
                pic,
                (1080, 1920),
                method=Image.Resampling.BILINEAR,
                centering=(sc["focus"], 0.5),
            )
            im.paste(pic)
            overlay = ImageDraw.Draw(im, "RGBA")
            for a, b in ((0, 510), (1350, 1920)):
                overlay.rectangle((0, a, 1080, b), fill=(6, 15, 32, 196))
        d.rectangle((90, 504, 988, 509), fill="#a4fb59")
        return im


def frame(s, j, t, media, marks=None):
    return layout(media.get(j, s["scenes"][j], t), s, j, t, marks)


def inspect(path, s, refs):
    """Decode every packet. Match each midpoint to a pre-encode frame and measure signal."""
    fps = s["fps"]
    width = s["width"]
    height = width * 16 // 9
    sec = sum(x["seconds"] for x in s["scenes"])
    bad = []
    n = black = silent = peak_silence = 0
    psnr = []
    audio = []
    thumbs = []
    with av.open(str(path / "film.mp4")) as c:
        if len(c.streams.video) != 1 or len(c.streams.audio) != 1:
            raise ValueError("Missing or extra tracks")
        v, a = c.streams.video[0], c.streams.audio[0]
        if (
            v.codec_context.width,
            v.codec_context.height,
            v.codec_context.name,
            a.codec_context.name,
        ) != (width, height, "h264", "aac"):
            bad.append("format")
        if str(v.codec_context.pix_fmt) != "yuv420p" or float(v.average_rate) != fps:
            bad.append("frame rate/pixel format")
        for f in c.decode():
            if f.is_corrupt:
                bad.append("corruption")
            if isinstance(f, av.VideoFrame):
                if abs(f.time - n / fps) > 0.01:
                    bad.append("frame timing")
                if (
                    np.frombuffer(f.planes[0], dtype=np.uint8)
                    .reshape(-1, f.planes[0].line_size)[:height:12, :width:12]
                    .max()
                    < 40
                ):
                    black += 1
                if n in refs:
                    pic = f.to_image()
                    diff = np.array(pic, dtype="float32") - np.array(
                        refs[n], dtype="float32"
                    )
                    psnr.append(
                        round(
                            10
                            * math.log10(
                                255**2 / max(0.00001, float((diff * diff).mean()))
                            ),
                            2,
                        )
                    )
                    thumbs.append(pic.resize((270, 480), Image.Resampling.LANCZOS))
                n += 1
            else:
                r = f.to_ndarray()
                if f.sample_rate != 48000 or len(r) != 2:
                    bad.append("audio format")
                rms = float(np.sqrt(np.mean(r**2)))
                audio.append((rms, float(abs(r).max()), f.samples))
                silent = silent + f.samples if rms < 0.001 else 0
                peak_silence = max(peak_silence, silent)
    if len(psnr) != len(s["scenes"]) or n != sec * fps:
        bad.append("missing scenes/frames")
    if black:
        bad.append("black frames")
    if (
        not audio
        or abs(sum(x[2] for x in audio) / 48000 - sec) > 0.08
        or peak_silence > 48000 * 1.4
    ):
        bad.append("audio silence/length")
    if not audio or max(x[1] for x in audio) >= 1 or max(x[0] for x in audio) < 0.01:
        bad.append("clipped or weak audio")
    if not psnr or min(psnr) < 30:
        bad.append("compression or scene mismatch")
    if (path / "captions.srt").read_text(encoding="utf-8") != subtitles(s):
        bad.append("captions")
    if bad:
        raise ValueError(", ".join(sorted(set(bad))))
    grid = Image.new(
        "RGB", (270 * min(3, len(thumbs)), 480 * math.ceil(len(thumbs) / 3))
    )
    for i, im in enumerate(thumbs):
        grid.paste(im, (270 * (i % 3), 480 * (i // 3)))
    grid.save(path / "review.jpg", quality=95)
    return {
        "frames": n,
        "duration": sec,
        "dimensions": [width, height],
        "fps": fps,
        "psnr_db": psnr,
        "black": black,
        "peak": round(max(v[1] for v in audio), 4),
        "max_silence_s": round(peak_silence / 48000, 3),
        "scenes": len(thumbs),
    }


def render(s, path, files=None):
    valid(s)
    path = Path(path)
    path.mkdir(exist_ok=False, parents=True)
    tm = time.perf_counter
    start = tm()
    cpu0 = time.process_time()
    (path / "spec.json").write_text(
        json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (path / "captions.srt").write_text(subtitles(s), encoding="utf-8")
    sound.score(s, path / "score.wav")
    music = tm() - start
    fps = s["fps"]
    w = s["width"]
    h = w * 16 // 9
    duration = sum(sc["seconds"] for sc in s["scenes"])
    cmd = [
        FF,
        "-nostdin",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{w}x{h}",
        "-framerate",
        str(fps),
        "-i",
        "pipe:0",
        "-i",
        str(path / "score.wav"),
    ]
    normalize = "loudnorm=I=-16:TP=-1.8:LRA=10,aresample=48000"
    speech = None
    if s.get("voice"):
        from studio import george

        speech = george.generate(s, path / "voice.wav", FF)
    if speech or s.get("narration"):
        v = path / "voice.wav" if speech else files[s["narration"]]
        with av.open(str(v), format="wav") as a:
            if abs(a.duration / av.time_base - duration) > 0.2:
                raise ValueError("Align narration length to within 200 ms")
        cmd += [
            "-i",
            str(v),
            "-filter_complex",
            "[1:a]volume=0.22[bed];[2:a][bed]amix=inputs=2:duration=longest:normalize=0,"
            + normalize
            + "[mix]",
            "-map",
            "0:v",
            "-map",
            "[mix]",
        ]
    else:
        cmd += ["-af", normalize]
    cmd += [
        "-t",
        str(duration),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "17",
        "-threads",
        "3",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        str(path / "film.mp4"),
    ]
    refs = {}
    n = 0
    gen = 0
    last = None
    media = Media(files)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for j, sc in enumerate(s["scenes"]):
                count = sc["seconds"] * fps
                for k in range(count):
                    a = tm()
                    im = frame(
                        s, j, k / count, media, speech["marks"][j] if speech else None
                    )
                    if not speech and j and k < 4 and s.get("transition") == "dissolve":
                        im = Image.blend(last, im, (k + 1) / 5)
                    if k == count - 1:
                        last = im
                    if w != 1080:
                        im = im.resize((w, h), Image.Resampling.LANCZOS)
                    if k == count // 2:
                        refs[n] = im
                    if not j and k == count // 2:
                        im.save(path / "cover.jpg", quality=96)
                    raw = im.tobytes()
                    gen += tm() - a
                    proc.stdin.write(raw)
                    n += 1
        finally:
            media.close()
            proc.stdin.close()
        if proc.wait(timeout=90):
            raise ValueError("FFmpeg export failed")
    rendered = tm()
    qa = inspect(path, s, refs)
    r = {
        "qa": qa,
        "method": "Gameplay cut",
        "build_s": round(rendered - start, 2),
        "pixel_generation_s": round(gen, 2),
        "music_s": round(music, 2),
        "check_s": round(tm() - rendered, 2),
        "python_cpu_s": round(time.process_time() - cpu0, 2),
        "bytes": (path / "film.mp4").stat().st_size,
        "human_checks": [
            "accuracy",
            "originality",
            "rights",
            "watermarks",
            "safe area and legibility",
            "audio and meaning",
            "AI / ad disclosure",
            "launch permission",
        ],
        "hashes": {p.name: digest(p) for p in path.iterdir() if p.is_file()},
    }
    if speech:
        from studio import george

        r["speech"] = speech
        if not george.verified(s, r, path):
            raise ValueError("Narration verification failed")
    (path / "receipt.json").write_text(json.dumps(r, indent=2))
    return r
