"""Optional YouTube integration. The web editor cannot upload or approve."""

import datetime as dt
import getpass
import http.client
import json
import os
import re
import secrets
import urllib.parse
import webbrowser
from pathlib import Path

from studio import oauth, weekly
from studio.common import STATE, digest
from studio.workshop import EDITIONS, cut, edition, read, require, save

REGISTER = STATE / "published"
UTC = dt.UTC


def track(name, video, channel):
    require(
        re.fullmatch(r"UC[\w-]{22}", channel, re.ASCII)
        and re.fullmatch(r"[\w-]{11}", video, re.ASCII),
        "Use a channel ID and an 11-character video ID",
    )
    require(not name.startswith("demo-"), "Demo excluded")
    item = cut(name)
    for row in registry():
        require(
            row["film"] != name
            and row["hash"] != item["hash"]
            and row["channel"] == channel,
            "One channel per workspace. Check duplicate film.",
        )
    save(REGISTER / (video + ".json"), dict(item, video=video, channel=channel))


def registry():
    return [read(p) for p in sorted(REGISTER.glob("*.json"))]


def get_api(route, params, headers):
    conn = http.client.HTTPSConnection("www.googleapis.com", timeout=30)
    try:
        conn.request(
            "GET",
            "/youtube/v3/" + route + "?" + urllib.parse.urlencode(params),
            headers=headers,
        )
        r = conn.getresponse()
        require(
            r.status == 200,
            f"YouTube read failed (HTTP {r.status}). Check access and quota.",
        )
        return json.loads(r.read(4000000))["items"]
    finally:
        conn.close()


def verify(rows, headers):
    results = []
    for i in range(0, len(rows), 50):
        group = rows[i : i + 50]
        videos = get_api(
            "videos",
            {
                "part": "snippet,status,statistics,contentDetails",
                "id": ",".join(r["video"] for r in group),
            },
            headers,
        )
        found = {v["id"]: v for v in videos}
        for row in group:
            v = found.get(row["video"])
            if not v or v["status"]["privacyStatus"] != "public":
                print("Excluded missing or non-public item", row["film"])
                continue
            require(
                v["snippet"]["channelId"] == row["channel"],
                "Source belongs to a different channel",
            )
            require(
                v["contentDetails"]["duration"] in ("PT24S", "PT25S"),
                "Check the linked Short duration",
            )
            require(cut(row["film"])["hash"] == row["hash"], "Local source changed")
            results.append(
                dict(
                    row,
                    published=v["snippet"]["publishedAt"],
                    views=v["statistics"].get("viewCount"),
                )
            )
    return sorted(results, key=lambda x: x["published"])


def select(rows, monday):
    return [
        r
        for r in rows
        if monday
        <= dt.datetime.fromisoformat(r["published"]).astimezone(UTC).date()
        < monday + dt.timedelta(days=7)
    ]


def monday_date(value):
    last = weekly.window(str(dt.datetime.now(UTC).date()))[0]
    day = dt.date.fromisoformat(value) if value else last
    require(
        day.weekday() == 0 and day <= last,
        "Choose a completed week starting on Monday (UTC)",
    )
    return day


def sync(build=False, week=None):
    rows = registry()
    require(rows, "Register your published Shorts with track first.")
    api = os.getenv("CLIPLOOM_YOUTUBE_KEY")
    if not api:
        import sys

        require(sys.stdin.isatty(), "No read key. See docs/YOUTUBE.md")
        api = getpass.getpass("YouTube Data API key for public reads: ")
    public = verify(rows, {"X-Goog-Api-Key": api})
    now = dt.datetime.now(UTC)
    save(
        STATE / "views" / (str(now.date()) + ".json"),
        {r["video"]: r["views"] for r in public},
        replace=True,
    )
    print(len(public), "public videos checked")
    if build:
        day = monday_date(week)
        names = [r["film"] for r in select(public, day)]
        target = EDITIONS / ("week-play-" + str(day))
        if (target / "details.json").exists():
            print("Already built. Check the existing edition before scheduling.")
        elif len(names) < 2:
            print("Need at least two eligible Shorts. Nothing built.")
        else:
            edition("play", day, names)


def upload(path, meta, token):
    boundary = secrets.token_hex(24)
    a = (
        f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n"
        + json.dumps(meta)
        + f"\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n"
    ).encode()
    b = f"\r\n--{boundary}--\r\n".encode()
    conn = http.client.HTTPSConnection("www.googleapis.com", timeout=300)
    try:
        conn.putrequest(
            "POST",
            "/upload/youtube/v3/videos?uploadType=multipart&part=snippet,status&notifySubscribers=false",
        )
        conn.putheader("Authorization", "Bearer " + token)
        conn.putheader("Content-Type", "multipart/related; boundary=" + boundary)
        conn.putheader("Content-Length", str(len(a) + path.stat().st_size + len(b)))
        conn.endheaders()
        conn.send(a)
        with path.open("rb") as src:
            conn.send(src)
        conn.send(b)
        resp = conn.getresponse()
        require(
            200 <= resp.status < 300,
            f"Upload uncertain (HTTP {resp.status}). Inspect YouTube Studio before taking further action.",
        )
        return json.loads(resp.read(500000))
    finally:
        conn.close()


def schedule(args):
    day = monday_date(args.week)
    dest = EDITIONS / ("week-play-" + str(day))
    path = dest / "weekly.mp4"
    order = dest / "attempt.json"
    require(not order.exists(), "An upload may already exist. Inspect YouTube Studio.")
    info = read(dest / "details.json")
    require(
        info["week"] == str(day) and digest(path) == info["sha256"],
        "Check the approved file",
    )
    when = dt.datetime.fromisoformat(args.time)
    require(when.tzinfo is not None, "Supply a UTC time ending in Z")
    when = when.astimezone(UTC)

    def check_time():
        require(
            when > dt.datetime.now(UTC) + dt.timedelta(minutes=30),
            "Choose a time more than 30 minutes away",
        )

    check_time()
    rows = registry()
    require(
        rows and all(r["channel"] == args.channel for r in rows),
        "Incorrect target channel",
    )
    require(
        len(info["films"]) >= 2
        and all(not r["id"].startswith("demo-") for r in info["films"]),
        "Check source list",
    )
    meta = {
        "snippet": {
            "title": info["title"],
            "description": info["description"],
            "categoryId": "20",
        },
        "status": {
            "privacyStatus": "private",
            "publishAt": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "selfDeclaredMadeForKids": args.kids == "yes",
            "containsSyntheticMedia": args.synthetic == "yes",
        },
    }
    print(
        path,
        info["sha256"],
        args.channel,
        json.dumps(meta, indent=2, ensure_ascii=False),
        sep="\n",
    )
    require(
        input(
            "After reviewing rights, audience, disclosure and the full video, type SCHEDULE "
            + str(day)
            + " to upload this exact edition: "
        )
        == "SCHEDULE " + str(day),
        "Cancelled",
    )
    token = oauth.login(read(Path(args.client).expanduser()), webbrowser.open)
    headers = {"Authorization": "Bearer " + token}
    owned = get_api("channels", {"part": "id", "mine": "true"}, headers)
    require([v["id"] for v in owned] == [args.channel], "Wrong channel selected")
    current = select(verify(rows, headers), day)
    require(
        [{"id": r["film"], "hash": r["hash"]} for r in current] == info["films"],
        "Public sources have changed. Review again.",
    )
    require(digest(path) == info["sha256"], "Edition changed")
    check_time()
    save(order, {"channel": args.channel, "sha256": info["sha256"], "request": meta})
    result = upload(path, meta, token)
    status = result["status"]
    save(
        dest / "response.json",
        {
            "id": result["id"],
            "privacy": status.get("privacyStatus"),
            "publishAt": status.get("publishAt"),
        },
    )
    print(
        "YouTube ID",
        result["id"],
        "returned schedule",
        status.get("publishAt", "unconfirmed"),
        "Check the result in YouTube Studio.",
    )
