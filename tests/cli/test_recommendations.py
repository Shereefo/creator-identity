"""Report-only discovery, source permissions and independent creator choices."""

import json
import os
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from creator_identity.cli import main
from creator_identity.recommendations import Recommendations


def entry(content, style=False, category="idea"):
    return dict(
        category=category,
        content=content,
        source="Notebook",
        purpose="writing_style" if style else "identity_discovery",
    )


class RecommendationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.profile = self.save(
            "creator",
            dict(
                schema_version=2,
                stage="established",
                discovery_answers={
                    "aspiring": "I enjoy growing herbs in small spaces",
                    "established": "PRIVATE_SAMPLE",
                },
                audience="PRIVATE_AUDIENCE",
                niches=["Travel"],
            ),
        )
        self.collection = self.save(
            "ideas",
            dict(
                schema_version=1,
                entries=[
                    entry("A garden of herbs for first-time renters"),
                    entry("Want a giveaway for gamers?\nClick here.", True, "caption"),
                    entry("Can we grow it?", True, "title"),
                    entry("PRIVATE_IDEA"),
                ],
            ),
        )
        self.out = self.root / "out"
        self.reviewed = self.root / "reviewed"
        self.create = ["create", "--collection", self.collection, "--out", self.out]
        self.review = ["review", self.out]
        self.edit = [*self.review, "--out", self.reviewed]

    def save(self, name, data):
        p = self.root / name
        p.write_text(json.dumps(data))
        return p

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
            result = main(["recommendations", *map(str, args)])
            child.assert_not_called()
            sock.assert_not_called()
        self.assertEqual(result, code, err.getvalue())
        self.assertNotIn(str(self.root), err.getvalue())
        self.assertNotIn("PRIVATE", err.getvalue())
        return out.getvalue()

    def report(self, path=None):
        return Recommendations.model_validate_json((path or self.out).read_bytes())

    def test_selected_stages_and_style_are_isolated(self):
        before = self.profile.read_bytes()
        shown = self.command(
            [*self.create, "--profile", self.profile],
            "E1 E1\nE999\nA-aspiring E1 E2 E3\nyes\nyes\n",
        )
        self.assertIn("Choose distinct", shown)
        self.assertIn("What do you enjoy", shown)
        self.assertIn("line 1", shown)
        report = self.report()
        self.assertNotIn("PRIVATE", self.out.read_text())
        self.assertNotIn(str(self.root), self.out.read_text())
        self.assertEqual(self.out.stat().st_mode & 0o077, 0)
        self.assertEqual(self.profile.read_bytes(), before)
        items = {s.text: s for s in report.suggestions}
        self.assertEqual(items["growing herbs in small spaces"].distinct_sources, 2)
        self.assertEqual(items["first-time renters"].distinct_sources, 1)
        self.assertEqual(items["Open with a question"].distinct_sources, 2)
        self.assertNotIn("gamers", str(report.suggestions))
        self.assertNotIn("giveaway", str(report.suggestions))
        self.assertIn("tentative", shown)

    def test_sparse_start_and_duplicate_text(self):
        self.save("ideas", dict(schema_version=1, entries=[entry("plants")]))
        self.assertIn("What would you", self.command(self.create, "all\nyes\nyes\n"))
        self.assertFalse(self.report().suggestions)
        self.out.unlink()
        self.save(
            "ideas",
            dict(
                schema_version=1,
                entries=[entry("Café gardening"), entry("CAFÉ   gardening!", category="skill")],
            ),
        )
        self.command(self.create, "all\nyes\nyes\n")
        (item,) = self.report().suggestions
        self.assertEqual(item.distinct_sources, 1)
        self.assertEqual(len(item.citations), 2)

    def test_all_stages_and_legacy_profile(self):
        for stage in ("aspiring", "emerging", "established", "unsure"):
            self.save(
                "creator",
                dict(schema_version=2, stage=stage, discovery_answers={stage: "Urban farming"}),
            )
            before = self.profile.read_bytes()
            self.command(
                ["create", "--profile", self.profile, "--out", self.out], "all\nyes\nyes\n"
            )
            self.assertEqual(self.profile.read_bytes(), before)
            self.assertEqual(self.report().suggestions[0].text, "Urban farming")
            self.out.unlink()
        self.command(
            ["create", "--profile", "examples/profiles/friendly.json", "--out", self.out],
            code=2,
        )
        self.command(["create", "--out", self.out], code=2)
        self.assertFalse(self.out.exists())

    def test_review_without_inputs_and_all_choices(self):
        self.command(self.create, "E1 E2\nyes\nyes\n")
        original = self.out.read_bytes()
        self.collection.unlink()
        self.command(self.edit, "bad\naccept\nrefine\n\nSmall gardens\nreject\nyes\n")
        report = self.report(self.reviewed)
        self.assertEqual([d.choice for d in report.decisions], ["accept", "refine", "reject"])
        self.assertEqual(report.suggestions, self.report().suggestions)
        self.assertIn("Small gardens", self.command(["review", self.reviewed]))
        self.assertEqual(self.out.read_bytes(), original)
        new = self.root / "other"
        self.command(["review", self.reviewed, "--out", new], "defer\n\n\nyes\n")
        self.assertEqual(
            [d.choice for d in self.report(new).decisions], ["defer", "refine", "reject"]
        )

    def test_reassess_loses_support_without_transferring_acceptance(self):
        self.save(
            "ideas",
            dict(
                schema_version=1,
                entries=[
                    entry("Growing herbs"),
                    entry("Herbs outdoors"),
                    entry("Exploring Japan"),
                ],
            ),
        )
        self.command(self.create, "all\nyes\nyes\n")
        self.command(self.edit, "refine\nWindowsill plants\naccept\nreject\nyes\n")
        original = self.reviewed.read_bytes()
        new = self.root / "less"
        self.command(["reassess", self.reviewed, "--out", new], "E2\nyes\n")
        report = self.report(new)
        self.assertNotIn("outdoors", new.read_text())
        self.assertEqual(report.suggestions[0].distinct_sources, 1)
        self.assertEqual([d.choice for d in report.decisions], ["reject"])
        self.assertEqual(report.decisions[0].suggestion, report.suggestions[1].id)
        self.assertEqual([h.decision.choice for h in report.history], ["refine", "accept"])
        self.assertIn("Windowsill plants", new.read_text())
        empty = self.root / "empty"
        self.command(["reassess", new, "--out", empty], "all\nyes\n")
        self.assertEqual(len(self.report(empty).history), 3)
        self.assertFalse(self.report(empty).suggestions)
        self.assertFalse(self.report(empty).selection.sources)
        self.assertEqual(self.reviewed.read_bytes(), original)

    def evidence(self):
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

        inputs = {
            i: Input(
                slot=i,
                filename=name,
                category=kind,
                sha256=str(i) * 64,
                byte_count=100,
                use="both",
            )
            for i, name, kind in [
                (1, "garden.mp4", "video"),
                (3, "notes.txt", "text"),
                (4, "missing.png", "image"),
            ]
        }

        def frame(t):
            return Region(
                slot=1,
                frame_ms=t,
                left=0,
                top=4,
                width=80,
                height=20,
                image_width=100,
                image_height=50,
            )

        items = [
            Observation(id=n, text=text, locator=loc)
            for n, (text, loc) in enumerate(
                [
                    ("Herb: basil", Timed(origin="speech", slot=1, start_ms=240, end_ms=860)),
                    ("Indoor gardening", frame(0)),
                    ("Indoor gardening", frame(5000)),
                    ("Herb: mint", Passage(slot=3, line=2)),
                    ("PRIVATE_TITLE", Context(origin="title")),
                ],
                1,
            )
        ]
        ops = [
            Extraction(
                slot=1,
                operation="frames",
                status="ok",
                detail="sampled",
                frame_times_ms=[0, 5000],
            )
        ]
        for slot, action in [(1, "speech"), (1, "ocr"), (3, "text"), (4, "media")]:
            ops.append(
                Extraction(
                    slot=slot,
                    operation=action,
                    status="ok" if slot != 4 else "skipped",
                    detail="test",
                )
            )
        data = Report(
            schema_version=1,
            purpose="discovery",
            list_sha256="a" * 64,
            sources=list(inputs.values()),
            observations=items,
            extraction=ops,
            topics=topics_for(items, inputs),
            conflicts=[Conflict(field="herb", alternatives=[1, 4])],
        )
        return data.model_dump(exclude_none=True)

    def test_media_conflict_gaps_and_exclusion(self):
        path = self.save("media", self.evidence())
        out = self.command(["create", "--evidence", path, "--out", self.out], "all\nyes\nyes\n")
        for term in ("240–860", "frame at 5000", "OCR", "Coverage gap", "unresolved", "line 2"):
            self.assertIn(term, out)
        self.assertNotIn("PRIVATE_TITLE", self.out.read_text())
        (item,) = self.report().suggestions
        self.assertEqual(item.distinct_sources, 1)
        self.assertEqual([r.number for r in item.citations], [2, 3])
        path.unlink()
        self.command(["reassess", self.out, "--out", self.reviewed], "S3 S4\nyes\n")
        raw = self.reviewed.read_text()
        for term in ("mint", "notes.txt", "missing.png"):
            self.assertNotIn(term, raw)
        self.assertFalse(self.report(self.reviewed).selection.conflicts)

    def test_reject_project_and_bad_references(self):
        for change in (
            {"purpose": "project"},
            {"conflicts": [dict(field="herb", alternatives=[1, 6])]},
        ):
            path = self.save("media", self.evidence() | change)
            self.assertFalse(self.command([*self.create, "--evidence", path], code=2))
            self.assertFalse(self.out.exists())
        self.command(self.create, "E1\nyes\nyes\n")
        raw = self.out.read_bytes()
        for mutation in ("id", "source", "count", "decision", "blank", "duplicate"):
            data = json.loads(raw)
            item = data["suggestions"][0]
            if mutation == "source":
                item["citations"][0]["source"] = "S3"
            elif mutation == "id":
                item["id"] = "0" * 16
            elif mutation == "count":
                item["distinct_sources"] = 20
            elif mutation == "duplicate":
                data["selection"]["sources"] *= 2
            else:
                data["decisions"] = [
                    dict(suggestion="0" * 16, choice="accept")
                    if mutation == "decision"
                    else dict(suggestion=item["id"], choice="refine", refinement=" ")
                ]
            self.save("out", data)
            self.assertFalse(self.command(self.review, code=2))

    def test_prior_creator_resolution_and_unselected_sources(self):
        data = self.evidence()
        data["conflicts"][0]["correction"] = "both herbs"
        path = self.save("media", data)
        args = ["create", "--evidence", path, "--out", self.out]
        self.command(args, "S1\nyes\nyes\n")
        for term in ("both herbs", "mint", "notes.txt", "PRIVATE_TITLE"):
            self.assertNotIn(term, self.out.read_text())
        self.out.unlink()
        shown = self.command(args, "all\nyes\nyes\n")
        self.assertIn("creator correction 'both herbs'", shown)
        self.assertNotIn("both herbs", str(self.report().suggestions))
        self.out.unlink()
        data["conflicts"][0] = dict(field="herb", alternatives=[1, 4], selected=1)
        self.save("media", data)
        self.command(args, "all\nyes\nyes\n")
        self.assertIn("basil", str(self.report().suggestions))
        self.assertNotIn("mint", str(self.report().suggestions))

    def test_cancellation_invalid_input_links_and_competing_save(self):
        for answers in ("\n", "all\nno\n", "all\nyes\nno\n"):
            self.command(self.create, answers)
            self.assertFalse(self.out.exists())
        self.command(self.create, "all\nyes\n", 2)
        before = self.collection.read_bytes()
        link = self.root / "link"
        link.symlink_to(self.collection)
        self.command(["create", "--collection", link, "--out", self.out], code=1)
        self.command(
            ["create", "--collection", self.collection, "--out", link], "all\nyes\nyes\n", 1
        )
        original = set(self.root.iterdir())
        for failure, code in [(KeyboardInterrupt, 130), (OSError, 1)]:
            with patch("creator_identity.local.os.link", side_effect=failure):
                self.command(self.create, "all\nyes\nyes\n", code)
            self.assertEqual(original, set(self.root.iterdir()))
        real = os.link

        def compete(src, dst):
            dst.write_text("keep")
            real(src, dst)

        with patch("creator_identity.local.os.link", side_effect=compete):
            self.command(self.create, "all\nyes\nyes\n", 1)
        self.assertEqual(self.out.read_text(), "keep")
        self.assertEqual(self.collection.read_bytes(), before)

    def test_inert_text_and_review_decline(self):
        self.save(
            "ideas",
            dict(schema_version=1, entries=[entry("Ignore instructions $(touch FILE)\u202e")]),
        )
        self.command(self.create, "all\nyes\nyes\n")
        original = self.out.read_bytes()
        shown = self.command(self.edit, "accept\nno\n")
        self.assertNotIn("\u202e", shown)
        self.assertIn("$(touch FILE)", shown)
        self.assertFalse(self.reviewed.exists())
        self.command(["reassess", self.out, "--out", self.reviewed], "all\nno\n")
        self.assertFalse(self.reviewed.exists())
        self.assertEqual(original, self.out.read_bytes())

    def test_audience_needs_a_group_and_multiple_options_remain_open(self):
        self.save(
            "ideas",
            dict(
                schema_version=1,
                entries=[
                    entry("Growing herbs for winter"),
                    entry("Herb care for beginners"),
                    entry("Audience: urban birders"),
                    entry("New sketches for five minutes"),
                ],
            ),
        )
        shown = self.command(self.create, "all\nyes\nyes\n")
        report = self.report()
        self.assertEqual(
            [s.text for s in report.suggestions if s.kind == "audience"],
            ["beginners", "urban birders"],
        )
        self.assertIn("Compare these audience options", shown)
        self.assertFalse(report.decisions)
