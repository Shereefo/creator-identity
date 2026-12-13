"""Exercise the user-facing command in temporary directories with no credentials."""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from creator_identity.cli import main
from creator_identity.models import Draft

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "examples/basil.json"
EXPECTED = {
    "generated_at": "2026-01-15T12:00:00Z",
    "title": "Grow basil indoors",
    "description": "Learn when to water and how to harvest.",
    "chapters": [
        {"start_seconds": 0, "label": "Grow basil indoors"},
        {"start_seconds": 45, "label": "Check the soil before watering"},
        {"start_seconds": 90, "label": "Harvest above a pair of leaves"},
    ],
}
MARKDOWN = """# Grow basil indoors

Learn when to water and how to harvest.

## Chapters

- 00:00 Grow basil indoors
- 00:45 Check the soil before watering
- 01:30 Harvest above a pair of leaves

Generated at 2026-01-15T12:00:00Z
"""


class CommandTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "new drafts" / "basil"
        self.source = self.root / "input.json"

    def run_cli(self, source, output, code=0, zone="UTC"):
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "creator_identity",
                "draft",
                source,
                "--out-dir",
                output,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=15,
            env={"TZ": zone, "PYTHONUTF8": "1"},
        )
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual(result.stdout, "")
        if code:
            self.assertTrue(result.stderr.strip())
            self.assertNotIn("Traceback", result.stderr)
            self.assertNotIn("PRIVATE_SAMPLE", result.stderr)
        else:
            self.assertEqual(result.stderr, "")

    def test_example_pair_and_reproducibility(self):
        self.run_cli(INPUT, self.out)
        self.assertEqual({p.name for p in self.out.iterdir()}, {"draft.json", "draft.md"})
        data = (self.out / "draft.json").read_bytes()
        self.assertEqual(Draft.model_validate_json(data).model_dump(), EXPECTED)
        self.assertEqual((self.out / "draft.md").read_bytes(), MARKDOWN.encode())
        other = self.root / "repeat"
        self.run_cli(INPUT, other, zone="America/Detroit")
        for path in self.out.iterdir():
            self.assertEqual(path.read_bytes(), (other / path.name).read_bytes())

    def test_invalid_documents_leave_no_output(self):
        base = json.loads(INPUT.read_bytes())
        invalid = [
            b'{"PRIVATE_SAMPLE":',
            b"\xff",
            b"null",
            {"segments": base["segments"]},
            base | {"generated_at": "2026-02-30T00:00:00Z"},
            base | {"generated_at": "2026-01-01T12:00:00"},
            base | {"generated_at": "2026-01-01T12:00:00+01:00"},
            base | {"generated_at": 1234},
            base | {"segments": []},
            base | {"PRIVATE_SAMPLE": "ignored?"},
        ]
        for starts in [[1], [-1], [0, 3, 3], [0, 5, 1], ["0"], [False], [0.0]]:
            invalid.append(
                base
                | {"segments": [{"start_seconds": n, "text": "PRIVATE_SAMPLE"} for n in starts]}
            )
        for text in ["  \n", "\x1c", "\x00", None, 123]:
            invalid.append(base | {"segments": [{"start_seconds": 0, "text": text}]})
        for i, obj in enumerate(invalid):
            with self.subTest(case=i):
                data = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
                self.source.write_bytes(data)
                self.run_cli(self.source, self.out, code=2)
                self.assertFalse(self.out.parent.exists())

    def test_missing_file(self):
        self.run_cli(self.source, self.out, code=1)
        self.assertFalse(self.out.parent.exists())

    def test_existing_directory_and_edits_survive(self):
        self.out.mkdir(parents=True)
        self.run_cli(INPUT, self.out, code=1)
        self.assertEqual(list(self.out.iterdir()), [])
        edited = self.out / "draft.md"
        edited.write_text("Edited by hand")
        self.run_cli(INPUT, self.out, code=1)
        self.assertEqual(list(self.out.iterdir()), [edited])
        self.assertEqual(edited.read_text(), "Edited by hand")

    def test_symlinks_including_dangling_targets(self):
        target = self.root / "target"
        link = self.root / "link"
        link.symlink_to(target, target_is_directory=True)
        self.run_cli(INPUT, link, code=1)
        self.assertFalse(target.exists())
        target.mkdir()
        self.run_cli(INPUT, link, code=1)
        self.assertTrue(link.is_symlink())
        self.assertEqual(list(target.iterdir()), [])

    def test_failure_on_second_write_cleans_up(self):
        write = Path.write_text
        calls = []

        def interrupt(path, *args, **kwargs):
            calls.append(path.name)
            if len(calls) == 2:
                raise OSError("PRIVATE_SAMPLE")
            return write(path, *args, **kwargs)

        error = io.StringIO()
        with patch.object(Path, "write_text", interrupt), contextlib.redirect_stderr(error):
            code = main(["draft", str(INPUT), "--out-dir", str(self.out)])
        self.assertEqual(calls, ["draft.json", "draft.md"])
        self.assertEqual(code, 1)
        self.assertNotIn("PRIVATE_SAMPLE", error.getvalue())
        self.assertEqual(list(self.out.parent.iterdir()), [])
