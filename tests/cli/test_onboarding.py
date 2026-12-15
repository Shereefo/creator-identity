"""Exercise guided profile creation in disposable directories."""

import os
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from creator_identity.models import CreatorProfile
from creator_identity.onboarding import create_profile

ANSWERS = "PRIVATE_SAMPLE\nfriendly\n\nplain\n"


class OnboardingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "profile.json"

    def create(self, text=ANSWERS + "yes\n", code=0):
        output, error = StringIO(), StringIO()
        result = create_profile(self.path, StringIO(text), output, error)
        self.assertEqual(result, code, error.getvalue())
        self.assertEqual(bool(error.getvalue()), bool(code))
        self.assertNotIn("PRIVATE_SAMPLE", error.getvalue())
        return output.getvalue()

    def test_corrections_keep_previous_answers(self):
        summary = self.create(
            "  \n café   readers\ninvalid\ndirect\nbad!\nthé\n2\ntea\nthé\n"
            "indoors\ninside\n\nwrong\nuppercase\nmaybe\nyes\n"
        )
        self.assertIn("Already included", summary)
        self.assertIn("café readers", summary)
        self.assertIn(str(self.path), summary)
        profile = CreatorProfile.model_validate_json(self.path.read_bytes())
        self.assertEqual(profile.audience, "café readers")
        self.assertEqual(profile.preferred_words, {"thé": "tea", "indoors": "inside"})
        self.assertEqual(profile.tone, "direct")
        self.assertEqual(profile.title_style, "uppercase")

    def test_only_save_after_confirmation(self):
        def confirm():
            self.assertEqual(list(self.root.iterdir()), [])
            return "yes\n"

        source = StringIO(ANSWERS)
        read = source.readline
        with patch.object(source, "readline", side_effect=lambda: read() or confirm()):
            self.assertEqual(create_profile(self.path, source, StringIO(), StringIO()), 0)
        self.assertEqual(list(self.root.iterdir()), [self.path])
        self.assertEqual(self.path.stat().st_mode & 0o077, 0)
        self.assertTrue(self.path.read_bytes().endswith(b"\n"))
        self.assertEqual(
            CreatorProfile.model_validate_json(self.path.read_bytes()).preferred_words, {}
        )

    def test_cancellation_and_incomplete_input(self):
        for answer in ("no\n", "\n"):
            self.assertIn("cancelled", self.create(ANSWERS + answer))
        self.create(ANSWERS, 2)
        with patch("creator_identity.onboarding.interview", side_effect=KeyboardInterrupt):
            self.create(code=130)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_write_and_link_failures_clean_up(self):
        def broken_file(*args, **kwargs):
            temp = tempfile.NamedTemporaryFile(*args, **kwargs)
            temp.write("partial")
            temp.write = failure_writer
            return temp

        def failure_writer(_text):
            raise OSError("PRIVATE_SAMPLE")

        with patch("creator_identity.onboarding.NamedTemporaryFile", side_effect=broken_file):
            self.create(code=1)
        for failure, code in [(OSError("PRIVATE_SAMPLE"), 1), (KeyboardInterrupt(), 130)]:
            with patch.object(CreatorProfile, "model_dump_json", side_effect=failure):
                self.create(code=code)
        with patch("creator_identity.onboarding.os.link", side_effect=OSError):
            self.create(code=1)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_racing_destination(self):
        link = os.link

        def race(source, dest):
            dest.write_text("another writer")
            link(source, dest)

        with patch("creator_identity.onboarding.os.link", side_effect=race):
            self.create(code=1)
        self.assertEqual(self.path.read_text(), "another writer")
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_preserve_files_directories_and_links(self):
        target = self.root / "target"
        self.path.symlink_to(target)
        self.create(code=1)
        self.assertFalse(target.exists())
        target.write_text("keep")
        self.create(code=1)
        self.assertTrue(self.path.is_symlink())
        self.path = target
        self.create(code=1)
        self.assertEqual(target.read_text(), "keep")
        self.path = self.root / "directory"
        self.path.mkdir()
        self.create(code=1)
        self.path = self.root / "missing" / "file"
        self.create(code=1)
        self.assertFalse(self.path.parent.exists())
        self.assertEqual(
            sorted(p.name for p in self.root.iterdir()), ["directory", "profile.json", "target"]
        )
