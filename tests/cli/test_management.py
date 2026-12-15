"""Exercise local identity management in a private, synthetic workspace."""

import hashlib
import json
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from creator_identity.cli import main
from creator_identity.models import load_profile

ROOT = Path(__file__).resolve().parents[2]
LEGACY = (ROOT / "examples/profiles/friendly.json").read_bytes()
PARTIAL = {
    "schema_version": 2,
    "stage": "established",
    "discovery_answers": {"aspiring": "Gardening", "established": "Try mint"},
    "niches": ["Plants"],
    "audience": "Gardeners",
}


class ManagementTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.profile = self.root / "profile.json"
        self.profile.write_bytes(LEGACY)
        self.out = self.root / "copy.json"
        self.edit = ["profile", "edit", self.profile, "--out", self.out]

    def command(self, args, answers="", code=0):
        output, error = StringIO(), StringIO()
        with (
            patch("sys.stdin", StringIO(answers)),
            patch("sys.stdout", output),
            patch("sys.stderr", error),
        ):
            result = main(list(map(str, args)))
        self.assertEqual(result, code, error.getvalue())
        self.assertEqual(bool(error.getvalue()), bool(code))
        self.assertNotIn("PRIVATE_SAMPLE", error.getvalue())
        return output.getvalue()

    def test_review_and_edit_legacy(self):
        review = self.command(["profile", "review", self.profile])
        self.assertIn("Draft preferences", review)
        self.assertIn("new gardeners", review)
        self.assertIn("Not set", review)
        self.command(
            self.edit, "tone\nreplace\nwrong\ndirect\naudience\nclear\ntitle_style\n\n\nyes\n"
        )
        expected = json.loads(LEGACY) | {"schema_version": 2, "tone": "direct"}
        del expected["audience"]
        self.assertEqual(json.loads(self.out.read_bytes()), expected)
        self.assertEqual(self.profile.read_bytes(), LEGACY)
        self.assertEqual(self.out.stat().st_mode & 0o077, 0)

    def test_partial_profile_and_independent_answers(self):
        original = json.dumps(PARTIAL).encode()
        self.profile.write_bytes(original)
        review = self.command(["profile", "review", self.profile])
        for label in ("Discovery answers by stage", "Try mint", "Identity", "Plants"):
            self.assertIn(label, review)
        self.command(
            self.edit,
            "stage\nreplace\naspiring\nno\nanswer\nestablished\nclear\n"
            "niches\nreplace\nHerbs\nHERBS\nTea\n\npreferred_words\nreplace\n"
            "mint\nspearmint\n\n\nyes\n",
        )
        saved = load_profile(self.out.read_bytes())
        self.assertEqual(saved.stage, "aspiring")
        self.assertEqual(saved.discovery_answers, {"aspiring": "Gardening"})
        self.assertEqual(saved.niches, ["Herbs", "Tea"])
        self.assertEqual(saved.preferred_words, {"mint": "spearmint"})
        self.assertEqual(saved.audience, PARTIAL["audience"])
        self.assertIsNone(saved.tone)
        self.assertEqual(self.profile.read_bytes(), original)

    def test_clear_stage_and_edit_one_answer(self):
        self.profile.write_text(json.dumps(PARTIAL))
        self.command(self.edit, "stage\nclear\nanswer\naspiring\nreplace\nTry herbs\n\nyes\n")
        expected = json.loads(self.profile.read_bytes())
        del expected["stage"]
        expected["discovery_answers"]["aspiring"] = "Try herbs"
        self.assertEqual(json.loads(self.out.read_bytes()), expected)

    def test_edit_cancel_and_invalid_source(self):
        self.command(self.edit, "tone\nclear\n\nno\n")
        self.command(self.edit, "tone\nclear\n", 2)
        self.assertFalse(self.out.exists())
        self.out.write_text("keep")
        self.command(self.edit, "\nyes\n", 1)
        self.assertEqual(self.out.read_text(), "keep")
        self.assertEqual(self.profile.read_bytes(), LEGACY)
        self.profile.write_text('{"stage":"PRIVATE_SAMPLE"}')
        self.command(self.edit, code=2)
        self.command(["profile", "review", self.profile], code=2)

    def collection(self):
        data = {
            "schema_version": 1,
            "entries": [
                {
                    "category": "title",
                    "content": "Old giveaway",
                    "source": "Past",
                    "purpose": "writing_style",
                },
                {
                    "category": "interest",
                    "content": "Basil",
                    "source": "Notes",
                    "purpose": "identity_discovery",
                },
                {
                    "category": "idea",
                    "content": "Mint",
                    "source": "Journal",
                    "purpose": "identity_discovery",
                },
            ],
        }
        path = self.root / "ideas.json"
        path.write_text(json.dumps(data))
        return path

    def test_remove_by_number_preserves_original_order_and_copies(self):
        source = self.collection()
        original = source.read_bytes()
        args = ["discovery", "remove", source, "--out", self.out]
        self.command(args, "1 2 3\n")
        self.command(args, "2\nno\n")
        self.command(args, "2\n", 2)
        self.assertFalse(self.out.exists())
        output = self.command(args, "0\n4\nbad\n2\nyes\n")
        self.assertIn("[2] Source  'Notes'", output)
        self.assertIn("original", output)
        expected = json.loads(original)
        expected["entries"].pop(1)
        self.assertEqual(json.loads(self.out.read_bytes()), expected)
        self.command(args, "1 3\nyes\n", 1)
        self.assertEqual(json.loads(self.out.read_bytes()), expected)
        self.assertEqual(source.read_bytes(), original)
        self.assertEqual(self.profile.read_bytes(), LEGACY)

    def test_delete_only_confirmed_valid_record(self):
        collection = self.collection()
        self.out.write_text("export")
        for kind, path in [("profile", self.profile), ("discovery", collection)]:
            args = [kind, "delete", path]
            original = path.read_bytes()
            for answer in ("\n", "yes\n", "no\n"):
                self.assertIn(str(path), self.command(args, answer))
            self.command(args, code=2)
            with patch("creator_identity.local.Prompts.ask", side_effect=KeyboardInterrupt):
                self.command(args, code=130)
            with patch("creator_identity.deletion.os.unlink", side_effect=PermissionError):
                self.command(args, "delete\n", 1)
            self.assertEqual(path.read_bytes(), original)
            self.command(args, "delete\n")
            self.assertFalse(path.exists())
            self.assertEqual(self.out.read_text(), "export")

    def test_delete_rejects_links_wrong_types_and_changes(self):
        collection = self.collection()
        self.out.symlink_to(self.profile)
        for target in (self.out, self.root, self.root / "absent"):
            self.command(["profile", "delete", target], "delete\n", 1)
        self.assertTrue(self.out.is_symlink())
        self.command(["profile", "delete", collection], "delete\n", 2)
        self.command(["discovery", "delete", self.profile], "delete\n", 2)
        self.assertEqual(self.profile.read_bytes(), LEGACY)
        self.out.unlink()
        self.out.write_text("PRIVATE_SAMPLE")
        self.command(["profile", "delete", self.out], "delete\n", 2)

        def change(_question):
            self.profile.write_text(json.dumps(PARTIAL))
            return "delete"

        def replace(_question):
            self.out.replace(self.profile)
            return "delete"

        for effect in (change, replace):
            with patch("creator_identity.local.Prompts.ask", side_effect=effect):
                self.command(["profile", "delete", self.profile], code=1)
            self.assertTrue(self.profile.exists())
        self.assertEqual(self.profile.read_text(), "PRIVATE_SAMPLE")

    def test_profile_reference_lifecycle(self):
        args = [
            "draft",
            ROOT / "examples/basil.json",
            "--out-dir",
            self.out,
            "--profile",
            self.profile,
        ]
        self.assertEqual(self.command(args), "")
        used = ["profile", "used", self.out]
        ref = self.out / "profile-reference.json"
        self.assertEqual(ref.stat().st_mode & 0o777, 0o600)
        recorded = ref.read_bytes()
        self.assertEqual(
            json.loads(recorded),
            {
                "schema_version": 1,
                "profile": {
                    "filename": self.profile.name,
                    "sha256": hashlib.sha256(LEGACY).hexdigest(),
                },
            },
        )
        self.assertIn("matches", self.command([*used, "--check", self.profile]))
        self.profile.write_bytes(LEGACY + b"\n")
        self.assertIn("differs", self.command([*used, "--check", self.profile]))
        self.command(["profile", "delete", self.profile], "delete\n")
        self.assertIn(self.profile.name, self.command(used))
        self.command([*used, "--check", self.profile], code=1)
        self.assertEqual(ref.read_bytes(), recorded)
        self.assertEqual(len(list(self.out.iterdir())), 3)

    def test_unprofiled_legacy_and_untrusted_reference(self):
        self.command(["draft", ROOT / "examples/basil.json", "--out-dir", self.out])
        used = ["profile", "used", self.out]
        self.assertIn("No profile", self.command(used))
        ref = self.out / "profile-reference.json"
        self.assertIsNone(json.loads(ref.read_bytes())["profile"])
        ref.unlink()
        self.assertIn("unknown", self.command(used))
        self.command(["profile", "used", self.root], code=1)
        for filename in ("../PRIVATE_SAMPLE", "/PRIVATE_SAMPLE", "bad\nname"):
            ref.write_text(
                json.dumps(
                    {"schema_version": 1, "profile": {"filename": filename, "sha256": "0" * 64}}
                )
            )
            self.assertEqual(self.command(used, code=2), "")
        ref.unlink()
        ref.symlink_to(self.profile)
        self.command(used, code=1)

    def test_third_write_failure_cleans_up(self):
        write = Path.write_text

        def fail_reference(path, *args, **kwargs):
            if path.name == "profile-reference.json":
                raise OSError("PRIVATE_SAMPLE")
            return write(path, *args, **kwargs)

        with patch.object(Path, "write_text", fail_reference):
            for options in ([], ["--profile", self.profile]):
                self.command(
                    ["draft", ROOT / "examples/basil.json", "--out-dir", self.out, *options],
                    code=1,
                )
                self.assertEqual(list(self.root.iterdir()), [self.profile])
