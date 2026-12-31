import hashlib
import json
import os
import re
from functools import lru_cache
from pathlib import Path

from PIL import ImageColor, ImageFont

ROOT = Path(__file__).resolve().parents[1]
STATE = (
    Path(os.getenv("CLIPLOOM_STATE") or Path.home() / "CliploomData")
    .expanduser()
    .resolve()
)
OUT = STATE / "outputs"


def digest(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def brand(b):
    if b != "play":
        raise ValueError("Unknown brand")
    cfg = json.loads((ROOT / f"assets/brands/{b}.json").read_text(encoding="utf-8"))
    if (STATE / "profile.json").is_file():
        profile = json.loads((STATE / "profile.json").read_text(encoding="utf-8"))
        cfg.update(name=profile["name"], accent=profile["accent"])
    return cfg


def key(s):
    if not isinstance(s, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,42}", s):
        raise ValueError("Invalid key")
    return s


@lru_cache(160)
def font(face, size, weight=650):
    f = ImageFont.truetype(str(ROOT / f"assets/fonts/{face}.ttf"), int(size))
    f.set_variation_by_axes(
        {
            "spacegrotesk": [min(700, weight)],
            "dmsans": [22, weight],
        }[face]
    )
    return f


def rgb(c):
    return ImageColor.getrgb(c) if isinstance(c, str) else tuple(c)


def blend(a, b, t):
    return tuple(round(x + (y - x) * max(0, min(1, t))) for x, y in zip(rgb(a), rgb(b)))


def clamp(t):
    return min(1, max(0, t))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)
