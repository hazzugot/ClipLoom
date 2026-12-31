import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from studio import autocut as a
from studio import buffer as b
from studio import workshop as w
from studio.common import ROOT, digest


class FakeAPI:
    def __init__(self, channels):
        self.channels = channels
        self.uploads = 0
        self.posts = {}
        self.pending = []
        self.corrupt = False

    def upload(self, org, content):
        self.uploads += 1
        return "asset" + str(self.uploads)

    def query(self, query, params):
        data = params["input"]
        if query == b.CHANNELS:
            return {"channels": self.channels}
        if query == b.QUEUE:
            return {
                "posts": {
                    "pageInfo": {"hasNextPage": False},
                    "edges": [{"node": item} for item in self.pending],
                }
            }
        if query == b.CREATE:
            remote = "post" + str(len(self.posts))
            ack = {
                "id": remote,
                "channelId": data["channelId"],
                "status": "scheduled",
                "dueAt": data["dueAt"],
            }
            self.posts[remote] = {
                **data,
                **ack,
                "assets": [
                    {"id": data["assets"][0]["video"]["id"], "mimeType": "video/mp4"}
                ],
            }
            return {"createPost": {"__typename": "PostActionSuccess", "post": ack}}
        if query == b.POST:
            post = self.posts[data["id"]].copy()
            if self.corrupt:
                post["text"] = "wrong"
            return {"post": post}
        raise AssertionError(query)


class Mailbox(TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root = Path(d.name)
        self.enterContext(patch.multiple(w, OUT=root / "out", INBOX=root / "in"))
        self.enterContext(patch.multiple(b, OUT=w.OUT, LOG=root / "buffer"))
        self.enterContext(patch.multiple(a, OUT=w.OUT, INBOX=w.INBOX))
        self.enterContext(
            patch(
                "http.client.HTTPSConnection", side_effect=AssertionError("no network")
            )
        )
        self.names = []
        for k in ("mailbox", "mailbuild"):
            spec = w.project(w.read(ROOT / f"examples/{k}.json"))
            name = k + "-r1"
            self.names.append(name)
            dest = w.OUT / name
            w.save(dest / "spec.json", spec)
            (dest / "film.mp4").write_bytes(name.encode())
            (dest / "captions.srt").write_text("caption")
            w.save(
                dest / "receipt.json",
                {"hashes": {p.name: digest(p) for p in dest.iterdir()}},
            )
            w.save(dest / "project.json", {})
        self.org = {"id": "example", "limits": {"scheduledPosts": 10}}
        self.channels = [
            {
                "service": s,
                "organizationId": "example",
                "id": s,
                "type": "page",
                "isQueuePaused": False,
                "isLocked": False,
                "isDisconnected": False,
                "allowedActions": ["scheduleUpdates"],
            }
            for s in b.SERVICES
        ]
        self.api = FakeAPI(self.channels)
        self.start = datetime.now(UTC) + timedelta(days=2)
        self.flags = {"own": True, "sponsor": False, "ai": True, "kids": False}
        self.plan = b.build(
            self.names, self.channels, self.start, 24, self.flags, live=True
        )

    def test_in_order(self):
        samples = [(i / 4, 10 if 2 <= i / 4 % 8 < 6 else 0) for i in range(192)]
        self.assertEqual(a.choose(48, samples), [2, 10, 18, 26, 34, 42])
        self.assertEqual(a.choose(24, samples), [0, 4, 8, 12, 16, 20])
        with self.assertRaises(ValueError):
            a.choose(23, samples)

    def test_batch_is_local_and_idempotent(self):
        w.INBOX.mkdir()
        (w.INBOX / "mail-mailroute-park.mp4").write_bytes(b"sample")
        (w.INBOX / "unrelated.mp4").write_bytes(b"other")

        def render(p, filename):
            self.assertEqual(
                p["title"], w.read(ROOT / "examples/mailroute.json")["title"]
            )
            (w.OUT / (p["id"] + "-r1")).mkdir()

        with (
            patch.object(a, "analyse", return_value=list(range(0, 24, 4))),
            patch.object(a, "render", side_effect=render) as exporter,
        ):
            a.batch()
            a.batch()
            self.assertEqual(exporter.call_count, 1)

    def test_eight_receipts_two_uploads(self):
        b.send(self.api, self.org, self.plan)
        self.assertEqual(self.api.uploads, 2)
        self.assertEqual(len(self.api.posts), 8)
        self.assertEqual(len(list(b.LOG.glob("*/receipt.json"))), 8)
        self.assertEqual(
            self.api.posts["post3"]["metadata"]["youtube"]["type"], "short"
        )
        self.assertTrue(self.api.posts["post2"]["metadata"]["tiktok"]["isBrandOrganic"])
        self.assertEqual(
            b.utc(self.plan[4]["post"]["dueAt"]) - b.utc(self.plan[0]["post"]["dueAt"]),
            timedelta(days=1),
        )
        with self.assertRaises(ValueError):
            b.send(self.api, self.org, self.plan)
        self.assertEqual(self.api.uploads, 2)

    def test_ambiguous_stops(self):
        self.api.corrupt = True
        for _ in range(2):
            with self.assertRaises(ValueError):
                b.send(self.api, self.org, self.plan)
        self.assertEqual(len(self.api.posts), 1)
        self.assertEqual(len(list(b.LOG.glob("*/receipt.json"))), 0)

    def test_conflicts(self):
        self.api.pending = [
            {
                "status": "scheduled",
                "dueAt": self.plan[0]["post"]["dueAt"],
                "text": "other",
            }
        ]
        with self.assertRaises(ValueError):
            b.send(self.api, self.org, self.plan)
        self.api.pending = []
        self.org["limits"]["scheduledPosts"] = 1
        with self.assertRaises(ValueError):
            b.send(self.api, self.org, self.plan)
        self.org["limits"]["scheduledPosts"] = 10
        self.channels[0]["isDisconnected"] = True
        with self.assertRaises(ValueError):
            b.send(self.api, self.org, self.plan)
        self.assertEqual(self.api.uploads, 0)

    def test_offline_wizard(self):
        with (
            patch(
                "builtins.input",
                side_effect=["", "1", "1 2", "2030-02-12T18:00Z", "yes"],
            ),
            patch("builtins.print"),
        ):
            b.wizard()
        self.assertFalse(b.LOG.exists())
