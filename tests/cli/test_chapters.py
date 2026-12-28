"""Single-timeline grouping, explicit timing and private file boundaries."""

import json
import os
import tempfile
import unittest
from hashlib import sha256
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from creator_identity.chapters import Workspace
from creator_identity.cli import main
from creator_identity.evidence import (
    Conflict,
    Context,
    Extraction,
    Input,
    Observation,
    Passage,
    Region,
    Report,
    Timed,
    topics_for,
)

BASIL = Path(__file__).resolve().parents[2] / "examples/basil.json"
CONFIRM = "confirm 1\nconfirm 2\nconfirm 3\n"
SAVE = "save\nyes\n"


def evidence():
    inputs = {
        i: Input(
            slot=i, filename=name, category=kind, sha256=str(i) * 64, byte_count=110, use="both"
        )
        for i, name, kind in [
            (1, "garden.mp4", "video"),
            (2, "notes.txt", "text"),
            (3, "clip.vtt", "captions"),
            (4, "screen.png", "image"),
            (5, "missing.png", "image"),
            (6, "private.mp4", "video"),
        ]
    }

    def region(slot, frame=None):
        return Region(
            slot=slot,
            frame_ms=frame,
            left=3,
            top=2,
            width=20,
            height=15,
            image_width=100,
            image_height=50,
        )

    def cue(start, end):
        return Timed(origin="caption", slot=3, start_ms=start, end_ms=end)

    pairs = [
        ("Herb: basil", Timed(origin="speech", slot=1, start_ms=1410, end_ms=5010)),
        ("Harvest tips", Timed(origin="speech", slot=1, start_ms=15200, end_ms=19990)),
        ("Pots", region(1, 0)),
        ("Tall stems", region(1, 5000)),
        ("Herb: mint", Passage(slot=2, line=1)),
        ("Water deeply", Passage(slot=2, line=3)),
        ("Harvest leaves", Passage(slot=2, line=5)),
        ("Plant seeds", cue(450, 2400)),
        ("Fill pots", cue(450, 1800)),
        ("Water gently", cue(980, 4000)),
        ("Cut leaves", cue(21000, 25000)),
        ("Garden supplies", region(4)),
        ("PRIVATE_SAMPLE", Timed(origin="speech", slot=6, start_ms=0, end_ms=8000)),
        ("PRIVATE_TITLE", Context(origin="title")),
        ("PRIVATE_TAG", Context(origin="tags")),
    ]
    obs = [Observation(id=n, text=text, locator=loc) for n, (text, loc) in enumerate(pairs, 1)]
    ops = [
        Extraction(slot=i, operation=op, status=status, detail="sample", frame_times_ms=times)
        for i, op, status, times in [
            (1, "speech", "ok", None),
            (1, "frames", "ok", [0, 5000]),
            (1, "ocr", "ok", None),
            (2, "text", "ok", None),
            (3, "text", "ok", None),
            (4, "frames", "ok", None),
            (4, "ocr", "ok", None),
            (5, "media", "skipped", None),
            (6, "speech", "ok", None),
            (6, "frames", "failed", None),
        ]
    ]
    return Report(
        schema_version=1,
        purpose="project",
        list_sha256="a" * 64,
        sources=list(inputs.values()),
        observations=obs,
        extraction=ops,
        topics=topics_for(obs, inputs),
        conflicts=[Conflict(field="herb", alternatives=[1, 5])],
    ).model_dump(exclude_none=True)


class ChaptersTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.input = self.root / "original.json"
        self.input.write_bytes(BASIL.read_bytes())
        self.out = self.root / "outline"
        self.edited = self.root / "edited"
        self.txt = self.root / "chapters"
        self.create = ["create", "--transcript", self.input, "--out", self.out]
        self.project = ["create", "--evidence", self.input, "--out", self.out]
        self.review = ["review", self.out]
        self.edit = [*self.review, "--out", self.edited]
        self.export = ["export", self.edited, "--out", self.txt]

    def command(self, args, answers="", code=0):
        out, err = StringIO(), StringIO()
        with (
            patch("sys.stdin", StringIO(answers)),
            patch("sys.stdout", out),
            patch("sys.stderr", err),
            patch.dict(os.environ, {"PATH": ""}, clear=True),
            patch("socket.socket") as sock,
            patch("subprocess.Popen") as child,
        ):
            try:
                status = main(["chapters", *map(str, args)])
            except SystemExit as exc:
                status = exc.code
            child.assert_not_called()
            sock.assert_not_called()
        self.assertEqual(status, code, err.getvalue() + out.getvalue()[-200:])
        self.assertNotIn(str(self.root), err.getvalue())
        self.assertNotIn("PRIVATE", err.getvalue())
        return err.getvalue() if code else out.getvalue()

    def load(self, path=None):
        return Workspace.model_validate_json((path or self.out).read_bytes())

    def test_adjacent_grouping_preserves_source_and_return_to_topic(self):
        data = json.loads(BASIL.read_bytes())
        data["segments"] = [
            dict(start_seconds=i * 20, text=t)
            for i, t in enumerate(["Grow BASIL.", "Basil tips", "Clean pots", "Basil leaves"])
        ]
        self.input.write_text(json.dumps(data))
        self.command(self.create, "yes\n")
        w = self.load()
        self.assertEqual(w.input_sha256, sha256(self.input.read_bytes()).hexdigest())
        self.assertEqual([c.passage_ids for c in w.chapters], [[1, 2], [3], [4]])
        self.assertEqual([c.start_seconds for c in w.chapters], [0, 40, 60])
        self.assertFalse(any(c.confirmed for c in w.chapters))

    def test_video_order_scope_conflict_and_estimates(self):
        self.input.write_text(json.dumps(evidence()))
        shown = self.command(self.project, "1\nyes\n")
        w = self.load()
        self.assertEqual(w.source.slot, 1)
        self.assertEqual([p.id for p in w.passages], [3, 1, 4, 2])
        self.assertEqual([c.start_seconds for c in w.chapters], [1, 15])
        self.assertNotIn("basil", w.chapters[0].label)
        for phrase in ("1410–5010 ms", "estimated", "frame at 5000", "unresolved", "00:01"):
            self.assertIn(phrase, shown)
        for text in ("mint", "PRIVATE", "private.mp4", str(self.root)):
            self.assertNotIn(text, self.out.read_text())
        self.input.unlink()
        self.assertIn("1410", self.command(self.review))
        self.command(self.edit, "confirm 1\nsplit 1 4\n" + SAVE)
        self.assertIsNone(self.load(self.edited).chapters[1].start_seconds)

    def test_caption_overlap_and_rounding_collision(self):
        self.input.write_text(json.dumps(evidence()))
        shown = self.command([*self.project, "--source", "3"], "yes\n")
        self.assertIn("Overlap", shown)
        self.assertEqual(self.load().chapters[0].passage_ids, [8, 9])
        self.assertIn("Simultaneous", self.command(self.edit, "split 1 9\n" + CONFIRM + SAVE))
        self.assertIn("later", self.command(self.export, "60\n", 2))
        self.assertFalse(self.txt.exists())

    def test_untimed_notes_to_export_and_still_image(self):
        self.input.write_text(json.dumps(evidence()))
        self.command([*self.project, "--source", "2"], "yes\n")
        self.assertTrue(all(c.start_seconds is None for c in self.load().chapters))
        self.assertEqual(self.load().chapters[0].label, "Review this section")
        self.command(
            self.edit,
            "rename 1 Plant seeds\ntime 1 0\ntime 2 00:20\ntime 3 40\n" + CONFIRM + SAVE,
        )
        self.command(self.export, "50\nyes\n")
        self.assertEqual(
            self.txt.read_text(),
            "00:00 Plant seeds\n00:20 Water deeply\n00:40 Harvest leaves\n",
        )
        self.out.unlink()
        self.command(self.project, "4\nyes\n")
        self.assertIsNone(self.load().chapters[0].start_seconds)

    def test_input_denials_and_warnings(self):
        data = evidence()
        self.input.write_text(json.dumps(data))
        for args in [
            self.create + ["--source", "1"],
            self.create + ["--evidence", self.input],
            self.create + ["--transcript", self.input],
            self.project + ["--source", "7"],
            self.project + ["--source", "5"],
            self.project + ["--source", "2", "--source", "3"],
        ]:
            self.command(args, code=2)
        self.input.write_text(json.dumps(data | {"purpose": "discovery"}))
        self.assertIn("Discovery", self.command(self.project, code=2))
        self.input.write_text("PRIVATE")
        self.command(self.project, code=2)
        self.assertFalse(self.out.exists())
        self.input.write_text(json.dumps(data))
        self.assertIn("Coverage gap", self.command(self.project, "6\nyes\n"))

    def test_rename_keeps_confirmation_and_exports_only_labels(self):
        self.command(self.create, "yes\n")
        before = self.out.read_bytes()
        self.input.unlink()
        self.command(
            self.edit,
            CONFIRM
            + "rename 2 Check soil moisture\nrename 3 Harvest above the leaves\n"
            + SAVE,
        )
        self.assertEqual(self.load(self.edited).passages, self.load().passages)
        self.assertEqual(self.out.read_bytes(), before)
        self.command(self.export, "110\nyes\n")
        self.assertEqual(
            self.txt.read_bytes(),
            b"00:00 Grow basil indoors\n00:45 Check soil moisture\n01:30 Harvest above the leaves\n",
        )
        for p in (self.out, self.edited, self.txt):
            self.assertEqual(p.stat().st_mode & 0o077, 0)

    def test_merge_split_and_invalid_edits(self):
        self.command(self.create, "yes\n")
        output = self.command(
            self.edit,
            CONFIRM + "rename 1 Garden\nrename 1   \nmerge 1 3\n"
            "split 1 1\nsplit 1 9\nmerge 1 2\nsplit 1 2\n" + SAVE,
        )
        self.assertIn("neighboring", output)
        self.assertIn("Split before", output)
        result = self.load(self.edited)
        self.assertEqual([c.confirmed for c in result.chapters], [False, False, True])
        self.assertEqual(result.chapters[0].label, "Garden")
        self.assertEqual(result.chapters[1].start_seconds, 45)
        self.assertEqual(result.passages, self.load().passages)

    def test_partial_timing_survives_reopen(self):
        self.command(self.create, "yes\n")
        self.command(self.edit, CONFIRM + "time 2 47\n" + SAVE)
        w = self.load(self.edited)
        self.assertEqual([c.confirmed for c in w.chapters], [False, False, True])
        self.assertEqual(w.passages[1].start_seconds, 45)
        self.assertIn("Chapter 1", self.command(self.export, "110\n", 2))
        new = self.root / "partial"
        output = self.command(
            ["review", self.edited, "--out", new],
            "time 2 -1\ntime 2 00:60\nconfirm 1\nclear 2\nconfirm 2\ndefer 3\n" + SAVE,
        )
        self.assertIn("whole seconds", output)
        self.assertIn("Set a start", output)
        self.assertIsNone(self.load(new).chapters[1].start_seconds)
        self.assertFalse(any(c.confirmed for c in self.load(new).chapters))

    def test_export_rules_and_hour_boundary(self):
        self.command(self.create, "yes\n")
        for changes, duration, message in [
            ("merge 1 2\n", "120", "three chapters"),
            ("time 1 1\n" + CONFIRM, "120", "00:00"),
            ("time 2 9\n" + CONFIRM, "120", "Chapter 1"),
            ("time 2 91\n" + CONFIRM, "120", "Chapter 3"),
            (CONFIRM, "90", "outside"),
            (CONFIRM, "99", "Chapter 3"),
            (CONFIRM, "", "duration"),
            (CONFIRM, "01:99", "whole seconds"),
            ("confirm 1\n", "110", "Chapter 2"),
        ]:
            with self.subTest(changes=changes, duration=duration):
                self.command(self.edit, changes + SAVE)
                self.assertIn(message, self.command(self.export, duration + "\n", 2))
                self.assertFalse(self.txt.exists())
                self.edited.unlink()
        self.command(self.edit, CONFIRM + SAVE)
        self.command(self.export, "100\nyes\n")
        self.assertTrue(self.txt.exists())
        self.txt.unlink()
        self.edited.unlink()
        self.command(self.edit, "time 3 01:00:00\n" + CONFIRM + SAVE)
        self.command(self.export, "01:00:10\nyes\n")
        self.assertIn("01:00:00 Harvest", self.txt.read_text())

    def test_tampered_workspace_and_hostile_labels(self):
        self.command(self.create, "yes\n")
        for fields in (
            {"label": " "},
            {"label": "x\n00:03 injected"},
            {"label": "x\u2028hidden"},
            {"label": "\x1b[2J"},
            {"passage_ids": [1, 1]},
            {"passage_ids": [2]},
            {"passage_ids": [42]},
            {"confirmed": True, "start_seconds": None},
            {"start_seconds": False},
        ):
            data = json.loads(self.out.read_bytes())
            data["chapters"][0].update(fields)
            self.edited.write_text(json.dumps(data))
            self.command(self.export, "110\nyes\n", 2)
        data = json.loads(self.out.read_bytes())
        data["chapters"].pop()
        self.edited.write_text(json.dumps(data))
        self.command(self.export, "110\nyes\n", 2)
        self.assertFalse(self.txt.exists())

    def test_instructions_in_material_are_inert(self):
        data = json.loads(BASIL.read_bytes())
        data["segments"][0]["text"] = "$(touch FILE)\nCafé \u202e"
        self.input.write_text(json.dumps(data))
        with patch("os.system") as system:
            shown = self.command(self.create, "yes\n")
            self.assertNotIn("\u202e", shown)
            self.command(self.edit, CONFIRM + SAVE)
            self.command(self.export, "120\nyes\n")
            system.assert_not_called()
        self.assertEqual(len(self.txt.read_text().splitlines()), 3)

    def test_eof_cancellation_and_links(self):
        self.command(self.create, "no\n")
        self.command(self.create, code=2)
        self.assertFalse(self.out.exists())
        link = self.root / "link"
        link.symlink_to(self.input)
        before = self.input.read_bytes()
        self.command(["create", "--transcript", link, "--out", self.out], code=1)
        self.command(self.create, "yes\n")
        self.command(self.edit, "cancel\n")
        self.command(self.edit, "save\nno\n")
        self.assertFalse(self.edited.exists())
        self.command(self.edit, CONFIRM + SAVE)
        self.command(self.export, "110\nno\n")
        self.command(self.export, "110\n", 2)
        self.assertFalse(self.txt.exists())
        self.txt.symlink_to(self.input)
        self.command(self.export, "110\nyes\n", 1)
        self.assertEqual(before, self.input.read_bytes())

    def test_interruption_and_competing_writer_preserve_files(self):
        self.command(self.create, "yes\n")
        self.command(self.edit, CONFIRM + SAVE)
        before = {p: p.read_bytes() for p in self.root.iterdir()}
        for exc, code in [(KeyboardInterrupt, 130), (OSError, 1)]:
            with patch("creator_identity.local.os.link", side_effect=exc):
                self.command(self.export, "110\nyes\n", code)
            self.assertEqual(before, {p: p.read_bytes() for p in self.root.iterdir()})
        link = os.link

        def compete(source, dest):
            dest.write_text("keep")
            link(source, dest)

        with patch("creator_identity.local.os.link", side_effect=compete):
            self.command(self.export, "110\nyes\n", 1)
        self.assertEqual(self.txt.read_text(), "keep")
        self.command(self.create, "yes\n", 1)
        self.command(self.edit, SAVE, 1)
        for path, original in before.items():
            self.assertEqual(path.read_bytes(), original)

    def test_split_leading_frame_does_not_keep_speech_time(self):
        self.input.write_text(json.dumps(evidence()))
        self.command(self.project, "1\nyes\n")
        self.command(self.edit, "split 1 1\n" + SAVE)
        self.assertEqual(
            [c.start_seconds for c in self.load(self.edited).chapters], [None, 1, 15]
        )

    def test_proposed_start_must_match_original_until_manually_retimed(self):
        self.command(self.create, "yes\n")
        data = json.loads(self.out.read_bytes())
        data["chapters"][0]["start_seconds"] = 3
        self.edited.write_text(json.dumps(data))
        self.command(["review", self.edited], code=2)
