"""Buffer API and scheduler shared by the desktop review and terminal clients."""

import base64
import datetime as dt
import getpass
import hashlib
import http.client
import json
import sys

from studio.common import OUT, STATE
from studio.workshop import cut, read, require, save

SERVICES = ("instagram", "facebook", "tiktok", "youtube")
LOG = STATE / "buffer"
ACCOUNT = (
    """query { account { organizations { id name limits { scheduledPosts } } } }"""
)
CHANNELS = """query ListChannels($input:ChannelsInput!){channels(input:$input){
 id organizationId name service type isLocked isDisconnected isQueuePaused allowedActions }}"""
QUEUE = """query CheckQueue($input:PostsInput!){posts(input:$input,first:50){
 pageInfo {hasNextPage} edges {node {id channelId status dueAt text}} }}"""
CREATE = """mutation Schedule($input:CreatePostInput!){createPost(input:$input){
 __typename ... on PostActionSuccess {post {id channelId status dueAt}}
 ... on MutationError {message} }}"""
POST = """query Receipt($input:PostInput!){post(input:$input){
 id channelId status dueAt schedulingType text assets {id mimeType} }}"""


class Buffer:
    def __init__(self, secret):
        require(
            secret and secret.isascii() and secret.isprintable() and " " not in secret,
            "Check the API key",
        )
        self.secret = secret

    def request(self, body, headers, upload=False):
        host = "uploads.buffer.com" if upload else "api.buffer.com"
        conn = http.client.HTTPSConnection(host, timeout=180)
        try:
            conn.request(
                "POST",
                "/uploads" if upload else "/",
                body,
                {"Authorization": "Bearer " + self.secret, **headers},
            )
            res = conn.getresponse()
            require(
                res.status == (201 if upload else 200),
                f"Buffer HTTP {res.status}. Check access and the queue before continuing.",
            )
            return json.loads(res.read(2000000))
        finally:
            conn.close()

    def query(self, query, variables=None):
        result = self.request(
            json.dumps({"query": query, "variables": variables or {}}).encode(),
            {"Content-Type": "application/json"},
        )
        require(
            not result.get("errors") and result.get("data"),
            "Buffer query failed. Check scopes, posting permissions and queue.",
        )
        return result["data"]

    def upload(self, org, content):
        def encode(s):
            return base64.b64encode(s.encode()).decode()

        asset = self.request(
            content,
            {
                "Tus-Resumable": "1.0.0",
                "Content-Type": "application/offset+octet-stream",
                "Upload-Length": str(len(content)),
                "Upload-Metadata": "filename "
                + encode("gameplay.mp4")
                + ",organizationId "
                + encode(org),
            },
            True,
        )
        require(
            asset["type"] == "video"
            and asset["status"] == "ready"
            and asset["size"] == len(content)
            and asset["id"],
            "Asset not confirmed ready. Check Buffer.",
        )
        return asset["id"]


def utc(value):
    time = dt.datetime.fromisoformat(value)
    require(time.tzinfo is not None, "Supply UTC using Z or a numeric offset")
    return time.astimezone(dt.UTC)


def eligible(c):
    return (
        c["service"] in SERVICES
        and all(c[k] is False for k in ("isLocked", "isDisconnected", "isQueuePaused"))
        and "scheduleUpdates" in c["allowedActions"]
        and not (c["service"] == "instagram" and c["type"] == "profile")
        and not (c["service"] == "facebook" and c["type"] != "page")
    )


def metadata(service, title, flags):
    ai = flags["ai"]
    values = {
        "instagram": {"type": "reel", "shouldShareToFeed": False, "isAiGenerated": ai},
        "facebook": {"type": "reel"},
        "tiktok": {
            "isAiGenerated": ai,
            "isBrandOrganic": flags["own"],
            "isBrandedContent": flags["sponsor"],
        },
        "youtube": {
            "type": "short",
            "title": title,
            "privacy": "public",
            "madeForKids": flags["kids"],
            "categoryId": "20",
            "isAiGenerated": ai,
        },
    }
    return {service: values[service]}


def build(names, channels, start, hours, flags, live=False, *, out=None):
    out = out or OUT
    require(
        1 <= len(names) <= 10 and 1 <= hours <= 720,
        "Select 1–10 videos with a spacing of 1–720 hours.",
    )
    require(
        channels and len({c["id"] for c in channels}) == len(channels),
        "Choose distinct channels",
    )
    require(
        len({name.rsplit("-r", 1)[0] for name in names}) == len(names),
        "Choose one revision per story",
    )
    result = []
    for i, name in enumerate(names):
        info = cut(name, out=out)
        path = out / name
        spec = read(path / "spec.json")
        if live:
            require(
                not name.startswith("demo-")
                and not spec.get("sample")
                and spec["width"] >= 720,
                "Use your own recording at 720p or 1080p",
            )
        require(
            (path / "film.mp4").stat().st_size <= 100 * 1024 * 1024,
            "Export a smaller cut under 100 MiB.",
        )
        due = start + dt.timedelta(hours=hours * i)
        for chan in channels:
            service = chan["service"]
            profile = spec["social_copy"][
                dict(
                    zip(
                        SERVICES,
                        (
                            "Instagram Reels",
                            "Facebook Reels",
                            "TikTok",
                            "YouTube Shorts",
                        ),
                        strict=True,
                    )
                )[service]
            ]
            text = (
                profile["caption"]
                + "\n\n"
                + " ".join("#" + t for t in profile["hashtags"])
            )
            if service in ("facebook", "instagram"):
                text = info["title"] + "\n\n" + text
            require(len(text) <= 2200, "Shorten this caption and tags")
            post = {
                "channelId": chan["id"],
                "text": text,
                "mode": "customScheduled",
                "dueAt": due.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                "schedulingType": "automatic",
                "aiAssisted": True,
                "saveToDraft": False,
                "metadata": metadata(service, info["title"], flags),
            }
            result.append(
                {"film": name, "sha": info["hash"], "channel": chan, "post": post}
            )
    require(len({r["sha"] for r in result}) == len(names), "Repeated video")
    return result


def marker(row):
    token = hashlib.sha256(
        (row["sha"] + "|" + row["channel"]["id"]).encode()
    ).hexdigest()
    return LOG / token


def preflight(api, org, plan, *, out=None):
    require(
        plan
        and min(utc(r["post"]["dueAt"]) for r in plan)
        > dt.datetime.now(dt.UTC) + dt.timedelta(minutes=15),
        "Allow over 15 minutes before the first post.",
    )
    require(
        all(not (marker(r) / "attempt.json").exists() for r in plan),
        "Already attempted. Inspect Buffer and the local receipts.",
    )
    channels = api.query(CHANNELS, {"input": {"organizationId": org["id"]}})["channels"]
    for ident in dict.fromkeys(r["channel"]["id"] for r in plan):
        rows = [r for r in plan if r["channel"]["id"] == ident]
        channel = rows[0]["channel"]
        require(
            channel in channels
            and channel["organizationId"] == org["id"]
            and eligible(channel),
            "Channel changed or cannot publish automatically",
        )
        current = api.query(
            QUEUE,
            {
                "input": {
                    "organizationId": org["id"],
                    "filter": {
                        "channelIds": [ident],
                        "status": ["scheduled", "sending", "needs_approval", "draft"],
                    },
                }
            },
        )["posts"]
        require(
            not current["pageInfo"]["hasNextPage"],
            "Too many pending items to check safely.",
        )
        items = [e["node"] for e in current["edges"]]
        limit = org["limits"]["scheduledPosts"]
        require(
            limit is None
            or sum(item["status"] == "scheduled" for item in items) + len(rows)
            <= limit,
            "Insufficient Buffer queue space.",
        )
        for row in rows:
            post = row["post"]
            require(
                not any(
                    (i["dueAt"] and utc(i["dueAt"]) == utc(post["dueAt"]))
                    or (i["text"] or "").strip() == post["text"].strip()
                    for i in items
                ),
                "Existing caption or time in Buffer. Review the queue first.",
            )
    for row in plan:
        require(cut(row["film"], out=out)["hash"] == row["sha"], "Changed cut")


def send(api, org, plan, *, out=None, workspace=None):
    out = out or OUT
    preflight(api, org, plan, out=out)
    assets = {}
    for row in plan:
        sha = row["sha"]
        folder = marker(row)
        if sha not in assets:
            content = (out / row["film"] / "film.mp4").read_bytes()
            require(hashlib.sha256(content).hexdigest() == sha, "Changed film")
            assets[sha] = api.upload(org["id"], content)
        post = {**row["post"], "assets": [{"video": {"id": assets[sha]}}]}
        require(
            utc(post["dueAt"]) > dt.datetime.now(dt.UTC) + dt.timedelta(minutes=5),
            "Too close to the requested time. Inspect the queue.",
        )
        save(
            folder / "attempt.json",
            {
                "film": row["film"],
                "sha256": sha,
                "payload": post,
                "workspace": workspace,
                "service": row["channel"]["service"],
                "account": row["channel"].get("name", ""),
            },
        )
        res = api.query(CREATE, {"input": post})["createPost"]
        require(
            res["__typename"] == "PostActionSuccess",
            "Buffer did not confirm scheduling. Inspect the queue.",
        )
        ack = res["post"]
        save(folder / "remote.json", ack)
        seen = api.query(POST, {"input": {"id": ack["id"]}})["post"]
        require(
            all(
                r["channelId"] == post["channelId"]
                and r["status"] == "scheduled"
                and utc(r["dueAt"]) == utc(post["dueAt"])
                for r in (ack, seen)
            )
            and seen["id"] == ack["id"]
            and seen["schedulingType"] == "automatic"
            and seen["text"].strip() == post["text"].strip()
            and len(seen["assets"]) == 1
            and seen["assets"][0]["id"] == assets[sha]
            and seen["assets"][0]["mimeType"].startswith("video/"),
            "Unconfirmed receipt. Inspect Buffer before doing anything else.",
        )
        save(folder / "receipt.json", seen)
        print(
            "Confirmed",
            row["film"],
            row["channel"]["service"],
            ack["id"],
            post["dueAt"],
        )


def pick(items, label, multiple=True):
    require(items, "No eligible items. Check your rendered cuts and Buffer channels.")
    for i, v in enumerate(items, 1):
        print(i, label(v))
    indexes = [
        int(s)
        for s in input(
            "Numbers in order, separated by spaces: " if multiple else "Number: "
        ).split()
    ]
    require(
        indexes
        and len(set(indexes)) == len(indexes)
        and all(1 <= i <= len(items) for i in indexes)
        and (multiple or len(indexes) == 1),
        "Invalid selection",
    )
    return [items[i - 1] for i in indexes]


def question(prompt):
    answer = input(prompt + " [yes/no] ").strip().lower()
    require(answer in ("yes", "no"), "Please answer yes or no.")
    return answer == "yes"


def wizard():
    print(
        "Cliploom · Buffer scheduling\nPress Enter for an offline preview. Type CONNECT to read your Buffer channels."
    )
    live = input("> ").strip() == "CONNECT"
    names = pick(
        [
            p.parent.name
            for p in sorted(OUT.glob("*/project.json"))
            if not live or not p.parent.name.startswith("demo-")
        ],
        lambda name: name + " · " + read(OUT / name / "spec.json")["title"],
    )
    api = None
    if live:
        require(sys.stdin.isatty(), "Use an interactive terminal")
        api = Buffer(
            getpass.getpass("Buffer API key (hidden, this session only): ").strip()
        )
        org = pick(
            api.query(ACCOUNT)["account"]["organizations"],
            lambda o: o["name"] + " / " + o["id"],
            False,
        )[0]
        available = [
            c
            for c in api.query(CHANNELS, {"input": {"organizationId": org["id"]}})[
                "channels"
            ]
            if eligible(c)
        ]
    else:
        available = [{"service": s, "name": "Example only", "id": s} for s in SERVICES]
    channels = pick(available, lambda c: f"{c['service']} / {c['name']} / {c['id']}")
    services = {c["service"] for c in channels}
    start = utc(input("First post in UTC e.g. 2030-01-21T18:00Z: ").strip())
    spacing = (
        int(input("Hours between videos [24]: ") or "24") if len(names) > 1 else 24
    )
    flags = {
        "ai": question("Disclose AI-generated content?"),
        "kids": "youtube" in services
        and question("Is this batch made for kids on YouTube?"),
        "own": "tiktok" in services
        and question("Promotes your own brand or game on TikTok?"),
        "sponsor": "tiktok" in services
        and question("Paid third-party promotion on TikTok?"),
    }
    plan = build(names, channels, start, spacing, flags, live)
    for row in plan:
        target = row["channel"]
        post = row["post"]
        print(
            "\n", post["dueAt"], target["service"], ascii(target["name"]), target["id"]
        )
        print(row["film"], "·", row["sha"][:12])
        print(post["text"])
        print(json.dumps(post["metadata"], ensure_ascii=False))
    print(len(plan), "automatic public posts in this plan.")
    if not api:
        print("Offline preview. No requests made.")
        return
    print(
        "Check all videos, times, captions, account names and disclosures. These are real public posts."
    )
    confirmation = f"SCHEDULE {len(plan)}"
    require(
        input(f"Type {confirmation} to upload and schedule, otherwise press Enter: ")
        == confirmation,
        "Cancelled before upload",
    )
    try:
        send(api, org, plan)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        http.client.HTTPException,
        FileExistsError,
    ) as exc:
        print(
            "Stopped. Earlier posts may be scheduled. Check Buffer and",
            LOG,
            "before retrying.",
        )
        raise ValueError(
            str(exc)
            if isinstance(exc, ValueError)
            else "Could not verify all responses."
        ) from None
