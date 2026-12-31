"""Single-user loopback editor. No credentials or publisher commands."""

import datetime as dt
import json
import re
import secrets
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from studio import autocut, showcase
from studio.common import OUT, ROOT, STATE, brand, key
from studio.weekly import window
from studio.workshop import EDITIONS, INBOX, edition, read, recording, render, require

WEB = ROOT / "web"
TOKEN = secrets.token_urlsafe(24)
lock = threading.Lock()
job = {"status": "Ready", "running": False}


def snapshot():
    views = []
    for p in sorted((STATE / "views").glob("*.json"))[-30:]:
        counts = read(p).values()
        views.append(
            [
                p.stem,
                sum(int(v) for v in counts) if counts and None not in counts else None,
                len(counts),
            ]
        )
    return {
        "brand": brand("play")["name"],
        "inbox": str(INBOX),
        "files": sorted(
            p.name
            for p in INBOX.iterdir()
            if p.is_file() and not p.is_symlink() and p.suffix.lower() == ".mp4"
        ),
        "templates": {
            p.stem: read(p) for p in sorted((ROOT / "examples").glob("*.json"))
        },
        "monday": str(window(str(dt.datetime.now(dt.UTC).date()))[0]),
        "cuts": {p.parent.name: read(p) for p in sorted(OUT.glob("*/project.json"))},
        "editions": {
            p.parent.name: read(p) for p in sorted(EDITIONS.glob("*/details.json"))
        },
        "views": views,
        "voice": (STATE / "voice/timed.onnx").is_file(),
        "job": dict(job),
    }


def run(payload):
    try:
        if payload["action"] == "batch":
            autocut.batch(bool(payload.get("voice")))
            name = "mailbox batch"
        elif payload["action"] == "sample":
            name = showcase.demo(bool(payload.get("voice")))
        elif payload["action"] == "render":
            name = render(payload["project"], payload["file"])
        else:
            name = edition(
                "play",
                dt.date.fromisoformat(payload["week"]),
                payload["names"],
                preview=True,
            ).name
        job["status"] = "Finished " + name + " · Open Review"
    except Exception as e:  # noqa: BLE001 - report worker failures at the UI boundary
        job["status"] = "Stopped · " + str(e)[:240]
    finally:
        job["running"] = False
        lock.release()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def target(self):
        self.connection.settimeout(30)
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
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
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
        if (
            self.target() != "jobs"
            or self.headers.get("Origin") != "http://" + self.server.host
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.send_error(403)
        try:
            n = int(self.headers.get("Content-Length", 0))
            require(0 < n < 32768, "Invalid job size")
            payload = json.loads(self.rfile.read(n))
            require(
                payload["action"]
                in ("render", "preview", "batch", "sample", "analyse"),
                "Unknown job",
            )
        except (TypeError, ValueError, KeyError, OSError):
            return self.send_error(400)
        if not lock.acquire(False):
            return self.send_json({"status": "Busy"}, 409)
        if payload["action"] == "analyse":
            try:
                starts = autocut.analyse(payload["file"])
                return self.send_json({"starts": starts})
            except (TypeError, ValueError, KeyError, OSError):
                return self.send_json(
                    {
                        "status": "Check that this is a readable MP4 from 24 seconds to two hours."
                    },
                    400,
                )
            finally:
                lock.release()
        job.update(status="Rendering locally…", running=True)
        threading.Thread(target=run, args=(payload,)).start()
        self.send_json(job, 202)

    def do_GET(self):
        route = self.target()
        if route is None:
            return self.send_error(404)
        try:
            if route == "data":
                return self.send_json(snapshot())
            if route == "job":
                return self.send_json(dict(job))
            if route in ("", "app.js", "style.css"):
                path = WEB / (route or "index.html")
            elif route.startswith("in/"):
                path = recording(route[3:])
            elif route.startswith("film/"):
                path = OUT / key(route[5:]) / "film.mp4"
                require((path.parent / "project.json").is_file(), "Incomplete")
            elif route.startswith("week/"):
                path = EDITIONS / key(route[5:]) / "weekly.mp4"
                require((path.parent / "details.json").is_file(), "Incomplete")
            else:
                return self.send_error(404)
            require(path.is_file() and not path.is_symlink(), "Missing")
            kind = {
                ".html": "text/html; charset=utf-8",
                ".js": "text/javascript; charset=utf-8",
                ".css": "text/css",
                ".mp4": "video/mp4",
            }[path.suffix]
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
    INBOX.mkdir(exist_ok=True, parents=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.host = "127.0.0.1:" + str(server.server_port)
        address = "http://" + server.host + "/" + TOKEN + "/"
        print("Recording inbox", INBOX, flush=True)
        print(address, flush=True)
        if browser:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Editor closed")
