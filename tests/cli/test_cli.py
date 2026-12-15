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
FRIENDLY = ROOT / "examples/profiles/friendly.json"
DIRECT = ROOT / "examples/profiles/direct.json"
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

    def run_cli(self, source, output, code=0, zone="UTC", profile=None):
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
                *(["--profile", profile] if profile is not None else []),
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
        return result.stderr

    def test_example_pair_and_reproducibility(self):
        cases = [
            (None, EXPECTED["title"], EXPECTED["description"]),
            (
                FRIENDLY,
                "Grow basil inside",
                "Welcome, new gardeners! Learn when to water and how to harvest.",
            ),
            (
                DIRECT,
                "GROW BASIL INDOORS",
                "For home cooks — Learn when to water and how to pick.",
            ),
        ]
        inputs = {path: path.read_bytes() for path in (INPUT, FRIENDLY, DIRECT)}
        for profile, title, description in cases:
            with self.subTest(profile=profile):
                expected = EXPECTED | {"title": title, "description": description}
                markdown = MARKDOWN.replace(EXPECTED["title"], title, 1).replace(
                    EXPECTED["description"], description
                )
                for zone in ("UTC", "America/Detroit"):
                    out = self.root / (profile.stem if profile else "default") / zone
                    self.run_cli(INPUT, out, zone=zone, profile=profile)
                    self.assertEqual(
                        {p.name for p in out.iterdir()},
                        {"draft.json", "draft.md", "profile-reference.json"},
                    )
                    data = (out / "draft.json").read_bytes()
                    self.assertEqual(Draft.model_validate_json(data).model_dump(), expected)
                    encoded = json.dumps(expected, indent=2, ensure_ascii=False) + "\n"
                    self.assertEqual(data, encoded.encode())
                    self.assertEqual((out / "draft.md").read_bytes(), markdown.encode())
        for path, original in inputs.items():
            self.assertEqual(path.read_bytes(), original)

    def test_invalid_profile_never_falls_back_or_leaks_values(self):
        base = json.loads(FRIENDLY.read_bytes()) | {"audience": "PRIVATE_SAMPLE"}
        invalid = [
            b'{"PRIVATE_SAMPLE":',
            b"\xff",
            None,
            *[{k: v for k, v in base.items() if k != field} for field in base],
            base | {"PRIVATE_SAMPLE": 1},
            base | {"audience": " \n "},
            base | {"audience": 123},
            base | {"tone": "PRIVATE_SAMPLE"},
            base | {"title_style": "PRIVATE_SAMPLE"},
            base | {"preferred_words": []},
        ]
        for word in ("", "two words", "hi!", "b2", " trim", "PRIVATE_SAMPLE"):
            invalid.append(base | {"preferred_words": {word: "mint"}})
            invalid.append(base | {"preferred_words": {"mint": word}})
        invalid.append(base | {"preferred_words": {"mint": 2}})
        for i, obj in enumerate(invalid):
            with self.subTest(case=i):
                data = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
                self.source.write_bytes(data)
                error = self.run_cli(INPUT, self.out, code=2, profile=self.source)
                self.assertIn("profile", error)
                self.assertFalse(self.out.parent.exists())

    def test_profile_read_errors_and_preservation(self):
        for path in (self.source, self.root):
            error = self.run_cli(INPUT, self.out, code=1, profile=path)
            self.assertIn("profile", error)
            self.assertFalse(self.out.parent.exists())
        self.run_cli(INPUT, self.out)
        before = {p: p.read_bytes() for p in self.out.iterdir()}
        self.run_cli(INPUT, self.out, code=1, profile=self.source)
        self.source.write_bytes(b"{}")
        self.run_cli(INPUT, self.out, code=2, profile=self.source)
        self.assertEqual({p: p.read_bytes() for p in self.out.iterdir()}, before)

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
        self.run_cli(INPUT, self.out, code=1, profile=FRIENDLY)
        self.assertEqual(list(self.out.iterdir()), [edited])
        self.assertEqual(edited.read_text(), "Edited by hand")

    def test_symlinks_including_dangling_targets(self):
        target = self.root / "target"
        link = self.root / "link"
        link.symlink_to(target, target_is_directory=True)
        self.run_cli(INPUT, link, code=1)
        self.run_cli(INPUT, link, code=1, profile=DIRECT)
        self.assertFalse(target.exists())
        target.mkdir()
        self.run_cli(INPUT, link, code=1)
        self.run_cli(INPUT, link, code=1, profile=DIRECT)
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

        for options in ([], ["--profile", str(FRIENDLY)]):
            calls.clear()
            error = io.StringIO()
            with patch.object(Path, "write_text", interrupt), contextlib.redirect_stderr(error):
                code = main(["draft", str(INPUT), "--out-dir", str(self.out), *options])
            self.assertEqual(calls, ["draft.json", "draft.md"])
            self.assertEqual(code, 1)
            self.assertNotIn("PRIVATE_SAMPLE", error.getvalue())
            self.assertEqual(list(self.out.parent.iterdir()), [])

    def test_profile_create_and_reuse(self):
        command = [sys.executable, "-B", "-m", "creator_identity", "profile", "create"]

        def run(options, answers):
            return subprocess.run(
                command + options,
                input=answers,
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=15,
                env={"PYTHONUTF8": "1"},
            )

        missing = run([], "")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("--out", missing.stderr)
        self.assertEqual(missing.stdout, "")
        for example, answers in [
            (FRIENDLY, "new gardeners\nfriendly\nindoors\ninside\n\nplain\nyes\n"),
            (DIRECT, "home cooks\ndirect\nharvest\npick\n\nuppercase\nyes\n"),
        ]:
            saved = self.root / example.name
            result = run(
                ["--out", saved], "\npreferences\n" + answers.replace("yes\n", "\nyes\n")
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            self.assertIn("Profile saved", result.stdout)
            original = saved.read_bytes()
            self.assertEqual(
                json.loads(original), {"schema_version": 2, **json.loads(example.read_bytes())}
            )
            first = self.root / example.stem
            reference = self.root / (example.stem + "-reference")
            self.run_cli(INPUT, first, profile=saved)
            self.run_cli(INPUT, reference, profile=example)
            for name in ("draft.json", "draft.md"):
                self.assertEqual((first / name).read_bytes(), (reference / name).read_bytes())
        mint = {
            "generated_at": "2026-04-03T12:00:00Z",
            "segments": [{"start_seconds": 0, "text": "Grow mint indoors. Use a pot."}],
        }
        self.source.write_text(json.dumps(mint))
        profile = self.root / FRIENDLY.name
        before = [p.read_bytes() for p in (profile, INPUT, self.source)]
        self.run_cli(self.source, self.out, profile=profile)
        draft = json.loads((self.out / "draft.json").read_bytes())
        self.assertEqual(
            draft,
            {
                "generated_at": mint["generated_at"],
                "title": "Grow mint inside",
                "description": "Welcome, new gardeners! Use a pot.",
                "chapters": [{"start_seconds": 0, "label": "Grow mint indoors"}],
            },
        )
        self.assertEqual(before, [p.read_bytes() for p in (profile, INPUT, self.source)])

    def test_change_stage_and_draft(self):
        def change(source, dest, answers, code=0):
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "creator_identity",
                    "profile",
                    "change-stage",
                    source,
                    "--out",
                    dest,
                ],
                input=answers,
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=15,
                env={"PYTHONUTF8": "1"},
            )
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertNotIn("PRIVATE_SAMPLE", result.stderr)
            return result.stdout

        self.source.write_text('{"schema_version":2}')
        original = self.source.read_bytes()
        first = self.root / "first"
        second = self.root / "second"
        third = self.root / "third"
        change(self.source, first, "aspiring\nPRIVATE_SAMPLE\nyes\n")
        self.assertEqual(self.source.read_bytes(), original)
        before = first.read_bytes()
        for i, path in enumerate([first, self.source]):
            out = self.root / f"draft{i}"
            self.run_cli(INPUT, out, profile=path)
            self.assertEqual(json.loads((out / "draft.json").read_bytes()), EXPECTED)
            self.assertEqual((out / "draft.md").read_text(), MARKDOWN)
        change(first, second, "emerging\nNew ideas\nyes\n")
        self.assertEqual(first.read_bytes(), before)
        change(second, third, "aspiring\nyes\nUpdated\nyes\n")
        self.assertEqual(
            json.loads(third.read_bytes())["discovery_answers"],
            {"aspiring": "Updated", "emerging": "New ideas"},
        )
        legacy = self.root / "legacy"
        change(FRIENDLY, legacy, "unsure\n\nyes\n")
        self.assertEqual(
            json.loads(legacy.read_bytes()),
            json.loads(FRIENDLY.read_bytes()) | {"stage": "unsure", "schema_version": 2},
        )
        change(first, second, "unsure\n\nyes\n", 1)
        change(first, self.out, "unsure\n\nno\n")
        change(first, self.out, "unsure\n", 2)
        change(self.root / "missing", self.out, "", 1)
        self.source.write_text('{"suggestions":"PRIVATE_SAMPLE"}')
        change(self.source, self.out, "", 2)
        self.assertFalse(self.out.exists())

    def test_invalid_versioned_profiles(self):
        for fields in [{"schema_version": v} for v in (None, True, 1, 2.0, "2", 3)] + [
            {"stage": "unknown"},
            {"audience": None},
            {"tone": None},
            {"niches": "gardening"},
            {"niches": [""]},
            {"brand_values": ["Fair play", "fair   PLAY"]},
            {"personality_traits": [1]},
            {"writing_preferences": [None]},
            {"discovery_answers": {"wrong": "PRIVATE_SAMPLE"}},
            {"suggestions": ["PRIVATE_SAMPLE"]},
        ]:
            with self.subTest(fields=fields):
                self.source.write_text(json.dumps({"schema_version": 2} | fields))
                self.run_cli(INPUT, self.out, code=2, profile=self.source)
                self.assertFalse(self.out.exists())
