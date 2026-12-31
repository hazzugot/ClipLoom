#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh start.sh check
.venv/bin/python - <<'PY'
from pathlib import Path
here=Path.cwd()
if any(c in str(here) for c in '\n\r`$"\\%'):
    raise SystemExit("Move Cliploom to a simpler folder name first.")
folder=Path.home()/".local/share/applications"
folder.mkdir(parents=True,exist_ok=True)
for label,arg in [('Cliploom',''),('Cliploom Buffer','buffer')]:
    p=folder/(label.replace(" ","-").lower()+".desktop")
    if p.exists() and 'X-Cliploom=true' not in p.read_text():
        raise SystemExit(f"Refusing to replace {p}")
    launcher="Buffer.sh" if arg else "start.sh"
    p.write_text(f"""[Desktop Entry]
Type=Application
Name={label}
Exec=/bin/sh "{here}/{launcher}"
Terminal=true
Icon=video-x-generic
Categories=AudioVideo;Video;
X-Cliploom=true
""")
    print("Added",label)
PY
