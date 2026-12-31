"""No accounts, network, user files or provider writes."""

import datetime as dt
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from studio import channel as c
from studio import george
from studio import workshop as w
from studio.common import ROOT, digest


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.root = root
        self.enterContext(
            patch.multiple(
                w,
                OUT=root / "outputs",
                INBOX=root / "inbox",
                EDITIONS=root / "editions",
            )
        )
        self.enterContext(
            patch.multiple(
                c, STATE=root, REGISTER=root / "published", EDITIONS=root / "editions"
            )
        )
        self.enterContext(
            patch.object(c, "get_api", side_effect=AssertionError("network blocked"))
        )
        self.enterContext(
            patch.object(
                c.oauth, "login", side_effect=AssertionError("sign-in blocked")
            )
        )
        self.enterContext(
            patch.object(c, "upload", side_effect=AssertionError("upload blocked"))
        )
        self.p = w.read(ROOT / "examples/obby.json")

    def fake(self, name="tip-r1"):
        path = w.OUT / name
        path.mkdir(parents=True)
        w.save(
            path / "spec.json",
            {
                "id": name.split("-")[0],
                "revision": 1,
                "title": "Title",
                "brand": "play",
            },
        )
        (path / "film.mp4").write_bytes(name.encode())
        (path / "captions.srt").write_bytes(b"caption")
        w.save(
            path / "receipt.json",
            {"hashes": {p.name: digest(p) for p in path.iterdir()}},
        )
        return path

    def test_scripts(self):
        for file in (ROOT / "examples").glob("*.json"):
            s = w.project(w.read(file))
            self.assertEqual(len(s["scenes"]), 6)
            self.assertIn("00:00:24,000", w.engine.subtitles(s))
            self.assertNotIn("voice", s)

    def test_caption_timing(self):
        self.p["voice"] = True
        s = w.project(self.p)
        self.assertEqual(s["voice"], "bm_george")
        self.assertEqual(len(george.cues(s)), 6)
        marks = [("First", 10, 20), ("jump", 25, 35)]
        self.assertEqual(w.engine.timed_caption(marks, 25)[2], 1)
        self.assertIsNone(w.engine.timed_caption(marks, 21)[2])

    def test_bounds(self):
        for field, bad in [
            ("start", -1),
            ("mode", "other"),
            ("focus", 2),
            ("text", "word " * 22),
        ]:
            p = w.read(ROOT / "examples/tip.json")
            p["clips"][0][field] = bad
            with self.assertRaises(ValueError):
                w.project(p)

    def test_inbox(self):
        w.INBOX.mkdir()
        (self.root / "secret.mp4").touch()
        with self.assertRaises(ValueError):
            w.recording("../secret.mp4")

    def test_tamper(self):
        path = self.fake()
        w.cut("tip-r1")
        (path / "film.mp4").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            w.cut("tip-r1")

    def test_repeats(self):
        self.fake()
        with self.assertRaises(ValueError):
            w.edition("play", dt.date(2025, 1, 6), ["tip-r1"] * 2)
        w.save(self.root / "once.json", {})
        with self.assertRaises(FileExistsError):
            w.save(self.root / "once.json", {})

    def test_week(self):
        day = dt.date(2025, 1, 6)
        self.assertEqual(w.weekly.window("2025-01-13")[0], day)
        rows = [
            {"published": t + "Z"}
            for t in [
                "2025-01-05T23:59:59",
                "2025-01-06T00:00:00",
                "2025-01-12T23:59:59",
                "2025-01-13T00:00:00",
            ]
        ]
        self.assertEqual(c.select(rows, day), rows[1:3])

    def test_public_filter(self):
        self.fake()
        row = dict(w.cut("tip-r1"), video="example", channel="example")
        video = {
            "id": "example",
            "status": {"privacyStatus": "private"},
            "contentDetails": {"duration": "PT24S"},
            "snippet": {"channelId": "other", "publishedAt": "2025-01-07T00:00:00Z"},
            "statistics": {},
        }
        with patch.object(c, "get_api", return_value=[video]):
            self.assertFalse(c.verify([row], {}))
            video["status"]["privacyStatus"] = "public"
            with self.assertRaises(ValueError):
                c.verify([row], {})
            video["snippet"]["channelId"] = "example"
            self.assertIsNone(c.verify([row], {})[0]["views"])

    def test_preview_cannot_schedule(self):
        args = SimpleNamespace(week="2025-01-06")
        w.save(w.EDITIONS / "preview-play-2025-01-06/details.json", {})
        with self.assertRaises(FileNotFoundError):
            c.schedule(args)
        w.save(w.EDITIONS / "week-play-2025-01-06/attempt.json", {})
        with self.assertRaisesRegex(ValueError, "already exist"):
            c.schedule(args)

    def test_cancel_before_login(self):
        dest = w.EDITIONS / "week-play-2025-01-06"
        dest.mkdir(parents=True)
        (dest / "weekly.mp4").write_bytes(b"test")
        w.save(
            dest / "details.json",
            {
                "week": "2025-01-06",
                "sha256": digest(dest / "weekly.mp4"),
                "films": [{"id": "one"}, {"id": "two"}],
                "title": "Test",
                "description": "Test",
            },
        )
        w.save(c.REGISTER / "sample.json", {"channel": "sample"})
        args = SimpleNamespace(
            week="2025-01-06",
            channel="sample",
            time="2099-01-01T10:00:00Z",
            kids="no",
            synthetic="yes",
        )
        with (
            patch("builtins.input", return_value="cancel"),
            patch("builtins.print"),
            self.assertRaisesRegex(ValueError, "Cancelled"),
        ):
            c.schedule(args)
        self.assertFalse((dest / "attempt.json").exists())
