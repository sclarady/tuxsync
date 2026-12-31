# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Shawn M. Clarady
"""Bring-your-own Google client: checking the file, saving it privately, and saying which client is in use."""
import json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cleardrive import client
from cleardrive.config import Paths

GOOD = {"installed": {"client_id": "839-abc.apps.googleusercontent.com", "project_id": "my-tuxsync",
                      "client_secret": "GOCSPX-x", "redirect_uris": ["http://localhost"]}}


class ClientFile(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.base = Path(d.name)
        self.paths = Paths(self.base / "c", self.base / "d", self.base / "s")
        self.nobundle = self.base / "none.json"

    def write(self, name, data):
        f = self.base / name
        f.write_text(data if isinstance(data, str) else json.dumps(data))
        return f

    def test_good_file_is_saved_private_and_described(self):
        self.assertEqual(client.describe(self.paths, self.nobundle)["kind"], None)
        self.assertIn("No Google client", client.summary(self.paths, self.nobundle))
        self.assertEqual(client.install(self.paths, self.write("a.json", GOOD)), "my-tuxsync")
        self.assertEqual(self.paths.client_secret.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(self.paths.client_secret.read_text()), GOOD)
        self.assertEqual(client.describe(self.paths, self.nobundle), {"kind": "own", "project": "my-tuxsync"})
        self.assertIn("project my-tuxsync", client.summary(self.paths, self.nobundle))

    def test_own_client_wins_over_bundled_and_can_be_removed(self):
        bundled = self.write("bundled.json", {"installed": dict(GOOD["installed"], project_id="tuxsync")})
        self.assertEqual(client.describe(self.paths, bundled)["kind"], "builtin")
        client.install(self.paths, self.write("a.json", GOOD))
        self.assertEqual(client.describe(self.paths, bundled)["kind"], "own")
        self.assertTrue(client.remove(self.paths)); self.assertFalse(client.remove(self.paths))
        self.assertEqual(client.describe(self.paths, bundled), {"kind": "builtin", "project": "tuxsync"})

    def test_wrong_files_are_refused_in_plain_words(self):
        cases = [("web.json", {"web": {"client_id": "x.apps.googleusercontent.com"}}, "Desktop app"),
                 ("svc.json", {"type": "service_account"}, "Desktop-app client file"),
                 ("noid.json", {"installed": {"client_id": "nope", "client_secret": "s"}}, "client ID"),
                 ("nosecret.json", {"installed": {"client_id": "1.apps.googleusercontent.com"}}, "client secret"),
                 ("text.json", "not json at all", "not JSON"),
                 ("list.json", [1, 2], "not a Google client file")]
        for name, data, words in cases:
            with self.subTest(name):
                with self.assertRaises(ValueError) as cm:
                    client.install(self.paths, self.write(name, data))
                self.assertIn(words, str(cm.exception))
                self.assertFalse(self.paths.client_secret.exists())
        with self.assertRaises(ValueError):
            client.install(self.paths, self.base / "missing.json")

    def test_a_refused_file_never_replaces_a_good_one(self):
        client.install(self.paths, self.write("a.json", GOOD))
        with self.assertRaises(ValueError):
            client.install(self.paths, self.write("bad.json", {"web": {}}))
        self.assertEqual(json.loads(self.paths.client_secret.read_text()), GOOD)

    def test_setup_page_link(self):
        self.assertEqual(client.SETUP_URL, "https://tuxsync.com/google-client.html")
        site = Path(__file__).resolve().parent.parent / "website" / "google-client.html"
        page = site.read_text()
        for words in ("Desktop app", "Publish app", "Google Drive API", "Choose client file", "Go to TuxSync (unsafe)"):
            self.assertIn(words, page)


class WeeklySignIn(unittest.TestCase):
    def test_notice_says_what_to_do(self):
        from cleardrive.tray import signin_notice
        self.assertIn("Click here to sign in", signin_notice({"auth_failed": True}))
        self.assertIn("once a week", signin_notice({"auth_failed": True}))
        self.assertIn("tick the Drive box", signin_notice({"auth_failed": True, "access_missing": True}))

    def test_guide_uses_test_users_not_publish(self):
        page = (Path(__file__).resolve().parent.parent / "website" / "google-client.html").read_text()
        self.assertIn("Add yourself as a test user", page)
        self.assertIn("You do not need a website", page)
        self.assertIn("about once a week", page)


if __name__ == "__main__":
    unittest.main()
