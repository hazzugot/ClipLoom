"""Single-user, origin-checked loopback studio."""

import http.client
import json
import re
import secrets
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from studio import desktop as d
from studio import social
from studio.common import ROOT, STATE, key
from studio.workshop import require, save

WEB = ROOT / "web"
TOKEN = secrets.token_urlsafe(24)
SESSIONS = {}
LOCK = threading.RLock()


def session(root):
    return SESSIONS.setdefault(root, social.Session(root))


def action(ident, req):
    op = req["action"]
    if ident == "new" and op == "create":
        return {"id": d.create(req)}
    root = d.folder(ident)
    if op in ("batch", "revise", "weekly", "sample", "voice"):
        return d.launch(ident, root, req)
    s = session(root)
    if op == "profile":
        require(
            not d.status(ident)["running"],
            "Wait for this export before changing settings",
        )
        save(root / "profile.json", d.profile(req), replace=True)
    elif op == "connect":
        s.connect(req)
    elif op == "choose":
        s.choose(req["org"])
    elif op == "link":
        s.link(req)
    elif op == "disconnect":
        s.disconnect()
    elif op == "lock":
        s.reset()
    elif op == "plan":
        return s.prepare(req)
    elif op == "send":
        require(req.get("confirm") is True, "Review the plan first.")
        return s.submit(req["token"])
    elif op == "queue":
        return s.sync()
    else:
        raise ValueError("Unknown action.")
    return s.state()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def target(self):
        self.connection.settimeout(120)
        prefix = "/" + TOKEN + "/"
        if self.headers.get("Host") != self.server.host or not self.path.startswith(
            prefix
        ):
            return None
        return urllib.parse.unquote(self.path[len(prefix) :])

    def headers_for(self, status, kind, length):
        self.send_response(status)
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(length))

    def send_json(self, value, status=200):
        raw = json.dumps(value).encode()
        self.headers_for(status, "application/json", len(raw))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        target = self.target()
        if target is None or self.headers.get("Origin") != "http://" + self.server.host:
            return self.send_error(403)
        op = None
        try:
            ident, route = target.split("/", 1)
            size = int(self.headers.get("Content-Length", 0))
            if (
                route == "import"
                and self.headers.get("Content-Type") == "application/octet-stream"
            ):
                label = urllib.parse.unquote(self.headers["X-File-Name"])
                return self.send_json(
                    d.ingest(d.folder(ident), self.rfile, size, label)
                )
            require(
                route == "action"
                and self.headers.get("Content-Type") == "application/json"
                and 0 < size <= 131072,
                "Invalid request.",
            )
            req = json.loads(self.rfile.read(size))
            op = req["action"]
            if ident == "app" and op == "quit":
                with LOCK:
                    require(
                        not d.WORKER.locked(),
                        "Wait for the current render or download to finish.",
                    )
                    for active in SESSIONS.values():
                        active.reset()
                    self.send_json({"closed": True})
                    self.server.shutdown()
                    return
            with LOCK:
                result = action(ident, req)
        except (
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            OSError,
            http.client.HTTPException,
            AttributeError,
        ) as e:
            if op == "send":
                msg = "Scheduling stopped. Some posts may already be queued. Check the planner and Buffer before trying again."
                if type(e) is ValueError:
                    msg = str(e)[:160] + " " + msg
            elif op == "connect":
                msg = "Could not connect. Check your Buffer API key, organisation, permissions or system keyring."
            elif type(e) is ValueError:
                msg = str(e)[:200]
            else:
                msg = "Could not complete the request. Check the input, connection and free disk space."
            return self.send_json({"error": msg}, 400)
        self.send_json(result)

    def do_GET(self):
        route = self.target()
        if route is None:
            return self.send_error(404)
        try:
            if route == "spaces":
                return self.send_json(d.spaces())
            if route in ("dmsans.ttf", "spacegrotesk.ttf"):
                path = ROOT / "assets" / "fonts" / route
            elif route in ("", "app.js", "style.css"):
                path = WEB / (route or "index.html")
            else:
                ident, rest = route.split("/", 1)
                root = d.folder(ident)
                if rest == "data":
                    return self.send_json(d.snapshot(ident, root, session(root)))
                if rest == "job":
                    return self.send_json(d.status(ident))
                mode, name = rest.split("/", 1)
                if mode == "in":
                    path = d.inbox_file(root, name)
                elif mode in ("film", "cover", "copy", "subtitles"):
                    base = root / "outputs" / key(name)
                    require((base / "project.json").is_file(), "Incomplete")
                    path = (
                        base
                        / {
                            "film": "film.mp4",
                            "cover": "cover.jpg",
                            "copy": "copy.txt",
                            "subtitles": "captions.srt",
                        }[mode]
                    )
                elif mode == "week":
                    path = root / "editions" / key(name) / "weekly.mp4"
                    require((path.parent / "details.json").is_file(), "Incomplete")
                else:
                    return self.send_error(404)
            require(path.is_file() and not path.is_symlink(), "Missing")
            kind = {
                ".html": "text/html; charset=utf-8",
                ".js": "text/javascript; charset=utf-8",
                ".css": "text/css",
                ".mp4": "video/mp4",
                ".srt": "text/plain; charset=utf-8",
                ".txt": "text/plain; charset=utf-8",
                ".jpg": "image/jpeg",
                ".ttf": "font/ttf",
            }[path.suffix.lower()]
            length = path.stat().st_size
            start, end = 0, length - 1
            partial = self.headers.get("Range")
            if partial:
                match = re.fullmatch(r"bytes=(\d+)-(\d*)", partial)
                if not match:
                    return self.send_error(416)
                start = int(match[1])
                end = min(end, int(match[2] or end))
                if not 0 <= start <= end:
                    return self.send_error(416)
            count = end - start + 1
            with path.open("rb") as stream:
                self.headers_for(206 if partial else 200, kind, count)
                if partial:
                    self.send_header("Content-Range", f"bytes {start}-{end}/{length}")
                self.send_header("Accept-Ranges", "bytes")
                self.end_headers()
                stream.seek(start)
                while count and (block := stream.read(min(262144, count))):
                    self.wfile.write(block)
                    count -= len(block)
        except (ConnectionError, TimeoutError):
            pass
        except (ValueError, OSError):
            self.send_error(404)


def serve(browser=True):
    STATE.mkdir(exist_ok=True, parents=True)
    # A desktop shortcut can be clicked again to open the running local app.
    import os

    control = STATE / ".cliploom-session"
    if browser and control.is_file() and not control.is_symlink():
        try:
            value = control.read_text()
            match = re.fullmatch(r"http://127[.]0[.]0[.]1:(\d+)/([\w-]{32})/", value)
            if match:
                probe = http.client.HTTPConnection(
                    "127.0.0.1", int(match[1]), timeout=1
                )
                probe.request("GET", "/" + match[2] + "/spaces")
                ok = probe.getresponse().status == 200
                probe.close()
                if ok:
                    webbrowser.open(value)
                    return
        except (OSError, ValueError, http.client.HTTPException):
            pass
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.host = "127.0.0.1:" + str(server.server_port)
        address = "http://" + server.host + "/" + TOKEN + "/"
        print("Data folder", STATE, flush=True)
        print(address, flush=True)
        if browser:
            import tempfile

            with tempfile.NamedTemporaryFile(mode="w", dir=STATE, delete=False) as f:
                f.write(address)
            os.replace(f.name, control)
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Editor closed")
        finally:
            if browser and control.exists() and control.read_text() == address:
                control.unlink()
