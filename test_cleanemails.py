import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CommandTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.gmail = self.folder / "gmail.mbox"
        self.yahoo = self.folder / "yahoo.eml"
        envelope = b"From test@example.invalid Thu Jan  1 00:00:00 1970\n"
        self.large = (b"Subject: Pictures\nDate: 1 Jan 2020 00:00:00 -0500\n\n"
                      + b"x" * 65536 + b"From fake\n>From escaped\n")
        self.gmail.write_bytes(
            envelope + self.large + envelope +
            b"Subject: Updates\nX-Gmail-Labels: Inbox,Category Promotions\nDate: broken\n\nprivate body\n"
        )
        self.yahoo.write_bytes(
            b"From: Sample <demo@example.invalid>\r\nDate: 1 Jan 2020 02:00:00 +0000\r\n"
            b"Subject: =?utf-8?q?Winter_sale?=\r\n\r\nprivate body"
        )

    def cli(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, Path(__file__).with_name("cleanemails.py"), *args],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn("private body", result.stdout + result.stderr)
        return result.stdout

    def test_demo(self):
        self.assertIn("Summer sale", self.cli("--demo", "--ads"))

    def test_oldest_utc_and_unknown_last(self):
        files = [self.gmail, self.yahoo]
        before = [p.read_bytes() for p in files]
        out = self.cli(*files)
        self.assertIn("Showing 3 of 3", out)
        self.assertLess(out.index("Winter sale"), out.index("Pictures"))
        self.assertLess(out.index("Pictures"), out.index("Updates"))
        self.assertIn("Unknown date", out)
        self.assertEqual(before, [p.read_bytes() for p in files])

    def test_largest(self):
        out = self.cli(self.yahoo, self.gmail, "--sort", "largest", "--limit", "1")
        self.assertIn("Pictures", out)
        self.assertIn(f"{len(self.large):,} bytes", out)
        self.assertNotIn("Updates", out)

    def test_ads(self):
        out = self.cli(self.gmail, self.yahoo, "--ads", "--sort", "largest")
        self.assertIn("Promotions label", out)
        self.assertIn("offer in subject", out)
        self.assertNotIn("Pictures", out)

    def test_controls_and_list(self):
        self.yahoo.write_bytes(b"Subject: Hi\x1b[31m\nList-Unsubscribe: <https://example.invalid>\n\n")
        out = self.cli(self.yahoo, "--ads")
        self.assertIn("mailing list", out)
        self.assertNotIn("\x1b", out)
        self.assertNotIn("https", out)

    def test_invalid_file(self):
        self.gmail.write_bytes(b"not an archive")
        self.assertIn("Winter sale", self.cli(self.gmail, self.yahoo, code=1))
        self.cli("--demo", self.yahoo, code=2)
