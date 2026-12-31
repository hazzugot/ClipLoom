"""One Buffer session per workspace. Keep credentials out of project and response data."""

import datetime as dt
import hashlib
import secrets
import sys
import time

from studio import buffer as b
from studio.workshop import read, require, save


def vault():
    if sys.platform == "win32":
        from keyring.backends.Windows import WinVaultKeyring

        return WinVaultKeyring()
    if sys.platform == "linux":
        from keyring.backends.SecretService import Keyring

        return Keyring()
    raise ValueError("No supported credential store")


def credential(root, op, value=None):
    identity = hashlib.sha256(str(root.resolve()).encode()).hexdigest()
    try:
        store = vault()
        if op == "save":
            store.set_password("Cliploom Buffer", identity, value)
        elif op == "load":
            return store.get_password("Cliploom Buffer", identity)
        elif (
            op == "delete"
            and store.get_password("Cliploom Buffer", identity) is not None
        ):
            store.delete_password("Cliploom Buffer", identity)
    except Exception:  # noqa: BLE001 - never pass backend credential details to the browser
        raise ValueError(
            "Could not use the system keyring. Unlock it or use a session key."
        ) from None
    return None


def public(c):
    return {k: c[k] for k in ("name", "id", "service")}


def account_rows(api, org):
    values = api.query(b.CHANNELS, {"input": {"organizationId": org["id"]}})["channels"]
    return [
        c
        for c in values
        if c["organizationId"] == org["id"] and c["service"] in b.SERVICES
    ]


def saved(root):
    path = root / "destinations.json"
    return read(path) if path.exists() else {"selected": [], "remember": False}


def checks(flags, channels):
    needed = {"ai"}
    for c in channels:
        if c["service"] == "youtube":
            needed.add("kids")
        if c["service"] == "tiktok":
            needed.update(("own", "sponsor"))
    require(
        all(type(flags.get(k)) is bool for k in needed),
        "Choose the audience and disclosure settings first.",
    )
    return {
        k: flags[k] if k in needed else False for k in ("ai", "own", "sponsor", "kids")
    }


class Session:
    def __init__(self, root):
        self.root = root
        self.reset()

    def reset(self):
        self.api = None
        self.org = None
        self.orgs = []
        self.choices = []
        self.pending = None

    def state(self):
        cfg = saved(self.root)
        return {
            **cfg,
            "active": bool(
                self.api
                and self.org
                and cfg.get("org") == self.org["id"]
                and all(
                    v in [public(c) for c in self.choices if b.eligible(c)]
                    for v in cfg["selected"]
                )
            ),
            "orgs": [{"id": o["id"], "name": o["name"]} for o in self.orgs],
            "current": self.org["id"] if self.org else None,
            "choices": [{**public(c), "eligible": b.eligible(c)} for c in self.choices],
        }

    def choose(self, ident):
        self.pending = None
        org = next((o for o in self.orgs if o["id"] == ident), None)
        require(org, "Select a Buffer organisation.")
        rows = account_rows(self.api, org)
        self.org = org
        self.choices = rows

    def connect(self, req):
        secret = (
            credential(self.root, "load")
            if req.get("unlock")
            else req["secret"].strip()
        )
        require(secret, "Enter your Buffer key or reconnect with a new key.")
        api = b.Buffer(secret)
        orgs = api.query(b.ACCOUNT)["account"]["organizations"]
        require(orgs, "Your key has no workspaces. Check Buffer access.")
        self.reset()
        self.api = api
        self.orgs = orgs
        self.choose(
            next(
                (o["id"] for o in orgs if o["id"] == saved(self.root).get("org")),
                orgs[0]["id"],
            )
        )

    def lookup(self, ids):
        require(self.org and self.api, "Connect Buffer for this session first.")
        targets = [c for c in self.choices if c["id"] in ids and b.eligible(c)]
        require(
            targets and len(targets) == len(ids),
            "Select connected accounts that allow automatic publishing.",
        )
        return targets

    def link(self, req):
        self.pending = None
        rows = self.lookup(req["ids"])
        remember = req.get("remember") is True
        if remember:
            credential(self.root, "save", self.api.secret)
        elif saved(self.root)["remember"]:
            credential(self.root, "delete")
        save(
            self.root / "destinations.json",
            {
                "org": self.org["id"],
                "organization": self.org["name"],
                "remember": remember,
                "selected": [public(c) for c in rows],
            },
            replace=True,
        )

    def disconnect(self):
        self.reset()
        if saved(self.root)["remember"]:
            credential(self.root, "delete")
        (self.root / "destinations.json").unlink(missing_ok=True)

    def targets(self, ids):
        cfg = saved(self.root)
        targets = self.lookup(ids)
        require(
            cfg.get("org") == self.org["id"]
            and all(public(c) in cfg["selected"] for c in targets),
            "Account selection changed. Save your accounts again.",
        )
        return targets

    def prepare(self, req):
        self.pending = None
        live = req.get("live") is True
        if live:
            channels = self.targets(req["ids"])
        else:
            channels = [
                {"id": s, "service": s, "name": "Preview only"}
                for s in b.SERVICES
                if s in req["ids"]
            ]
        flags = checks(req["flags"], channels)
        start = b.utc(req["start"])
        require(
            start > dt.datetime.now(dt.UTC) + dt.timedelta(minutes=15),
            "Choose a time more than 15 minutes from now.",
        )
        require(type(req["hours"]) is int, "Choose the number of hours between posts.")
        plan = b.build(
            req["names"],
            channels,
            start,
            req["hours"],
            flags,
            live,
            out=self.root / "outputs",
        )
        for row in plan:
            if row["channel"]["service"] == "youtube":
                category = req.get("category", "20")
                require(
                    category in ("20", "22", "24", "26", "27", "28"),
                    "Choose a YouTube category.",
                )
                row["post"]["metadata"]["youtube"]["categoryId"] = category
            text = req.get("copies", {}).get(row["film"], {}).get(row["channel"]["id"])
            if text is not None:
                require(
                    isinstance(text, str)
                    and 0 < len(text.strip()) <= 2200
                    and all(ch.isprintable() or ch == "\n" for ch in text),
                    "Check your caption and remove special formatting.",
                )
                row["post"]["text"] = text.strip()
        token = None
        if live:
            token = secrets.token_urlsafe(24)
            self.pending = (token, time.monotonic() + 600, plan)
        return {
            "token": token,
            "rows": [
                {"film": r["film"], "account": public(r["channel"]), "post": r["post"]}
                for r in plan
            ],
        }

    def submit(self, token):
        pending = self.pending
        self.pending = None
        require(
            pending
            and token
            and secrets.compare_digest(pending[0], token)
            and time.monotonic() < pending[1],
            "Review this schedule again before sending.",
        )
        plan = pending[2]
        self.targets(list({r["channel"]["id"] for r in plan}))
        b.send(
            self.api,
            self.org,
            plan,
            out=self.root / "outputs",
            workspace=self.root.name,
        )
        return {"count": len(plan)}

    def sync(self):
        targets = self.targets([c["id"] for c in saved(self.root)["selected"]])
        queue = self.api.query(
            b.QUEUE,
            {
                "input": {
                    "organizationId": self.org["id"],
                    "filter": {
                        "channelIds": [c["id"] for c in targets],
                        "status": ["scheduled", "sending", "needs_approval", "draft"],
                    },
                }
            },
        )["posts"]
        accounts = {c["id"]: public(c) for c in targets}
        return {
            "items": [
                {**e["node"], "account": accounts[e["node"]["channelId"]]}
                for e in queue["edges"]
                if e["node"]["channelId"] in accounts
            ],
            "more": queue["pageInfo"]["hasNextPage"],
        }


def history(root):
    rows = []
    for path in b.LOG.glob("*/attempt.json"):
        data = read(path)
        if data.get("workspace") != root.name:
            continue
        result = path.with_name("receipt.json")
        rows.append(
            {
                "film": data["film"],
                "account": data["account"],
                "service": data["service"],
                "due": data["payload"]["dueAt"],
                "id": read(result)["id"] if result.exists() else None,
            }
        )
    return sorted(rows, key=lambda r: r["due"], reverse=True)
