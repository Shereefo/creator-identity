"""Exercise the private brief through the public commands, using synthetic files."""

import json
import tempfile
import unittest
from hashlib import sha256
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from test_chapters import BASIL, evidence

from creator_identity.chapters import from_project, from_transcript
from creator_identity.cli import main
from creator_identity.evidence import Report

SAVE = "save\nyes\n"


class BriefTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "idea"
        self.copy = self.root / "cut"
        self.create = ["create", "--out", self.out]
        self.review = ["review", self.out]
        self.edit = [*self.review, "--out", self.copy]
        self.profile = BASIL.parent / "profiles/friendly.json"

    def file(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data))
        return path

    def command(self, args, answers="", code=0):
        out, err = StringIO(), StringIO()
        with (
            patch("sys.stdin", StringIO(answers)),
            patch("sys.stdout", out),
            patch("sys.stderr", err),
            patch("socket.socket") as sock,
            patch("subprocess.Popen") as process,
        ):
            try:
                result = main(["brief", *map(str, args)])
            except SystemExit as exc:
                result = exc.code
            sock.assert_not_called()
            process.assert_not_called()
        self.assertEqual(result, code, err.getvalue())
        self.assertNotIn("PRIVATE", err.getvalue())
        return out.getvalue()

    def test_partial_then_all_fields(self):
        self.command(self.create, "set goal teach planting\n" + SAVE)
        before = self.out.read_bytes()
        self.assertEqual(self.out.stat().st_mode & 0o777, 0o600)
        self.assertIn("duration | skipped", self.command(self.review))
        self.command(
            self.edit,
            "set title Basil\nset duration 110\nset audience Beginners\n"
            "set cta Try it\nset tags soil\nset keywords herbs\n" + SAVE,
        )
        self.assertEqual(before, self.out.read_bytes())
        display = self.command(["review", self.copy])
        for value in [
            "teach planting",
            "Basil",
            "110 seconds",
            "Beginners",
            "Try it",
            "soil",
            "herbs",
        ]:
            self.assertIn(value, display)
        self.assertEqual(display.count("| confirmed"), 6)

    def test_cancel_end_and_occupied(self):
        for answers, code in [("cancel\n", 0), ("save\nno\n", 0), ("save\n", 2), ("", 2)]:
            self.command(self.create, answers, code)
            self.assertEqual(list(self.root.iterdir()), [])
        self.out.write_text("PRIVATE")
        self.command(self.create, SAVE, 1)
        self.assertEqual(self.out.read_text(), "PRIVATE")

    def test_invalid_values_recover(self):
        display = self.command(
            self.create,
            "set duration 0\nset duration 12.5\nset duration -1\n"
            "set goal teach\nchoose goal 9\nadd missing tags\nclear goal\n" + SAVE,
        )
        self.assertEqual(display.count("positive whole seconds"), 3)
        self.assertIn("displayed value", display)
        self.assertIn("listed input", display)
        self.assertEqual(json.loads(self.out.read_text()), {"schema_version": 1, "fields": {}})

    def test_profile_override_and_new_evidence(self):
        self.command(self.create, "set audience Experienced gardeners\n" + SAVE)
        self.command(
            [*self.edit, "--profile", self.profile],
            "add profile audience\nadd profile audience\n" + SAVE,
        )
        view = self.command(["review", self.copy])
        self.assertIn("audience | unresolved", view)
        self.assertIn("previous choice", view)
        self.assertEqual(view.count("new gardeners"), 1)
        chosen = self.root / "choice"
        self.command(["review", self.copy, "--out", chosen], "choose audience 1\n" + SAVE)
        self.assertIn("'Experienced gardeners' (chosen)", self.command(["review", chosen]))
        other = self.file("other", {"schema_version": 2, "audience": "PRIVATE"})
        self.assertFalse(
            self.command(
                ["review", chosen, "--profile", other, "--out", self.root / "x"], SAVE, 2
            )
        )

    def test_partial_profile_and_permissions(self):
        profile = self.file(
            "profile",
            {
                "schema_version": 2,
                "stage": "aspiring",
                "discovery_answers": {"aspiring": "PRIVATE"},
            },
        )
        sources = self.file(
            "list",
            {
                "schema_version": 1,
                "sources": [evidence_source()],
                "working_title": {"value": "Grow basil", "use": "both"},
                "tags": {"value": "PRIVATE", "use": "discovery"},
            },
        )
        before = profile.read_bytes(), sources.read_bytes()
        output = self.command(
            [*self.create, "--profile", profile, "--sources", sources],
            "set title Grow basil\nadd title title\nadd tags tags\n" + SAVE,
        )
        self.assertIn("no audience", output)
        self.assertNotIn("PRIVATE", output + self.out.read_text())
        self.assertEqual(before, (profile.read_bytes(), sources.read_bytes()))
        view = self.command(self.review)
        self.assertEqual(view.count("Grow basil"), 1)
        self.assertIn("sources", view)
        self.assertIn("title | confirmed", view)

    def test_mixed_evidence_and_decisions(self):
        data = evidence()
        data["conflicts"][0]["correction"] = "Thai basil"
        report = self.file("report", data)
        output = self.command(
            [*self.create, "--evidence", report],
            "add 1 keywords\nadd 5 keywords\nchoose keywords 1\ndefer keywords\n"
            "add 3 goal\nadd 8 goal\nadd 12 goal\nadd c1 title\nchoose title 1\n" + SAVE,
        )
        self.assertIn("corrected with c1", output)
        self.assertNotIn("PRIVATE", self.out.read_text())
        report.unlink()
        view = self.command(self.review)
        for word in (
            "keywords | unresolved",
            "estimated",
            "source 2, line 1",
            "frame at 0",
            "caption",
            "source 4, OCR",
            "Thai basil",
            "mint",
            "basil",
        ):
            self.assertIn(word, view)
        self.command(self.edit, "set keywords Sweet basil\n" + SAVE)
        view = self.command(["review", self.copy])
        self.assertIn("'Sweet basil' (chosen)", view)
        self.assertIn("'Thai basil' (chosen)", view)
        self.assertIn("goal | unresolved", view)

    def test_reject_discovery_and_unrelated_list(self):
        data = evidence()
        report = self.file("report", data)
        sources = self.file("list", {"schema_version": 1, "sources": [evidence_source()]})
        self.assertFalse(
            self.command([*self.create, "--sources", sources, "--evidence", report], SAVE, 2)
        )
        data["purpose"] = "discovery"
        self.file("report", data)
        self.assertFalse(self.command([*self.create, "--evidence", report], SAVE, 2))
        self.assertFalse(self.out.exists())

    def test_bad_records_and_forged_selection(self):
        self.command(self.create, "set goal teach\n" + SAVE)
        data = json.loads(self.out.read_text())
        for invalid in [
            dict(data, schema_version=2),
            dict(data, duration=True),
            dict(data, extra="PRIVATE"),
        ]:
            self.file("idea", invalid)
            self.assertFalse(self.command(self.review, code=2))
        data["fields"]["goal"]["selected"] = "PRIVATE"
        self.file("idea", data)
        self.assertFalse(self.command(self.review, code=2))
        self.out.write_text("invalid PRIVATE")
        self.assertFalse(self.command(self.review, code=2))

    def test_forged_observation_on_reimport(self):
        report = self.file("report", evidence())
        self.command([*self.create, "--evidence", report], "add 1 tags\n" + SAVE)
        data = json.loads(self.out.read_text())
        data["fields"]["tags"]["candidates"][0]["id"] = 999
        self.file("idea", data)
        self.assertFalse(self.command([*self.edit, "--evidence", report], SAVE, 2))

    def test_duration_and_stale_check(self):
        outline = from_transcript(BASIL.read_bytes())
        path = self.file("outline", outline.model_dump())
        opts = [*self.create, "--chapters", path]
        self.assertIn("needs a confirmed", self.command(opts, "set duration 110\ncancel\n"))
        for chapter in outline.chapters:
            chapter.confirmed = True
        self.file("outline", outline.model_dump())
        original = path.read_bytes()
        for duration, message in [
            (None, "Enter the final"),
            (95, "shorter"),
            (90, "outside"),
            (110, "Timing passed"),
        ]:
            dest = self.root / str(duration)
            self.command(
                ["create", "--chapters", path, "--out", dest],
                (f"set duration {duration}\n" if duration else "") + SAVE,
            )
            self.assertIn(message, self.command(["review", dest]))
        self.command(
            ["review", self.root / "110", "--out", self.copy], "set duration 97\n" + SAVE
        )
        self.assertIn("Supply --chapters again", self.command(["review", self.copy]))
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(len(list(self.root.iterdir())), 6)

    def test_linked_outline(self):
        report = self.file("report", evidence())
        raw = report.read_bytes()
        outline = from_project(raw, Report.model_validate_json(raw), 2)
        path = self.file("outline", outline.model_dump())
        options = ["--evidence", report, "--chapters", path]
        self.command([*self.create, *options], "add 5 title\n" + SAVE)
        self.assertIn("linked to report", self.command(self.review))
        outline.input_sha256 = sha256(b"other").hexdigest()
        self.file("outline", outline.model_dump())
        self.assertFalse(self.command([*self.edit, *options], SAVE, 2))

    def test_restrict_reads_and_writes(self):
        self.out.symlink_to(self.profile)
        self.command(self.review, code=1)
        self.command(self.create, SAVE, 1)
        with patch("creator_identity.sources.os.open", side_effect=PermissionError):
            self.command([*self.create, "--profile", self.profile], code=1)
        with patch("creator_identity.local.os.link", side_effect=PermissionError):
            self.command(["create", "--out", self.copy], SAVE, 1)
        self.assertEqual(list(self.root.iterdir()), [self.out])
        self.command([*self.review, "--profile", self.profile], code=2)
        self.command(
            [*self.create, "--sources", self.profile, "--sources", self.profile], code=2
        )


def evidence_source():
    return {k: v for k, v in evidence()["sources"][0].items() if k != "slot"}
