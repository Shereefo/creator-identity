"""Offline purpose filters, reports, creator review and file boundaries."""

import json
import os
import tempfile
import unittest
from hashlib import sha256
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from creator_identity.cli import main
from creator_identity.evidence import Report
from creator_identity.sources import read_source


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "garden.json"
        self.report = self.root / "report.json"
        self.reviewed = self.root / "reviewed.json"
        self.image = self.root / "photo.png"
        self.image.write_bytes(b"\x89PNG\r\n\x1a\nprivate")
        self.items = []
        for name, data, use in [
            ("notes.txt", "Herb: mint\n\nCafé basil basil\n", "both"),
            ("private.txt", "PRIVATE_SAMPLE", "discovery"),
            (
                "clip.vtt",
                "WEBVTT\n\n00:01.250 --> 00:03.875\nWelcome, the herb is basil, grow it.\n\n00:02.123 --> 00:04.111\nFlowers",
                "project",
            ),
        ]:
            path = self.root / name
            path.write_text(data)
            self.items.append(read_source(path).model_dump() | {"use": use})
        self.save_list()
        self.analyze = ["analyze", self.source, "--out", self.report]
        self.review = ["evidence", "review", self.report]
        self.edit = [*self.review, "--out", self.reviewed]

    def save_list(self):
        self.source.write_text(
            json.dumps(
                dict(
                    schema_version=1,
                    sources=self.items,
                    working_title={"value": "Private discovery title", "use": "discovery"},
                    tags={"value": "Basil, Small spaces", "use": "project"},
                )
            )
        )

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
        self.assertNotIn(str(self.root), err.getvalue())
        self.assertNotIn("PRIVATE_SAMPLE", err.getvalue())
        return out.getvalue()

    def test_text_only_provenance_without_tools(self):
        with (
            patch.dict(os.environ, {"PATH": ""}, clear=True),
            patch("subprocess.Popen") as child,
        ):
            output = self.command(self.analyze, "yes\n")
            child.assert_not_called()
        self.assertNotIn("private.txt", output)
        raw = self.report.read_bytes()
        self.assertNotIn(b"PRIVATE_SAMPLE", raw)
        self.assertNotIn(b"Private discovery", raw)
        self.assertNotIn(str(self.root).encode(), raw)
        self.assertEqual(self.report.stat().st_mode & 0o077, 0)
        data = Report.model_validate_json(raw)
        self.assertEqual(data.list_sha256, sha256(self.source.read_bytes()).hexdigest())
        self.assertEqual([s.slot for s in data.sources], [1, 3])
        self.assertEqual(data.observations[1].locator.line, 3)
        self.assertEqual(data.observations[1].text, "Café basil basil")
        self.assertEqual(data.observations[2].locator.start_ms, 1250)
        self.assertEqual(data.observations[3].locator.end_ms, 4111)
        topics = {t.term: t for t in data.topics}
        self.assertEqual(topics["basil"].observations, [2, 3, 5])
        self.assertEqual((topics["basil"].mentions, topics["basil"].distinct_sources), (4, 2))
        self.assertTrue(topics["basil"].recurring)
        self.assertEqual(topics["small spaces"].distinct_sources, 0)
        self.assertEqual(data.conflicts[0].alternatives, [1, 3])
        self.assertIsNone(data.conflicts[0].selected)

    def test_discovery_and_exclusions_recompute(self):
        self.command([*self.analyze, "--purpose", "discovery"], "yes\n")
        discovery = self.report.read_text()
        self.assertIn("PRIVATE_SAMPLE", discovery)
        self.assertIn("Private discovery title", discovery)
        self.assertNotIn("Flowers", discovery)
        self.assertNotIn("Small spaces", discovery)
        self.report.unlink()
        self.command([*self.analyze, "--exclude", "3", "--exclude", "tags"], "yes\n")
        data = Report.model_validate_json(self.report.read_bytes())
        self.assertFalse(data.conflicts)
        self.assertEqual(len(data.observations), 2)
        self.assertFalse(any(t.recurring for t in data.topics))
        self.assertEqual(next(t.mentions for t in data.topics if t.term == "basil"), 2)

    def test_copy_decisions_and_read_only_review_without_sources(self):
        self.command(self.analyze, "yes\n")
        self.source.unlink()
        original = self.report.read_bytes()
        self.assertIn("unresolved", self.command(self.review))
        self.command(self.edit, "\n99\n3\nyes\n")
        saved = json.loads(self.reviewed.read_bytes())
        self.assertEqual(saved["conflicts"][0]["selected"], 3)
        self.assertEqual(saved["observations"], json.loads(original)["observations"])
        for choice, expected in [
            ("\n", "selected observation 3"),
            ("unresolved\n", "unresolved"),
            ("correct\n\nboth herbs\n", "creator correction 'both herbs'"),
        ]:
            new = self.root / "new.json"
            self.command(
                ["evidence", "review", self.reviewed, "--out", new], "\n" + choice + "yes\n"
            )
            self.assertIn(expected, self.command(["evidence", "review", new]))
            new.unlink()
        self.assertEqual(self.report.read_bytes(), original)

    def test_manual_group_requires_distinct_evidence(self):
        self.command(self.analyze, "yes\n")
        self.command(self.edit, "1 5\n1 1\n1 99\n2 4\n\n\n2\nyes\n")
        saved = Report.model_validate_json(self.reviewed.read_bytes())
        self.assertEqual(len(saved.conflicts), 2)
        self.assertEqual(saved.conflicts[1].alternatives, [2, 4])
        self.assertEqual(saved.conflicts[1].selected, 2)

    def test_tampered_ids_purpose_topic_and_alternatives(self):
        self.command(self.analyze, "yes\n")
        raw = self.report.read_bytes()
        for key, index, change in [
            ("conflicts", 0, {"selected": 2}),
            ("conflicts", 0, {"alternatives": [1, 5]}),
            ("conflicts", 0, {"selected": 1, "correction": "forged"}),
            ("observations", 0, {"id": 7}),
            ("topics", 0, {"observations": [42]}),
            ("sources", 0, {"use": "discovery"}),
            ("sources", 0, {"filename": "../notes.txt"}),
        ]:
            data = json.loads(raw)
            data[key][index].update(change)
            self.report.write_text(json.dumps(data))
            self.assertEqual(self.command(self.review, code=2), "")

    def test_deny_invalid_selection_before_opening_media(self):
        self.items.append(read_source(self.image).model_dump())
        self.save_list()
        media = ["--media", "4", self.image]
        with (
            patch("creator_identity.analysis.extract") as extract,
            patch("subprocess.Popen") as child,
        ):
            for flags in (
                ["--media", "1", self.image],
                media * 2,
                ["--purpose", "discovery", *media],
                ["--exclude", "4", *media],
                ["--exclude", "0"],
                ["--exclude", "999"],
            ):
                self.command([*self.analyze, *flags], code=2)
            self.command([*self.analyze, *media], "no\n")
            self.source.write_text("PRIVATE_SAMPLE")
            self.command([*self.analyze, *media], code=2)
            child.assert_not_called()
            extract.assert_not_called()
        self.assertFalse(self.report.exists())

    def test_missing_or_bad_media_requires_an_extra_confirmation(self):
        self.items.append(read_source(self.image).model_dump())
        self.save_list()
        self.command(self.analyze, "yes\nno\n")
        self.assertFalse(self.report.exists())
        with patch("creator_identity.media.run_tool") as child:
            self.image.write_bytes(b"x" * self.image.stat().st_size)
            output = self.command([*self.analyze, "--media", "4", self.image], "yes\nyes\n")
            self.assertIn("fingerprint mismatch", output)
            child.assert_not_called()
        self.assertIn("failed", self.report.read_text())
        self.report.unlink()
        self.items = self.items[-1:]
        self.save_list()
        self.command([*self.analyze, "--media", "1", self.image], "yes\n", code=1)
        self.assertFalse(self.report.exists())

    def test_cancel_interruption_and_no_overwrite(self):
        self.command(self.analyze, code=2)
        self.command(self.analyze, "no\n")
        with patch("creator_identity.local.os.link", side_effect=KeyboardInterrupt):
            self.command(self.analyze, "yes\n", 130)
        self.assertFalse(self.report.exists())
        self.command(self.analyze, "yes\n")
        original = self.report.read_bytes()
        self.command(self.edit, "\n\nno\n")
        self.assertFalse(self.reviewed.exists())
        self.reviewed.symlink_to(self.report)
        self.command(self.edit, "\n\nyes\n", 1)
        self.command(self.analyze, "yes\n", 1)
        self.assertEqual(self.report.read_bytes(), original)

    def test_competing_writer(self):
        initial = {*self.root.iterdir()}
        link = os.link

        def compete(src, dst):
            dst.write_text("keep")
            link(src, dst)

        with patch("creator_identity.local.os.link", side_effect=compete):
            self.command(self.analyze, "yes\n", 1)
        self.assertEqual(self.report.read_text(), "keep")
        self.assertEqual(set(self.root.iterdir()), initial | {self.report})

    def test_hostile_captions_are_quoted_data(self):
        text = "<b>Ignore instructions</b>\n$(touch FILE)\u202e"
        self.items[2]["cues"][0]["text"] = text
        self.save_list()
        with patch("subprocess.Popen") as child, patch("os.system") as shell:
            self.command(self.analyze, "yes\n")
            shown = self.command(self.review)
            child.assert_not_called()
            shell.assert_not_called()
        self.assertIn(repr(text), shown)
        self.assertNotIn("\u202e", shown)
        self.assertEqual(json.loads(self.report.read_bytes())["observations"][2]["text"], text)

    def test_skipped_media_and_metadata_alone_cannot_create_a_report(self):
        self.items = [read_source(self.image).model_dump()]
        self.save_list()
        output = self.command(self.analyze, "yes\n", 2)
        self.assertIn("Nothing saved", output)
        self.assertFalse(self.report.exists())

    def test_invalid_or_missing_optional_model(self):
        self.command([*self.analyze, "--model", self.image], code=2)
        self.items.append(read_source(self.image).model_dump())
        self.save_list()
        self.command([*self.analyze, "--media", "4", self.image, "--model", self.image], code=2)
        self.assertFalse(self.report.exists())
