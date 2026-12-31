#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
sh start.sh check
.venv/bin/python - <<'PY'
from pathlib import Path
import shutil, time
here=Path.cwd()
if any(c in str(here) for c in '\n\r`$"\\%'):
    raise SystemExit("Move Cliploom to a simpler folder name first.")
folder=Path.home()/".local/share/applications"
folder.mkdir(parents=True,exist_ok=True)
p=folder/"cliploom.desktop"
old=folder/"cliploom-buffer.desktop"
backup=Path.home()/".local/share/cliploom-previous"/str(time.time_ns())
if p.exists() and "X-Cliploom=true" not in p.read_text():
    raise SystemExit("An unrelated launcher already has this name. Use sh start.sh instead.")
for item in (p,old):
    if item.exists() and not item.is_symlink() and 'X-Cliploom=true' in item.read_text():
        backup.mkdir(parents=True,exist_ok=True)
        shutil.copy2(item,backup/item.name)
if p.is_symlink():raise SystemExit("Use sh start.sh instead of replacing a linked launcher.")
p.write_text(f"""[Desktop Entry]
Type=Application
Name=Cliploom
Comment=Create videos and manage social accounts
Exec="{here}/.venv/bin/python" -m studio desk
Path={here}
Terminal=false
Icon={here}/assets/cliploom.svg
Categories=AudioVideo;Video;
X-Cliploom=true
""")
if (backup/old.name).is_file():old.rename(backup/"retired-buffer.desktop")
print("Open Cliploom from your app menu.")
PY
