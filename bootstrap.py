"""Fetch a pinned uv executable when a Linux desktop has no Python 3.13."""

import hashlib
import os
import platform
import urllib.request
import zipfile
from pathlib import Path

URL = "https://files.pythonhosted.org/packages/82/2e/71128f4d8235d7d82560f0c9ab305f26880a2122e4402f464dff7aae14f1/uv-0.14.0-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl"
SHA = "db600d1278ae358b79cad74f956e1e147a9d234303dbf67c2749bb9f0446bb66"

if __name__ == "__main__":
    if platform.machine() != "x86_64" or platform.system() != "Linux":
        raise SystemExit("Use Python 3.13 manually on this platform.")
    dest = Path(".runtime")
    dest.mkdir(exist_ok=True, mode=0o700)
    wheel = dest / "uv.whl"
    with urllib.request.urlopen(URL, timeout=120) as response:
        data = response.read(50000000)
    if hashlib.sha256(data).hexdigest() != SHA:
        raise SystemExit("Python bootstrap checksum failed")
    wheel.write_bytes(data)
    with zipfile.ZipFile(wheel) as z:
        [name] = [x for x in z.namelist() if x.endswith("/scripts/uv")]
        target = dest / "uv.tmp"
        target.write_bytes(z.read(name))
        target.chmod(0o700)
        os.replace(target, dest / "uv")
    wheel.unlink()
