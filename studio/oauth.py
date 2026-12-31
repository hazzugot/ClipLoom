"""Interactive OAuth desktop client. No credentials in argv, log files, or editor."""

import base64
import hashlib
import http.server
import json
import re
import secrets
import time
import urllib.parse as url
import urllib.request as req


class NoRedirect(req.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
SCOPES = (
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube.upload",
)


class SignInError(ValueError):
    pass


def client(raw):
    try:
        v = raw["installed"]
        ident = v["client_id"]
        secret = v.get("client_secret", "")
        if re.fullmatch(
            r"[a-zA-Z0-9_-]{6,180}\.apps\.googleusercontent\.com", ident
        ) and re.fullmatch(r"[!-~]{0,512}", secret):
            return ident, secret
    except (KeyError, TypeError, AttributeError):
        pass
    raise SignInError(
        "Choose the Desktop app client JSON downloaded from Google Auth Platform."
    )


class Return(http.server.BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(4)

    def log_message(self, *args):
        pass

    def do_GET(self):
        server = self.server
        urlparts = url.urlsplit(self.path)
        values = url.parse_qs(urlparts.query, max_num_fields=24)
        expected = f"127.0.0.1:{server.server_port}"
        valid = (
            self.headers.get("Host") == expected
            and self.client_address[0] == "127.0.0.1"
            and not urlparts.netloc
            and not urlparts.scheme
            and urlparts.path == "/"
            and values.get("state") == [server.state]
            and values.get("iss", ["https://accounts.google.com"])
            == ["https://accounts.google.com"]
        )
        codes = values.get("code", [])
        if valid:
            server.code = (
                codes[0] if len(codes) == 1 and not values.get("error") else ""
            )
        body = (
            b"<title>Cliploom</title><h2>Return to Cliploom on this device.</h2><p>You can close this tab.</p>"
            if valid
            else b"Not a pending sign-in."
        )
        self.send_response(200 if valid else 400)
        self.send_header("Content-Type", "text/html; charset=UTF-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Callback(http.server.HTTPServer):
    def handle_error(self, *args):
        pass


def login(credentials, open_browser, opener=None, scopes=SCOPES):
    ident, secret = client(credentials)
    verifier = secrets.token_urlsafe(64)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest())
        .rstrip(b"=")
        .decode()
    )
    with Callback(("127.0.0.1", 0), Return) as callback:
        callback.code = None
        callback.state = secrets.token_urlsafe(32)
        callback.timeout = 1.0
        redirect = f"http://127.0.0.1:{callback.server_port}/"
        query = url.urlencode(
            {
                "response_type": "code",
                "client_id": ident,
                "redirect_uri": redirect,
                "scope": " ".join(scopes),
                "state": callback.state,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "prompt": "select_account",
                "access_type": "online",
            }
        )
        open_browser(AUTH + "?" + query)
        deadline = time.monotonic() + 600
        while callback.code is None and time.monotonic() < deadline:
            callback.handle_request()
        if not callback.code:
            raise SignInError(
                "Google sign-in was cancelled or expired. No video was sent."
            )
        form = {
            "code": callback.code,
            "client_id": ident,
            "code_verifier": verifier,
            "redirect_uri": redirect,
            "grant_type": "authorization_code",
        }
    if secret:
        form["client_secret"] = secret
    opener = opener or req.build_opener(req.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(
            req.Request(TOKEN, data=url.urlencode(form).encode()), timeout=30
        ) as response:
            data = json.loads(response.read(32768))
        if data.get("token_type", "").lower() != "bearer" or not set(scopes).issubset(
            data.get("scope", "").split()
        ):
            raise SignInError(
                "Google did not grant the requested YouTube access. Check the scope in Google Auth Platform."
            )
        return data["access_token"]
    except SignInError:
        raise
    except Exception:  # noqa: BLE001 - suppress credential-bearing provider exceptions
        raise SignInError(
            "Google did not complete the exchange. Check your Desktop client and test user."
        ) from None
