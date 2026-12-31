"""Optional offline voice. No model files are included in the repository."""

import os
import subprocess
import tempfile
import urllib.request
import venv
from pathlib import Path

from studio.common import ROOT, digest
from studio.george import HOME, MODEL, PACK, TIMED

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"


def checked(name, expected, write):
    path = HOME / name
    if path.exists():
        if digest(path) != expected:
            raise ValueError(f"Unexpected file at {path}. Move it aside and retry.")
        return path
    print("Preparing", name, flush=True)
    with tempfile.NamedTemporaryFile(dir=HOME, delete=False) as temp:
        dest = Path(temp.name)
    try:
        with dest.open("wb") as out:
            write(out)
        if digest(dest) != expected:
            raise ValueError("File checksum mismatch. Installation stopped.")
        dest.replace(path)
        return path
    finally:
        dest.unlink(missing_ok=True)


def download(name, expected):
    def fetch(out):
        with urllib.request.urlopen(BASE + name, timeout=90) as response:
            if not response.geturl().startswith("https://"):
                raise ValueError("HTTPS required")
            total = 0
            while block := response.read(1048576):
                total += len(block)
                if total > 400000000:
                    raise ValueError("Unexpected download size")
                out.write(block)

    return checked(name, expected, fetch)


def install():
    HOME.mkdir(parents=True, exist_ok=True)
    venv.create(HOME, with_pip=True)
    python = HOME / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    subprocess.run(
        [
            str(python),
            "-m",
            "pip",
            "install",
            "-r",
            str(ROOT / "voice-requirements.txt"),
        ],
        check=True,
    )
    source = download("kokoro-v1.0.onnx", MODEL)
    download("voices-v1.0.bin", PACK)

    def add_timing(out):
        # Version-specific ONNX graph edit. Expose the existing duration vector as a second output.
        extra = bytes.fromhex(
            "0a2e0a182f656e636f6465722f4761746865725f6f75747075745f3012086475726174696f6e22084964656e7469747962140a086475726174696f6e12080a06080712020a00"
        )
        with source.open("rb") as src:
            out.write(src.read(19))
            src.read(5)
            out.write(bytes.fromhex("8df69c9b01"))
            remaining = 325532359
            while remaining:
                chunk = src.read(min(remaining, 1048576))
                if not chunk:
                    raise ValueError("Truncated model")
                out.write(chunk)
                remaining -= len(chunk)
            out.write(extra)
            out.write(src.read())

    checked("timed.onnx", TIMED, add_timing)
    print("George voice files verified.")
