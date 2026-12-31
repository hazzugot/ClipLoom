"""Workflow checks use fake transports and temporary, account-free data."""

import datetime as dt
import json
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from test_mailbox import FakeAPI

from studio import buffer as b
from studio import creator, social
from studio import desktop as d
from studio import workshop as w
from studio.common import ROOT, digest


class SessionTests(TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.enterContext(patch.object(d, "STATE", self.root))
        self.enterContext(patch.object(b, "LOG", self.root / "receipts"))
        self.enterContext(
            patch(
                "http.client.HTTPSConnection",
                side_effect=AssertionError("network disabled"),
            )
        )
        self.enterContext(
            patch.object(
                social, "vault", side_effect=AssertionError("keyring disabled")
            )
        )
        self.values = {"name": "Game desk", "style": "gameplay", "accent": d.PALETTE[0]}
        self.ident = d.create(self.values)
        self.home = d.folder(self.ident)
        self.session = social.Session(self.home)
        self.account = {
            "name": "Test game",
            "id": "dest",
            "service": "tiktok",
            "organizationId": "test",
            "type": "page",
            "isQueuePaused": False,
            "isDisconnected": False,
            "isLocked": False,
            "allowedActions": ["scheduleUpdates"],
        }
        self.org = {"name": "Studio", "id": "test", "limits": {"scheduledPosts": 10}}
        self.api = FakeAPI([self.account])
        self.api.secret = "fake-session-value"
        self.session.api = self.api
        self.session.orgs = [self.org]
        self.session.choose("test")
        self.session.link({"ids": ["dest"]})
        start = (dt.datetime.now(dt.UTC) + dt.timedelta(days=2)).isoformat()
        self.plan = {
            "names": ["story-r1"],
            "hours": 24,
            "start": start,
            "live": True,
            "ids": ["dest"],
            "flags": {"ai": True, "own": True, "sponsor": False},
            "copies": {"story-r1": {"dest": "Revised caption"}},
        }
        self.project = w.read(ROOT / "examples/mailbox.json") | {"id": "story"}
        self.spec = w.project(self.project)
        self.out = self.home / "outputs/story-r1"
        w.save(self.out / "project.json", self.project)
        w.save(self.out / "spec.json", self.spec)
        (self.out / "film.mp4").write_bytes(b"example")
        (self.out / "captions.srt").write_text("test")
        w.save(
            self.out / "receipt.json",
            {"hashes": {p.name: digest(p) for p in self.out.iterdir()}},
        )

    def test_no_seeded_account_or_cross_channel_access(self):
        other = d.folder(d.create(self.values | {"name": "Separate"}))
        second = social.Session(other)
        self.assertFalse(second.state()["selected"])
        self.assertFalse(second.state()["active"])
        with self.assertRaises(ValueError):
            second.prepare(self.plan)
        with self.assertRaises(ValueError):
            d.folder("../outside")
        with self.assertRaises(ValueError):
            d.inbox_file(other, "../test.mp4")
        self.assertFalse((other / "outputs").exists())

    def test_key_never_returned_or_persisted_by_default(self):
        self.assertNotIn(self.api.secret, json.dumps(self.session.state()))
        self.assertNotIn(self.api.secret, (self.home / "destinations.json").read_text())
        self.session.reset()
        self.assertFalse(self.session.state()["active"])
        self.assertTrue(self.session.state()["selected"])
        self.session.disconnect()
        self.assertFalse(self.session.state()["selected"])

    def test_offline_has_no_authority(self):
        result = self.session.prepare(self.plan | {"live": False, "ids": ["tiktok"]})
        self.assertIsNone(result["token"])
        with self.assertRaises(ValueError):
            self.session.submit("x")
        self.assertEqual(self.api.uploads, 0)

    def test_exact_plan_consumed_once(self):
        first = self.session.prepare(self.plan)
        self.assertEqual(first["rows"][0]["post"]["text"], "Revised caption")
        self.assertFalse(self.api.uploads)
        self.session.submit(first["token"])
        with self.assertRaises(ValueError):
            self.session.submit(first["token"])
        self.assertEqual(self.api.uploads, 1)
        self.assertEqual(len(social.history(self.home)), 1)
        self.assertEqual(social.history(self.root / "different"), [])

    def test_edit_or_lock_invalidates_review(self):
        first = self.session.prepare(self.plan)
        self.session.prepare(self.plan | {"copies": {}})
        with self.assertRaises(ValueError):
            self.session.submit(first["token"])
        current = self.session.prepare(self.plan)
        self.session.reset()
        with self.assertRaises(ValueError):
            self.session.submit(current["token"])
        self.assertFalse(self.api.uploads)

    def test_changed_video_cannot_be_sent(self):
        first = self.session.prepare(self.plan)
        (self.out / "film.mp4").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.session.submit(first["token"])
        self.assertFalse(self.api.uploads)

    def test_youtube_category_and_account_captions(self):
        other = self.account | {"id": "second", "name": "Second"}
        youtube = self.account | {"id": "yt", "service": "youtube"}
        self.api.channels.extend([other, youtube])
        self.session.choose("test")
        ids = ["dest", "second", "yt"]
        self.session.link({"ids": ids})
        request = self.plan | {
            "category": "27",
            "ids": ids,
            "flags": self.plan["flags"] | {"kids": False},
            "copies": {"story-r1": {"dest": "First", "second": "Second"}},
        }
        rows = self.session.prepare(request)["rows"]
        self.assertEqual([r["post"]["text"] for r in rows[:2]], ["First", "Second"])
        self.assertEqual(rows[2]["post"]["metadata"]["youtube"]["categoryId"], "27")
        with self.assertRaises(ValueError):
            self.session.prepare(request | {"category": "unknown"})
        self.assertEqual(self.api.uploads, 0)

    def test_flags_and_times(self):
        for invalid in (
            {"flags": {}},
            {"ids": ["other"]},
            {"start": dt.datetime.now(dt.UTC).isoformat()},
        ):
            with self.assertRaises(ValueError):
                self.session.prepare(self.plan | invalid)

    def test_short_recording_and_styles(self):
        with (
            patch.object(creator, "STATE", self.home),
            patch.object(creator, "OUT", self.home / "outputs"),
        ):
            for count in (1, 2, 6):
                with patch.object(
                    creator.autocut,
                    "analyse",
                    return_value=list(range(0, count * 4, 4)),
                ):
                    for style in d.STYLES:
                        p = creator.generate("example.mp4", style, False)
                        self.assertEqual(len(w.project(p)["scenes"]), count)
