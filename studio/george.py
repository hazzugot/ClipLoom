"""Fixed, offline Kokoro English narration for owner-requested films."""

import hashlib
import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

if __name__ == "__main__":
    HOME = Path(os.environ["HOME"])
else:
    from studio.common import STATE

    HOME = Path(os.getenv("CLIPLOOM_VOICE_DIR") or STATE / "voice")
VOICE = "bm_george"
MODEL = "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"
PACK = "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"
RATE = 24000
LEAD = RATE // 10
TIMED = "a6dbebd3800334ec755520853bc8761c3801c8354a0bb7c291621648cbae7e84"


def number(n):
    if n < 20:
        return [
            "zero",
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
            "thirteen",
            "fourteen",
            "fifteen",
            "sixteen",
            "seventeen",
            "eighteen",
            "nineteen",
        ][n]
    for bound, label in ((1000000, "million"), (1000, "thousand"), (100, "hundred")):
        if n >= bound:
            m = n % bound
            return (
                number(n // bound)
                + " "
                + label
                + ((" and " if m < 100 else " ") + number(m) if m else "")
            )
    return [
        "zero",
        "ten",
        "twenty",
        "thirty",
        "forty",
        "fifty",
        "sixty",
        "seventy",
        "eighty",
        "ninety",
    ][n // 10] + (" " + number(n % 10) if n % 10 else "")


def words(text):
    t = " ".join(text.split())
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)

    def time(m):
        n = int(m[1])
        return (
            number(n)
            + " "
            + {"h": "hour", "m": "minute", "s": "second"}[m[2]]
            + ("s" if n != 1 else "")
        )

    t = re.sub(
        r"\b(\d{1,3})([hm])\s+(\d{1,2})([ms])\b",
        lambda m: m[1] + m[2] + " and " + m[3] + m[4],
        t,
    )
    t = re.sub(r"\b(\d{1,3})([hms])\b", time, t)
    t = re.sub(r"\bkm/h\b", "kilometres per hour", t)
    t = re.sub(r"\bkm\b", "kilometres", t)
    t = re.sub(r"(?<![.\d])1 cm\b", "one centimetre", t)
    t = re.sub(r"\bcm\b", "centimetres", t)
    t = re.sub(r"\bmm world\b", "millimetre world", t)
    t = re.sub(r"\bmm\b", "millimetres", t)
    t = re.sub(r"\bmin\b", "minutes", t)
    t = re.sub(
        r"\b(\d{1,10})(?:\.(\d+))?\b",
        lambda m: (
            number(int(m[1]))
            + (" point " + " ".join(number(int(d)) for d in m[2]) if m[2] else "")
        ),
        t,
    )
    if len(t) > 320:
        raise ValueError("Shorten the caption for narration")
    return t


def cues(spec):
    return [[s["seconds"], words(s["text"])] for s in spec["scenes"]]


def signature(lines):
    return hashlib.sha256(json.dumps(lines, ensure_ascii=True).encode()).hexdigest()


def verified(spec, receipt, folder):
    if "voice" not in spec:
        return "speech" not in receipt and "voice.wav" not in receipt["hashes"]
    if spec["voice"] != VOICE or spec.get("narration"):
        return False
    meta = receipt.get("speech", {})
    lines = cues(spec)
    if spec.get("highlight"):
        if meta.get("timed_model") != TIMED or not aligned(lines, meta, spec["fps"]):
            return False
        if meta.get("alignment") != signature(
            [lines, meta["marks"], receipt["hashes"].get("voice.wav")]
        ):
            return False
    elif "marks" in meta or "timed_model" in meta:
        return False
    file = folder / "voice.wav"
    if not file.is_file() or file.is_symlink():
        return False
    with file.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    return (
        actual == receipt["hashes"].get("voice.wav")
        and meta.get("voice") == VOICE
        and meta.get("model") == MODEL
        and meta.get("pack") == PACK
        and meta.get("script") == signature(lines)
        and len(meta.get("samples", [])) == len(lines)
        and all(0 < n < sec * RATE for n, (sec, _) in zip(meta["samples"], lines))
    )


def generate(spec, path, ff):
    lines = cues(spec)
    proc = subprocess.run(
        [
            str(HOME / ("Scripts/python.exe" if os.name == "nt" else "bin/python")),
            "-I",
            "-B",
            str(Path(__file__).resolve()),
            str(path.resolve()),
            ff,
        ],
        input=json.dumps(lines),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=180,
        check=False,
        env={
            **{
                k: os.environ[k]
                for k in ("SystemRoot", "TEMP", "TMP", "PATH")
                if k in os.environ
            },
            "LANG": "C.UTF-8",
            "PYTHONIOENCODING": "utf-8",
            "HOME": str(HOME),
            "OMP_NUM_THREADS": "1",
        },
    )
    if proc.returncode:
        raise ValueError(
            "George could not fit or verify this narration. Check caption length and the offline model."
        )
    data = json.loads(proc.stdout)
    if not aligned(lines, data, spec["fps"]):
        raise ValueError("Incomplete word timing")
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(
        voice=VOICE,
        model=MODEL,
        timed_model=TIMED,
        pack=PACK,
        script=signature(lines),
        alignment=signature([lines, data["marks"], digest]),
        **data,
    )


def aligned(lines, data, fps):
    try:
        for (sec, line), marks, n in zip(
            lines, data["marks"], data["samples"], strict=True
        ):
            if type(n) is not int or not 0 < n <= sec * RATE - LEAD:
                return False
            previous = LEAD
            for token, (word, a, b) in zip(line.split(), marks, strict=True):
                if token != word or type(a) is not int or type(b) is not int:
                    return False
                if not previous <= a < b <= LEAD + n or (b - a) * fps < RATE:
                    return False
                previous = b
        return True
    except (ValueError, TypeError, KeyError):
        return False


def phonemes(tokenizer, words):
    # Keep connected speech. Split a phrase only where eSpeak fuses words.
    parts = tokenizer.phonemize(" ".join(words), lang="en-gb").split()
    if len(parts) == len(words):
        return parts
    if len(words) == 1:
        if not parts:
            raise ValueError("Unspoken token")
        return [" ".join(parts)]
    mid = len(words) // 2
    return phonemes(tokenizer, words[:mid]) + phonemes(tokenizer, words[mid:])


def speak(tts, line, limit):
    import numpy as np

    tokens = line.split()
    parts = phonemes(tts.tokenizer, tokens)
    ids = tts._tokenize(" ".join(parts))
    style = tts._style_for(tts.get_voice_style(VOICE), len(ids))
    speed = 0.97
    for _ in range(5):
        x, durations = tts._infer(ids, style, speed)
        # Each encoder step drives exactly 600 audio samples, including BOS and EOS.
        edges = np.cumsum(durations) * 600
        if (
            len(edges) != len(ids) + 2
            or edges[-1] != len(x)
            or not np.isfinite(x).all()
        ):
            raise ValueError("Voice clock mismatch")
        active = np.flatnonzero(np.abs(x) > 0.003)
        if not len(active):
            raise ValueError("Empty narration")
        start = max(0, int(active[0]) - 900)
        end = min(len(x), int(active[-1]) + 1350)
        if end - start <= limit:
            break
        if speed >= 1.45:
            raise ValueError("Shorten the caption")
        speed = min(1.45, speed * (end - start) / limit * 1.035)
    else:
        raise ValueError("Shorten the caption")
    # Adjacent words change at the centre of their space. Leave punctuation pauses clear.
    marks = []
    i = 0
    a = int(active[0])
    for word, part in zip(tokens, parts, strict=True):
        i += len(part)
        spoken = part.rstrip(".,!?;:…")
        if not spoken:
            raise ValueError("Unspoken token")
        if i == len(ids):
            b = int(active[-1]) + 1
        else:
            boundary = int((edges[i] + edges[i + 1]) // 2)
            b = boundary if part == spoken else int(edges[i - len(part) + len(spoken)])
        marks.append([word, LEAD + a - start, LEAD + b - start])
        if i < len(ids):
            a = boundary if part == spoken else int(edges[i + 1])
        i += 1
    return x[start:end], marks


def synthesise(lines, dest, ff):
    import numpy as np
    import onnxruntime as ort
    from kokoro_onnx import Kokoro

    ort.disable_telemetry_events()
    for name, expected in [("timed.onnx", TIMED), ("voices-v1.0.bin", PACK)]:
        with (HOME / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError("Changed model")
    cfg = ort.SessionOptions()
    cfg.intra_op_num_threads = 2
    cfg.inter_op_num_threads = 1
    sess = ort.InferenceSession(
        str(HOME / "timed.onnx"), sess_options=cfg, providers=["CPUExecutionProvider"]
    )
    tts = Kokoro.from_session(sess, str(HOME / "voices-v1.0.bin"))
    total = sum(n for n, _ in lines)
    audio = np.zeros(total * RATE, dtype=np.float32)
    lengths = []
    marks = []
    offset = 0
    for seconds, line in lines:
        limit = int((seconds - 0.22) * RATE)
        x, row = speak(tts, line, limit)
        marks.append(row)
        if not RATE // 5 < len(x) <= limit or np.max(np.abs(x)) < 0.01:
            raise ValueError("Check speech")
        x[:200] *= np.linspace(0, 1, 200)
        x[-400:] *= np.linspace(1, 0, 400)
        start = offset + LEAD
        audio[start : start + len(x)] = x
        offset += RATE * seconds
        lengths.append(len(x))
    with dest.open("xb") as f, wave.open(f, "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        out.writeframes(
            (audio * (30000 / np.max(np.abs(audio)))).astype("<i2").tobytes()
        )
    print(json.dumps({"samples": lengths, "marks": marks}))


if __name__ == "__main__":
    os.umask(0o077)
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    synthesise(json.load(sys.stdin), Path(sys.argv[1]), sys.argv[2])
