"""Offline discovery commands, file safety and isolation from drafts."""

import json
import subprocess
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from creator_identity.cli import main
from creator_identity.discovery import Collection

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = "description\npaste\nPRIVATE_SAMPLE\nFree giveaway!\n.\nOld video\nstyle\n"
ENTRY = {
    "category": "idea",
    "content": "Grow mint",
    "source": "Notebook",
    "purpose": "identity_discovery",
}


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "samples.json"
        self.create = ["discovery", "create", "--out", self.path]

    def command(self, args, answers="", code=0):
        out, err = StringIO(), StringIO()
        with (
            patch("sys.stdin", StringIO(answers)),
            patch("sys.stdout", out),
            patch("sys.stderr", err),
        ):
            result = main(list(map(str, args)))
        self.assertEqual(result, code, err.getvalue())
        self.assertEqual(bool(err.getvalue()), bool(code))
        self.assertNotIn("PRIVATE_SAMPLE", err.getvalue())
        if "review" not in args or code:
            self.assertNotIn("PRIVATE_SAMPLE", out.getvalue())
        return out.getvalue()

    def test_create_add_and_grouped_review(self):
        text = self.root / "private notes.txt"
        text.write_text("Café\n\nGrowing herbs 🌿", encoding="utf-8")
        self.command(
            self.create, SAMPLE + "interest\ntype\nGardening\nSelf\ndiscovery\n\nyes\n"
        )
        original = self.path.read_bytes()
        self.assertEqual(self.path.stat().st_mode & 0o077, 0)
        extended = self.root / "more.json"
        self.command(
            ["discovery", "add", self.path, "--out", extended],
            f"description\nfile\n{text}\nScript\nstyle\n\nyes\n",
        )
        self.assertEqual(original, self.path.read_bytes())
        data = extended.read_bytes()
        self.assertNotIn(str(text).encode(), data)
        entries = Collection.model_validate_json(data).entries
        self.assertEqual(entries[0].content, "PRIVATE_SAMPLE\nFree giveaway!")
        self.assertEqual(entries[1].purpose, "identity_discovery")
        self.assertEqual(entries[2].content, text.read_text(encoding="utf-8"))
        self.assertEqual(entries[2].source, "Script")
        review = self.command(["discovery", "review", extended])
        self.assertIn("Writing Style / description (2)", review)
        self.assertIn("Identity Discovery / interest (1)", review)
        self.assertIn("Old video", review)
        self.assertIn("Free giveaway!", review)
        self.assertEqual(data, extended.read_bytes())

    def test_categories_and_corrections(self):
        categories = [
            "interest",
            "skill",
            "aspiration",
            "idea",
            "caption",
            "title",
            "description",
        ]
        responses = "wrong\nidea\n\n   \nJournal\ndiscovery\n"
        for name in categories:
            responses += f"{name}\n\nGrow mint\nNotes\ndiscovery\n"
        responses += "idea\n\nGROW   MINT\nElsewhere\ndiscovery\nidea\n\nGrow mint\nNotes\nstyle\n\nyes\n"
        out = self.command(self.create, responses)
        self.assertIn("Already included", out)
        self.assertIn("nonblank", out)
        entries = Collection.model_validate_json(self.path.read_bytes()).entries
        self.assertEqual([e.category for e in entries], categories + ["idea"])
        self.assertEqual(entries[-1].purpose, "writing_style")

    def test_invalid_collections(self):
        good = {"schema_version": 1, "entries": [ENTRY]}
        invalid = [good | {"schema_version": v} for v in (True, 1.0, 2, "1")]
        invalid.extend(
            [
                {},
                good | {"extra": 1},
                good | {"entries": []},
                good | {"entries": [ENTRY, ENTRY]},
            ]
        )
        for change in [
            {"category": "unknown"},
            {"purpose": "execute"},
            {"content": " "},
            {"source": " "},
            {"content": 3},
            {"content": "\x1b[2J"},
            {"extra": "PRIVATE_SAMPLE"},
        ]:
            invalid.append(good | {"entries": [ENTRY | change]})
        for data in invalid:
            with self.subTest(data=data), self.assertRaises(ValidationError):
                Collection.model_validate_json(json.dumps(data))
        self.path.write_bytes(b'{"PRIVATE_SAMPLE":')
        self.command(["discovery", "review", self.path], code=2)
        self.command(["discovery", "add", self.path, "--out", self.root / "new"], code=2)
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_import_failures_and_cancel(self):
        for answers, code in [
            ("\n", 0),
            (SAMPLE + "\nno\n", 0),
            (SAMPLE, 2),
            ("caption\npaste\nPRIVATE_SAMPLE", 2),
            (f"idea\nfile\n{self.path}\n", 1),
        ]:
            self.command(self.create, answers, code)
        self.assertEqual(list(self.root.iterdir()), [])
        bad = self.root / "bad.txt"
        bad.write_bytes(b"PRIVATE_SAMPLE\xff")
        self.command(self.create, f"caption\nfile\n{bad}\n", 2)
        self.assertFalse(self.path.exists())

    def test_interruption_and_save_failures(self):
        for exc, code in [(KeyboardInterrupt(), 130), (OSError("PRIVATE_SAMPLE"), 1)]:
            with patch("creator_identity.local.os.link", side_effect=exc):
                self.command(self.create, SAMPLE + "\nyes\n", code)
            self.assertEqual(list(self.root.iterdir()), [])
        self.command(self.create, SAMPLE + "\nyes\n")
        original = self.path.read_bytes()
        link = self.root / "link"
        link.symlink_to(self.path)
        for dest in [link, self.path]:
            self.command(
                ["discovery", "add", self.path, "--out", dest],
                "skill\n\nDrawing\nNotes\ndiscovery\n\nyes\n",
                1,
            )
        self.assertTrue(link.is_symlink())
        self.assertEqual(self.path.read_bytes(), original)
        duplicate = self.root / "duplicate"
        self.command(["discovery", "add", self.path, "--out", duplicate], SAMPLE + "\n")
        self.assertFalse(duplicate.exists())

    def test_optional_onboarding_all_stages(self):
        starters = {
            "aspiring": "interests or skills",
            "emerging": "idea or caption",
            "established": "previous title",
            "unsure": "activity",
        }
        for stage, hint in starters.items():
            profile = self.root / stage
            collection = self.root / (stage + ".json")
            out = self.command(
                ["profile", "create", "--out", profile],
                f"{stage}\n\ndiscovery\nyes\n{collection}\n" + SAMPLE + "\nyes\n",
            )
            self.assertIn(hint, out)
            self.assertEqual(
                json.loads(profile.read_bytes()), {"schema_version": 2, "stage": stage}
            )
            self.assertIn("PRIVATE_SAMPLE", collection.read_text())
        for i, (end, code) in enumerate(
            [
                ("\n", 0),
                (f"{self.path}\n" + SAMPLE + "\nno\n", 0),
                (f"{self.path}\n" + SAMPLE, 2),
                (f"{self.path}\n" + SAMPLE + "\nyes\n", 1),
            ]
        ):
            profile = self.root / f"skip{i}"
            with patch("creator_identity.discovery.save_record", side_effect=OSError):
                self.command(
                    ["profile", "create", "--out", profile], "\ndiscovery\nyes\n" + end, code
                )
            self.assertEqual(json.loads(profile.read_bytes()), {"schema_version": 2})
            self.assertFalse(self.path.exists())

    def test_samples_never_reach_drafts(self):
        def run(args):
            return subprocess.run(
                [sys.executable, "-B", "-m", "creator_identity", *args],
                cwd=ROOT,
                env={"PYTHONUTF8": "1"},
                capture_output=True,
                timeout=15,
            )

        for i in range(2):
            if i:
                self.command(self.create, SAMPLE + "\nyes\n")
            result = run(["draft", "examples/basil.json", "--out-dir", self.root / str(i)])
            self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("draft.json", "draft.md"):
            self.assertEqual(
                (self.root / "0" / name).read_bytes(), (self.root / "1" / name).read_bytes()
            )
        result = run(
            [
                "draft",
                "examples/basil.json",
                "--profile",
                self.path,
                "--out-dir",
                self.root / "bad",
            ]
        )
        self.assertEqual(result.returncode, 2)
        self.assertNotIn(b"PRIVATE_SAMPLE", result.stderr)
        self.assertFalse((self.root / "bad").exists())
